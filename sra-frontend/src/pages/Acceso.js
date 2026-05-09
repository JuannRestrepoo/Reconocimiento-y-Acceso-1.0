import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { Car, ScanFace, UploadCloud, Loader2, CheckCircle, XCircle, Camera, ArrowLeft } from 'lucide-react';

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
    purple: 'border-purple-200 hover:border-purple-400 bg-purple-50 text-purple-700',
  };

  return (
    <div
      className={`bg-white p-8 rounded-3xl shadow-sm border ${colorVariants[color]} transition-all duration-300 group`}
      onDragOver={(e) => {
        e.preventDefault();
        setDragging(true);
      }}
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

      <label
        className={`
        relative flex flex-col items-center justify-center w-full h-48
        border-2 border-dashed rounded-2xl cursor-pointer
        transition-colors duration-200
        ${dragging ? 'border-blue-500 bg-blue-100' : 'border-slate-300 bg-slate-50 hover:bg-slate-100'}
      `}
      >
        <div className="flex flex-col items-center justify-center pt-5 pb-6 text-center px-4">
          <UploadCloud className={`w-10 h-10 mb-3 ${dragging ? 'text-blue-600' : 'text-slate-400'}`} />
          <p className="mb-2 text-sm text-slate-500">
            <span className="font-semibold">Haz clic para subir</span> o arrastra y suelta
          </p>
          <p className="text-xs text-slate-400">PNG, JPG o JPEG (Max. 10MB)</p>
        </div>
        <input type="file" className="hidden" accept={accepts} onChange={(e) => onFileSelect(e.target.files[0])} />
      </label>
    </div>
  );
};

const SelectionCard = ({ icon: Icon, title, description, color, onClick }) => {
  const styles = {
    blue: 'border-blue-200 hover:border-blue-400 bg-blue-50',
    purple: 'border-purple-200 hover:border-purple-400 bg-purple-50',
    slate: 'border-slate-200 hover:border-slate-400 bg-white',
  };

  const iconStyles = {
    blue: 'bg-blue-100 text-blue-700',
    purple: 'bg-purple-100 text-purple-700',
    slate: 'bg-slate-100 text-slate-700',
  };

  return (
    <button
      type="button"
      onClick={onClick}
      className={`w-full text-left p-8 rounded-3xl shadow-sm border transition-all duration-300 ${styles[color]}`}
    >
      <div className="flex items-center gap-5">
        <div className={`p-4 rounded-2xl ${iconStyles[color]}`}>
          <Icon className="w-10 h-10" />
        </div>
        <div>
          <h3 className="text-2xl font-bold text-slate-900">{title}</h3>
          <p className="text-sm text-slate-500 mt-1">{description}</p>
        </div>
      </div>
    </button>
  );
};

const StatusOverlay = ({ isProcessing, showResult, result, onClose }) => {
  if (!isProcessing && !showResult) return null;

  const isError = !!result?.error || result?.autorizado === false;

  return (
    <div className="fixed inset-0 z-[100] bg-slate-950/35 backdrop-blur-md flex items-center justify-center p-4">
      <div className="w-full max-w-lg rounded-xl bg-white shadow-2xl border border-slate-200 p-8">
        {isProcessing && (
          <div className="flex flex-col items-center text-center">
            <Loader2 className="w-10 h-10 animate-spin text-blue-600 mb-4" />
            <h3 className="text-2xl font-bold text-slate-900">Procesando...</h3>
            <p className="text-sm text-slate-500 mt-2">Analizando imagen y consultando el servidor.</p>
          </div>
        )}

        {!isProcessing && showResult && result && (
          <div>
            <div className={`flex items-start gap-4 p-5 rounded-xl ${isError ? 'bg-red-50 border border-red-200' : 'bg-green-50 border border-green-200'}`}>
              {isError ? (
                <XCircle className="w-12 h-12 text-red-500 mt-1" />
              ) : (
                <CheckCircle className="w-12 h-12 text-green-500 mt-1" />
              )}
              <div className="flex-1">
                <h3 className={`text-2xl font-bold ${isError ? 'text-red-900' : 'text-green-900'}`}>
                  {result.error ? 'Error de Sistema' : result.autorizado ? 'Acceso Concedido' : 'Acceso Denegado'}
                </h3>
                <p className={`mt-2 ${isError ? 'text-red-700' : 'text-green-700'}`}>{result.mensaje}</p>
                <div className="mt-4 grid grid-cols-2 gap-3 text-sm bg-white/70 p-4 rounded-xl border border-black/5">
                  <p><strong>Nombre:</strong> {result.usuario || 'No registrado'}</p>
                  <p><strong>Placa:</strong> {result.placa || 'N/A'}</p>
                </div>
              </div>
            </div>

            <button
              type="button"
              onClick={onClose}
              className="mt-6 w-full bg-slate-900 text-white py-3 rounded-xl hover:bg-slate-800"
            >
              Entendido
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

const Acceso = () => {
  const [categoriaSeleccionada, setCategoriaSeleccionada] = useState(null);
  const [metodoSeleccionado, setMetodoSeleccionado] = useState(null);
  const [resultado, setResultado] = useState(null);
  const [cargando, setCargando] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [showResult, setShowResult] = useState(false);
  const [camaraActiva, setCamaraActiva] = useState(false);
  const [camaraRostroActiva, setCamaraRostroActiva] = useState(false);
  const [errorCamara, setErrorCamara] = useState('');
  const [errorCamaraRostro, setErrorCamaraRostro] = useState('');
  const [contadorRostro, setContadorRostro] = useState(null);
  const [flashRostro, setFlashRostro] = useState(false);
  const [previewRostro, setPreviewRostro] = useState('');
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);
  const videoRostroRef = useRef(null);
  const canvasRostroRef = useRef(null);
  const streamRostroRef = useRef(null);

  const normalizarResultado = (tipo, data) => {
    const autorizado = typeof data?.autorizado === 'boolean' ? data.autorizado : data?.acceso === 'AUTORIZADO';
    const usuario = data?.usuario?.trim?.() || 'No registrado';
    const placa = data?.placa?.trim?.() || 'N/A';

    return {
      tipo,
      ...data,
      autorizado,
      usuario,
      placa,
      mensaje: data?.mensaje || (autorizado ? `Bienvenido, ${usuario}.` : 'Acceso denegado. Usuario no registrado o placa no valida.'),
    };
  };

  const detenerCamara = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
  };

  const detenerCamaraRostro = () => {
    if (streamRostroRef.current) {
      streamRostroRef.current.getTracks().forEach((track) => track.stop());
      streamRostroRef.current = null;
    }
  };

  const iniciarCamara = async () => {
    try {
      setErrorCamara('');
      const stream = await navigator.mediaDevices.getUserMedia({ video: true });
      streamRef.current = stream;
      setCamaraActiva(true);
      setResultado(null);
      if (videoRef.current) videoRef.current.srcObject = stream;
    } catch (error) {
      console.error(error);
      setErrorCamara('No fue posible acceder a la camara web.');
      setCamaraActiva(false);
    }
  };

  const iniciarCamaraRostro = async () => {
    try {
      setErrorCamaraRostro('');
      const stream = await navigator.mediaDevices.getUserMedia({ video: true });
      streamRostroRef.current = stream;
      setCamaraRostroActiva(true);
      setResultado(null);
      if (videoRostroRef.current) videoRostroRef.current.srcObject = stream;
    } catch (error) {
      console.error(error);
      setErrorCamaraRostro('No fue posible acceder a la camara web para el rostro.');
      setCamaraRostroActiva(false);
    }
  };

  const obtenerBase64DesdeVideo = () => {
    if (!videoRef.current || !canvasRef.current) return null;
    const video = videoRef.current;
    const canvas = canvasRef.current;
    canvas.width = video.videoWidth || 1280;
    canvas.height = video.videoHeight || 720;
    const context = canvas.getContext('2d');
    context.drawImage(video, 0, 0, canvas.width, canvas.height);
    return canvas.toDataURL('image/jpeg').split(',')[1];
  };

  const obtenerBase64DesdeVideoRostro = () => {
    if (!videoRostroRef.current || !canvasRostroRef.current) return null;
    const video = videoRostroRef.current;
    const canvas = canvasRostroRef.current;
    canvas.width = video.videoWidth || 1280;
    canvas.height = video.videoHeight || 720;
    const context = canvas.getContext('2d');
    context.drawImage(video, 0, 0, canvas.width, canvas.height);
    return canvas.toDataURL('image/jpeg').split(',')[1];
  };

  const capturarYValidar = async () => {
    const image = obtenerBase64DesdeVideo();
    if (!image) {
      setResultado({ tipo: 'placa-camara', error: true, mensaje: 'No se pudo capturar la imagen de la camara.' });
      return;
    }

    setCargando(true);
    setResultado(null);

    try {
      const res = await axios.post('http://127.0.0.1:8000/autorizar-camara', { image });
      setResultado(normalizarResultado('placa-camara', res.data));
    } catch (error) {
      console.error(error);
      setResultado({
        tipo: 'placa-camara',
        error: true,
        mensaje: error.response?.data?.detail || 'No se pudo validar la captura de la camara.',
      });
    } finally {
      setCargando(false);
    }
  };

  const capturarYValidarRostro = async () => {
    const image = obtenerBase64DesdeVideoRostro();
    if (!image) {
      setResultado({ tipo: 'rostro-camara', error: true, mensaje: 'No se pudo capturar la imagen del rostro.' });
      return;
    }

    setCargando(true);
    setResultado(null);
    setPreviewRostro(`data:image/jpeg;base64,${image}`);

    try {
      const res = await axios.post('http://127.0.0.1:8001/verificar-rostro-camara', { image });
      setResultado(
        normalizarResultado('rostro-camara', {
          ...res.data,
          mensaje: res.data?.autorizado ? `Bienvenido, ${res.data?.usuario || 'Usuario'}.` : 'Acceso denegado. Rostro no reconocido.',
        })
      );
    } catch (error) {
      console.error(error);
      const detalleError = error.response?.data?.detail;
      const mensajeError = typeof detalleError === 'object' ? detalleError?.error : detalleError || 'No se pudo validar la captura del rostro.';
      if (mensajeError === 'No se detectó ningún rostro en la imagen') {
        setErrorCamaraRostro('No te veo bien, intenta centrar tu rostro');
      }
      setResultado({
        tipo: 'rostro-camara',
        error: true,
        mensaje: mensajeError === 'No se detectó ningún rostro en la imagen' ? 'No te veo bien, intenta centrar tu rostro' : mensajeError,
      });
    } finally {
      setCargando(false);
      setContadorRostro(null);
    }
  };

  const iniciarCuentaRegresivaRostro = () => {
    if (cargando || contadorRostro !== null) return;
    setErrorCamaraRostro('');
    setContadorRostro(3);
  };

  const procesarAcceso = async (archivo, tipo) => {
    if (!archivo) return;
    setCargando(true);
    setResultado(null);

    const formData = new FormData();
    formData.append('file', archivo);

    try {
      const url = tipo === 'placa' ? 'http://localhost:8000/detectar-y-autorizar' : 'http://localhost:8001/verificar-acceso';
      const res = await axios.post(url, formData);
      setResultado(normalizarResultado(tipo, res.data));
    } catch (error) {
      console.error(error);
      setResultado({ tipo, error: true, mensaje: 'No se pudo procesar la imagen o el acceso fue denegado.' });
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => {
    if (camaraActiva && videoRef.current && streamRef.current) videoRef.current.srcObject = streamRef.current;
  }, [camaraActiva]);

  useEffect(() => {
    if (camaraRostroActiva && videoRostroRef.current && streamRostroRef.current) videoRostroRef.current.srcObject = streamRostroRef.current;
  }, [camaraRostroActiva]);

  useEffect(() => {
    if (contadorRostro === null) return;
    if (contadorRostro === 0) {
      setFlashRostro(true);
      window.setTimeout(() => setFlashRostro(false), 180);
      capturarYValidarRostro();
      return;
    }
    const timeoutId = window.setTimeout(() => {
      setContadorRostro((actual) => (actual === null ? null : actual - 1));
    }, 1000);
    return () => window.clearTimeout(timeoutId);
  }, [contadorRostro]);

  useEffect(() => {
    return () => {
      detenerCamara();
      detenerCamaraRostro();
    };
  }, []);

  useEffect(() => {
    setIsProcessing(cargando);
  }, [cargando]);

  useEffect(() => {
    if (resultado) {
      setShowResult(true);
    }
  }, [resultado]);

  const volverPasoCategoria = () => {
    setCategoriaSeleccionada(null);
    setMetodoSeleccionado(null);
  };

  const volverPasoMetodo = () => {
    setMetodoSeleccionado(null);
  };

  return (
    <div className="animate-fadeIn">
      <header className="mb-10">
        <span className="text-xs font-bold text-blue-600 uppercase tracking-widest">Modulo de Entrada</span>
        <h1 className="text-4xl font-extrabold text-slate-950 tracking-tighter mt-1">Punto de Control Real</h1>
        <p className="text-lg text-slate-600 mt-2 max-w-2xl">
          Selecciona el tipo de acceso y el metodo de entrada para validar al instante.
        </p>
      </header>

      {!categoriaSeleccionada && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8 mb-10 animate-fadeIn">
          <SelectionCard
            icon={Car}
            title="Gestion de Placas"
            description="Acceso vehicular con archivos o camara"
            color="blue"
            onClick={() => setCategoriaSeleccionada('placa')}
          />
          <SelectionCard
            icon={ScanFace}
            title="Biometria Facial"
            description="Acceso peatonal con archivo o validacion facial"
            color="purple"
            onClick={() => setCategoriaSeleccionada('rostro')}
          />
        </div>
      )}

      {categoriaSeleccionada && !metodoSeleccionado && (
        <div className="animate-fadeIn mb-10">
          <button
            type="button"
            onClick={volverPasoCategoria}
            className="mb-6 inline-flex items-center gap-2 bg-slate-100 text-slate-700 py-2 px-4 rounded hover:bg-slate-200"
          >
            <ArrowLeft className="w-4 h-4" />
            Volver
          </button>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            <SelectionCard
              icon={UploadCloud}
              title="Subir Archivo"
              description="Selecciona una imagen desde tu dispositivo"
              color="slate"
              onClick={() => setMetodoSeleccionado('archivo')}
            />
            <SelectionCard
              icon={Camera}
              title="Usar Camara"
              description="Captura la imagen en tiempo real"
              color="slate"
              onClick={() => setMetodoSeleccionado('camara')}
            />
          </div>
        </div>
      )}

      {categoriaSeleccionada && metodoSeleccionado && (
        <div className="animate-fadeIn mb-10">
          <button
            type="button"
            onClick={volverPasoMetodo}
            className="mb-6 inline-flex items-center gap-2 bg-slate-100 text-slate-700 py-2 px-4 rounded hover:bg-slate-200"
          >
            <ArrowLeft className="w-4 h-4" />
            Volver
          </button>

          {categoriaSeleccionada === 'placa' && metodoSeleccionado === 'archivo' && (
            <UploadCard
              title="Acceso Vehicular"
              description="Escaner automatico de placas"
              icon={Car}
              color="blue"
              accepts="image/*"
              onFileSelect={(file) => procesarAcceso(file, 'placa')}
            />
          )}

          {categoriaSeleccionada === 'rostro' && metodoSeleccionado === 'archivo' && (
            <UploadCard
              title="Acceso Peatonal"
              description="Reconocimiento facial biometrico"
              icon={ScanFace}
              color="purple"
              accepts="image/*"
              onFileSelect={(file) => procesarAcceso(file, 'rostro')}
            />
          )}

          {categoriaSeleccionada === 'placa' && metodoSeleccionado === 'camara' && (
            <div className="bg-white p-8 rounded-3xl shadow-sm border border-blue-200">
              <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
                <div>
                  <h3 className="text-xl font-bold text-slate-900">Acceso Vehicular con Camara</h3>
                  <p className="text-sm text-slate-500">Usa la camara web para capturar una placa y validarla sin subir un archivo.</p>
                </div>
                <div className="flex flex-col sm:flex-row gap-3">
                  <button type="button" onClick={iniciarCamara} className="bg-blue-600 text-white py-2 px-4 rounded hover:bg-blue-700">
                    Usar Camara
                  </button>
                  {camaraActiva && (
                    <button type="button" onClick={capturarYValidar} className="bg-blue-600 text-white py-2 px-4 rounded hover:bg-blue-700">
                      Capturar y Validar
                    </button>
                  )}
                </div>
              </div>

              {errorCamara && <p className="text-sm text-red-600 mt-4">{errorCamara}</p>}

              {camaraActiva && (
                <div className="mt-6">
                  <video ref={videoRef} autoPlay playsInline muted className="w-full max-w-2xl rounded-2xl border border-slate-200 bg-slate-950" />
                  <canvas ref={canvasRef} className="hidden" />
                </div>
              )}
            </div>
          )}

          {categoriaSeleccionada === 'rostro' && metodoSeleccionado === 'camara' && (
            <div className="bg-white p-8 rounded-3xl shadow-sm border border-purple-200">
              <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
                <div>
                  <h3 className="text-xl font-bold text-slate-900">Acceso Peatonal con Camara</h3>
                  <p className="text-sm text-slate-500">Usa la camara web para validar el rostro contra el servicio biometrico.</p>
                </div>
                <div className="flex flex-col sm:flex-row gap-3">
                  <button type="button" onClick={iniciarCamaraRostro} className="bg-blue-600 text-white py-2 px-4 rounded hover:bg-blue-700">
                    Usar Camara
                  </button>
                  {camaraRostroActiva && (
                    <button
                      type="button"
                      onClick={iniciarCuentaRegresivaRostro}
                      disabled={cargando || contadorRostro !== null}
                      className="bg-blue-600 text-white py-2 px-4 rounded hover:bg-blue-700 disabled:bg-blue-300 disabled:cursor-not-allowed"
                    >
                      {cargando ? 'Procesando...' : contadorRostro !== null ? 'Preparando captura...' : 'Validar Rostro'}
                    </button>
                  )}
                </div>
              </div>

              {errorCamaraRostro && (
                <p className={`text-sm mt-4 ${errorCamaraRostro.includes('No te veo bien') ? 'text-orange-600' : 'text-red-600'}`}>{errorCamaraRostro}</p>
              )}

              {camaraRostroActiva && (
                <div className="mt-6">
                  <div className="relative w-full max-w-2xl">
                    <video ref={videoRostroRef} autoPlay playsInline muted className="w-full rounded-2xl border border-slate-200 bg-slate-950" />
                    {flashRostro && <div className="absolute inset-0 rounded-2xl bg-white/90 pointer-events-none" />}
                    {contadorRostro !== null && contadorRostro > 0 && (
                      <div className="absolute inset-0 flex items-center justify-center rounded-2xl bg-black/35 pointer-events-none">
                        <span className="text-white text-6xl font-bold">{contadorRostro}</span>
                      </div>
                    )}
                  </div>
                  <canvas ref={canvasRostroRef} className="hidden" />
                  {previewRostro && (
                    <div className="mt-4">
                      <p className="text-sm text-slate-600 mb-2">Ultima captura</p>
                      <img src={previewRostro} alt="Vista previa del rostro" className="w-32 h-24 object-cover rounded border border-slate-200" />
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      <StatusOverlay
        isProcessing={isProcessing}
        showResult={showResult}
        result={resultado}
        onClose={() => {
          setShowResult(false);
          setResultado(null);
        }}
      />
    </div>
  );
};

export default Acceso;
