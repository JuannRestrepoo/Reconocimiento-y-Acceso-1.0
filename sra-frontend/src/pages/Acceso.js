import React, { useState } from 'react';
import axios from 'axios';
import { Car, ScanFace, UploadCloud, Loader2, CheckCircle, XCircle } from 'lucide-react';

// Un componente reutilizable para las tarjetas de subida
const UploadCard = ({ title, description, icon: Icon, onFileSelect, accepts, color }) => {
  const [dragging, setDragging] = useState(false);

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      onFileSelect(e.dataTransfer.files[0]);
    }
  };

  const colorVariants = {
    blue: 'border-blue-200 hover:border-blue-400 bg-blue-50 text-blue-700',
    purple: 'border-purple-200 hover:border-purple-400 bg-purple-50 text-purple-700'
  };

  return (
    <div 
      className={`bg-white p-8 rounded-3xl shadow-sm border ${colorVariants[color]} transition-all duration-300 group`}
      onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
    >
      <div className="flex items-center gap-4 mb-6">
        <div className={`p-3 rounded-xl ${color === 'blue' ? 'bg-blue-100' : 'bg-purple-100'}`}>
          <Icon className="w-8 h-8" />
        </div>
        <div>
          <h3 className="text-xl font-bold text-slate-900">{title}</h3>
          <p className="text-sm text-slate-500">{description}</p>
        </div>
      </div>

      <label className={`
        relative flex flex-col items-center justify-center w-full h-48 
        border-2 border-dashed rounded-2xl cursor-pointer 
        transition-colors duration-200
        ${dragging ? 'border-blue-500 bg-blue-100' : 'border-slate-300 bg-slate-50 hover:bg-slate-100'}
      `}>
        <div className="flex flex-col items-center justify-center pt-5 pb-6 text-center px-4">
          <UploadCloud className={`w-10 h-10 mb-3 ${dragging ? 'text-blue-600' : 'text-slate-400'}`} />
          <p className="mb-2 text-sm text-slate-500">
            <span className="font-semibold">Haz clic para subir</span> o arrastra y suelta
          </p>
          <p className="text-xs text-slate-400">PNG, JPG o JPEG (Máx. 10MB)</p>
        </div>
        <input 
          type="file" 
          className="hidden" 
          accept={accepts}
          onChange={(e) => onFileSelect(e.target.files[0])} 
        />
      </label>
    </div>
  );
};

const Acceso = () => {
  const [resultado, setResultado] = useState(null);
  const [cargando, setCargando] = useState(false);

  const procesarAcceso = async (archivo, tipo) => {
    if (!archivo) return;
    setCargando(true);
    setResultado(null); // Limpiar resultado anterior

    const formData = new FormData();
    formData.append('file', archivo);

    try {
      const url = tipo === 'placa' 
        ? 'http://localhost:8000/detectar-y-autorizar' 
        : 'http://localhost:8001/verificar-acceso';
      
      const res = await axios.post(url, formData);
      setResultado({ tipo, ...res.data });
    } catch (error) {
      console.error(error);
      setResultado({ 
        tipo, 
        error: true, 
        mensaje: "No se pudo procesar la imagen o el acceso fue denegado." 
      });
    } finally {
      setCargando(false);
    }
  };

  return (
    <div className="animate-fadeIn">
      <header className="mb-10">
        <span className="text-xs font-bold text-blue-600 uppercase tracking-widest">Módulo de Entrada</span>
        <h1 className="text-4xl font-extrabold text-slate-950 tracking-tighter mt-1">Punto de Control Real</h1>
        <p className="text-lg text-slate-600 mt-2 max-w-2xl">
          Selecciona tu método de identificación para validar el acceso al recinto. La IA procesará la imagen al instante.
        </p>
      </header>
      
      {/* Grid de Tarjetas Modernas */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-8 mb-10">
        <UploadCard 
          title="Acceso Vehicular"
          description="Escáner automático de placas"
          icon={Car}
          color="blue"
          accepts="image/*"
          onFileSelect={(file) => procesarAcceso(file, 'placa')}
        />

        <UploadCard 
          title="Acceso Peatonal"
          description="Reconocimiento facial biométrico"
          icon={ScanFace}
          color="purple"
          accepts="image/*"
          onFileSelect={(file) => procesarAcceso(file, 'rostro')}
        />
      </div>

      {/* Pantalla de Estado / Resultado Estilizada */}
      {(cargando || resultado) && (
        <div className="bg-white p-8 rounded-3xl shadow-lg border border-slate-100 animate-slideUp">
          {cargando && (
            <div className="flex items-center gap-4 text-blue-600">
              <Loader2 className="w-8 h-8 animate-spin" />
              <div>
                <h4 className="font-bold text-lg text-slate-900">Procesando Identificación...</h4>
                <p className="text-sm text-slate-500">Nuestra IA está analizando la imagen biométrica en los servidores.</p>
              </div>
            </div>
          )}
          
          {resultado && (
            <div className={`flex items-start gap-5 p-6 rounded-2xl ${resultado.error || resultado.acceso === 'DENEGADO' ? 'bg-red-50 border border-red-200' : 'bg-green-50 border border-green-200'}`}>
              {resultado.error || resultado.acceso === 'DENEGADO' 
                ? <XCircle className="w-12 h-12 text-red-500 mt-1" />
                : <CheckCircle className="w-12 h-12 text-green-500 mt-1" />
              }
              
              <div className="flex-1">
                <div className="flex items-center justify-between">
                  <h4 className={`text-2xl font-bold ${resultado.error || resultado.acceso === 'DENEGADO' ? 'text-red-900' : 'text-green-900'}`}>
                    {resultado.error ? 'Error de Sistema' : `Acceso ${resultado.acceso}`}
                  </h4>
                  <span className="text-xs font-mono text-slate-400">Metodo: {resultado.tipo}</span>
                </div>
                
                <p className={`text-lg mt-1 ${resultado.error || resultado.acceso === 'DENEGADO' ? 'text-red-700' : 'text-green-700'}`}>
                  {resultado.mensaje || (resultado.acceso === 'AUTORIZADO' ? `Bienvenido, ${resultado.usuario || 'Usuario'}.` : 'No se reconoce el sujeto o está inactivo.') }
                </p>

                {!resultado.error && (
                  <div className="mt-4 grid grid-cols-2 gap-3 text-sm bg-white/50 p-4 rounded-xl border border-black/5">
                    <p><strong>Sujeto detectado:</strong> {resultado.usuario || resultado.placa || 'N/A'}</p>
                    <p><strong>Confianza/Dato:</strong> {resultado.confianza || resultado.placa || 'N/A'}</p>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default Acceso;