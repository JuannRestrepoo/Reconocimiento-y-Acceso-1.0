import React, { useState, useEffect, useRef, useCallback } from 'react';
import axios from 'axios';
import { Car, ScanFace, UploadCloud, Camera, ArrowLeft, Loader2, CheckCircle, XCircle } from 'lucide-react';

const initialFormState = {
  nombre: '',
  documento: '',
  correo: '',
  tipo_vehiculo: '',
  photo_path: '',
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

  const tone = result?.warning ? 'orange' : result?.error ? 'red' : 'green';
  const toneClasses = {
    red: {
      panel: 'bg-red-50 border-red-200',
      title: 'text-red-900',
      text: 'text-red-700',
      icon: 'text-red-500',
    },
    green: {
      panel: 'bg-green-50 border-green-200',
      title: 'text-green-900',
      text: 'text-green-700',
      icon: 'text-green-500',
    },
    orange: {
      panel: 'bg-orange-50 border-orange-200',
      title: 'text-orange-900',
      text: 'text-orange-700',
      icon: 'text-orange-500',
    },
  };

  return (
    <div className="fixed inset-0 z-[100] bg-slate-950/35 backdrop-blur-md flex items-center justify-center p-4">
      <div className="w-full max-w-lg rounded-xl bg-white shadow-2xl border border-slate-200 p-8">
        {isProcessing && (
          <div className="flex flex-col items-center text-center">
            <Loader2 className="w-10 h-10 animate-spin text-blue-600 mb-4" />
            <h3 className="text-2xl font-bold text-slate-900">Procesando...</h3>
            <p className="text-sm text-slate-500 mt-2">Analizando imagen y enviando datos al servidor.</p>
          </div>
        )}

        {!isProcessing && showResult && result && (
          <div>
            <div className={`flex items-start gap-4 p-5 rounded-xl border ${toneClasses[tone].panel}`}>
              {tone === 'green' ? (
                <CheckCircle className={`w-12 h-12 mt-1 ${toneClasses[tone].icon}`} />
              ) : (
                <XCircle className={`w-12 h-12 mt-1 ${toneClasses[tone].icon}`} />
              )}
              <div className="flex-1">
                <h3 className={`text-2xl font-bold ${toneClasses[tone].title}`}>{result.title}</h3>
                <p className={`mt-2 ${toneClasses[tone].text}`}>{result.message}</p>
                {(result.nombre || result.placa) && (
                  <div className="mt-4 grid grid-cols-2 gap-3 text-sm bg-white/70 p-4 rounded-xl border border-black/5">
                    <p><strong>Nombre:</strong> {result.nombre || 'N/A'}</p>
                    <p><strong>Placa:</strong> {result.placa || 'N/A'}</p>
                  </div>
                )}
              </div>
            </div>

            <button
              type="button"
              onClick={onClose}
              className="mt-6 w-full bg-slate-900 text-white py-3 rounded-xl hover:bg-slate-800"
            >
              Cerrar
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

const Registro = () => {
  const [formulario, setFormulario] = useState(initialFormState);
  const [archivo, setArchivo] = useState(null);
  const [tipo, setTipo] = useState('placa');
  const [categoriaSeleccionada, setCategoriaSeleccionada] = useState(null);
  const [metodoSeleccionado, setMetodoSeleccionado] = useState(null);
  const [camaraActiva, setCamaraActiva] = useState(false);
  const [camaraRostroActiva, setCamaraRostroActiva] = useState(false);
  const [errorCamara, setErrorCamara] = useState('');
  const [errorCamaraRostro, setErrorCamaraRostro] = useState('');
  const [contadorRostro, setContadorRostro] = useState(null);
  const [flashRostro, setFlashRostro] = useState(false);
  const [procesandoRostro, setProcesandoRostro] = useState(false);
  const [previewRostro, setPreviewRostro] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [showResult, setShowResult] = useState(false);
  const [resultModal, setResultModal] = useState(null);
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);
  const videoRostroRef = useRef(null);
  const canvasRostroRef = useRef(null);
  const streamRostroRef = useRef(null);

  const actualizarFormulario = (campo, valor) => {
    setFormulario((actual) => ({
      ...actual,
      [campo]: valor,
    }));
  };

  const resetFormularioVehicular = () => {
    setFormulario(initialFormState);
    setArchivo(null);
  };

  const construirFormDataVehicular = (file) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('nombre', formulario.nombre.trim());
    formData.append('documento', formulario.documento.trim());
    formData.append('correo', formulario.correo.trim());
    formData.append('tipo_vehiculo', formulario.tipo_vehiculo.trim());
    formData.append('photo_path', formulario.photo_path);
    return formData;
  };

  const blobDesdeBase64 = async (base64) => {
    const response = await fetch(`data:image/jpeg;base64,${base64}`);
    return response.blob();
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

  const handleRegistroCamara = async () => {
    if (!formulario.nombre.trim() || !formulario.documento.trim() || !formulario.correo.trim() || !formulario.tipo_vehiculo.trim()) {
      alert('Completa nombre, documento, correo y tipo de vehiculo antes de capturar.');
      return;
    }

    const image = obtenerBase64DesdeVideo();
    if (!image) {
      alert('No se pudo capturar la imagen de la camara.');
      return;
    }

    try {
      setIsProcessing(true);
      setShowResult(false);
      const imageBlob = await blobDesdeBase64(image);
      const imageFile = new File([imageBlob], 'captura-vehiculo.jpg', { type: 'image/jpeg' });
      const formData = construirFormDataVehicular(imageFile);
      formData.set('photo_path', imageFile.name);
      await axios.post('http://127.0.0.1:8000/registrar-usuario-ia', formData);
      setResultModal({
        title: 'Registro Exitoso',
        message: `Registro por camara exitoso para ${formulario.nombre}.`,
        nombre: formulario.nombre,
      });
      setShowResult(true);
      resetFormularioVehicular();
      setCamaraActiva(false);
      detenerCamara();
    } catch (error) {
      const detalleError = error.response?.data?.detail;
      const mensajeError = typeof detalleError === 'object' ? detalleError?.error || JSON.stringify(detalleError) : detalleError || error.message;
      console.error('Error detallado:', mensajeError);
      if (String(mensajeError).toLowerCase().includes('placa')) {
        setResultModal({
          error: true,
          title: 'Registro Fallido',
          message: 'Error: Esa placa ya esta registrada en la base de datos.',
          nombre: formulario.nombre,
        });
      } else {
      setResultModal({
        error: true,
        title: 'Registro Fallido',
        message: `Error al registrar por camara: ${mensajeError}`,
        nombre: formulario.nombre,
      });
      }
      setShowResult(true);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleRegistroRostroCamara = useCallback(async () => {
    if (!formulario.nombre.trim()) {
      alert('Ingresa el nombre del usuario antes de capturar el rostro.');
      return;
    }

    const image = obtenerBase64DesdeVideoRostro();
    if (!image) {
      alert('No se pudo capturar la imagen del rostro.');
      return;
    }

    try {
      setProcesandoRostro(true);
      setIsProcessing(true);
      setShowResult(false);
      setPreviewRostro(`data:image/jpeg;base64,${image}`);
      await axios.post('http://127.0.0.1:8001/registrar-rostro-camara', { nombre: formulario.nombre, image });
      setResultModal({
        title: 'Registro Exitoso',
        message: `Registro de rostro por camara exitoso para ${formulario.nombre}.`,
        nombre: formulario.nombre,
      });
      setShowResult(true);
      actualizarFormulario('nombre', '');
      setCamaraRostroActiva(false);
      detenerCamaraRostro();
      setContadorRostro(null);
    } catch (error) {
      const detalleError = error.response?.data?.detail;
      const mensajeError = typeof detalleError === 'object' ? detalleError?.error : detalleError || error.message;
      console.error('Error detallado:', mensajeError);
      if (String(mensajeError).toLowerCase().includes('rostro')) {
        setErrorCamaraRostro('No te veo bien, intenta centrar tu rostro');
        setResultModal({
          warning: true,
          title: 'No te veo bien',
          message: 'No te veo bien, intenta centrar tu rostro',
          nombre: formulario.nombre,
        });
      } else {
        setResultModal({
          error: true,
          title: 'Registro Fallido',
          message: `Error al registrar rostro por camara: ${mensajeError}`,
          nombre: formulario.nombre,
        });
      }
      setShowResult(true);
    } finally {
      setProcesandoRostro(false);
      setIsProcessing(false);
    }
  }, [formulario.nombre]);

  const iniciarCuentaRegresivaRostro = () => {
    if (procesandoRostro || contadorRostro !== null) return;
    setErrorCamaraRostro('');
    setContadorRostro(3);
  };

  const handleRegistro = async (e) => {
    e.preventDefault();

    try {
      setIsProcessing(true);
      setShowResult(false);
      const url = tipo === 'placa' ? 'http://127.0.0.1:8000/registrar-usuario-ia' : 'http://127.0.0.1:8001/registrar-rostro';
      const formData = tipo === 'placa'
        ? construirFormDataVehicular(archivo)
        : (() => {
            const data = new FormData();
            data.append('file', archivo);
            data.append('nombre', formulario.nombre.trim());
            return data;
          })();

      await axios.post(url, formData);
      setResultModal({
        title: 'Registro Exitoso',
        message: `Registro de ${tipo} exitoso para ${formulario.nombre}.`,
        nombre: formulario.nombre,
      });
      setShowResult(true);
      if (tipo === 'placa') {
        resetFormularioVehicular();
      } else {
        actualizarFormulario('nombre', '');
        setArchivo(null);
      }
      e.target.reset();
    } catch (error) {
      const detalleError = error.response?.data?.detail;
      const mensajeError = typeof detalleError === 'object' ? detalleError?.error || JSON.stringify(detalleError) : detalleError || error.message;
      console.error('Error detallado:', mensajeError);
      if (String(mensajeError).toLowerCase().includes('placa')) {
        setResultModal({
          error: true,
          title: 'Registro Fallido',
          message: 'Error: Esa placa ya esta registrada en la base de datos.',
          nombre: formulario.nombre,
        });
      } else {
        setResultModal({
          error: true,
          title: 'Registro Fallido',
          message: `Error al registrar: ${mensajeError}`,
          nombre: formulario.nombre,
        });
      }
      setShowResult(true);
    } finally {
      setIsProcessing(false);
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
      handleRegistroRostroCamara();
      return;
    }
    const timeoutId = window.setTimeout(() => {
      setContadorRostro((actual) => (actual === null ? null : actual - 1));
    }, 1000);
    return () => window.clearTimeout(timeoutId);
  }, [contadorRostro, handleRegistroRostroCamara]);

  useEffect(() => {
    return () => {
      detenerCamara();
      detenerCamaraRostro();
    };
  }, []);

  const volverPasoCategoria = () => {
    setCategoriaSeleccionada(null);
    setMetodoSeleccionado(null);
  };

  const volverPasoMetodo = () => {
    setMetodoSeleccionado(null);
  };

  const seleccionarCategoria = (categoria) => {
    setCategoriaSeleccionada(categoria);
    setTipo(categoria);
  };

  return (
    <div className="bg-white p-8 rounded-lg shadow-md max-w-4xl">
      <h2 className="text-2xl font-bold mb-6">Nuevo Registro</h2>

      {!categoriaSeleccionada && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8 animate-fadeIn">
          <SelectionCard
            icon={Car}
            title="Gestion de Placas"
            description="Registro vehicular con archivo o camara"
            color="blue"
            onClick={() => seleccionarCategoria('placa')}
          />
          <SelectionCard
            icon={ScanFace}
            title="Biometria Facial"
            description="Registro de rostros con archivo o camara"
            color="purple"
            onClick={() => seleccionarCategoria('rostro')}
          />
        </div>
      )}

      {categoriaSeleccionada && !metodoSeleccionado && (
        <div className="animate-fadeIn">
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
              description="Captura una imagen en tiempo real"
              color="slate"
              onClick={() => setMetodoSeleccionado('camara')}
            />
          </div>
        </div>
      )}

      {categoriaSeleccionada && metodoSeleccionado === 'archivo' && (
        <div className="animate-fadeIn">
          <button
            type="button"
            onClick={volverPasoMetodo}
            className="mb-6 inline-flex items-center gap-2 bg-slate-100 text-slate-700 py-2 px-4 rounded hover:bg-slate-200"
          >
            <ArrowLeft className="w-4 h-4" />
            Volver
          </button>

          <form onSubmit={handleRegistro} className="space-y-4">
            <div>
              <label className="block text-sm font-medium">Nombre del Usuario</label>
              <input type="text" value={formulario.nombre} onChange={(e) => actualizarFormulario('nombre', e.target.value)} className="w-full border p-2 rounded" required />
            </div>
            {tipo === 'placa' && (
              <>
                <div>
                  <label className="block text-sm font-medium">Documento</label>
                  <input type="text" value={formulario.documento} onChange={(e) => actualizarFormulario('documento', e.target.value)} className="w-full border p-2 rounded" required />
                </div>
                <div>
                  <label className="block text-sm font-medium">Correo</label>
                  <input type="email" value={formulario.correo} onChange={(e) => actualizarFormulario('correo', e.target.value)} className="w-full border p-2 rounded" required />
                </div>
                <div>
                  <label className="block text-sm font-medium">Tipo de Vehiculo</label>
                  <input type="text" value={formulario.tipo_vehiculo} onChange={(e) => actualizarFormulario('tipo_vehiculo', e.target.value)} className="w-full border p-2 rounded" required />
                </div>
              </>
            )}
            <div>
              <label className="block text-sm font-medium">Foto (Placa o Cara)</label>
              <input
                type="file"
                onChange={(e) => {
                  const selectedFile = e.target.files[0] || null;
                  setArchivo(selectedFile);
                  actualizarFormulario('photo_path', selectedFile?.name || '');
                }}
                className="w-full"
                required
              />
            </div>
            <button className="w-full bg-blue-600 text-white py-2 rounded hover:bg-blue-700">Registrar en Sistema</button>
          </form>
        </div>
      )}

      {categoriaSeleccionada && metodoSeleccionado === 'camara' && categoriaSeleccionada === 'placa' && (
        <div className="animate-fadeIn">
          <button
            type="button"
            onClick={volverPasoMetodo}
            className="mb-6 inline-flex items-center gap-2 bg-slate-100 text-slate-700 py-2 px-4 rounded hover:bg-slate-200"
          >
            <ArrowLeft className="w-4 h-4" />
            Volver
          </button>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium">Nombre del Usuario</label>
              <input type="text" value={formulario.nombre} onChange={(e) => actualizarFormulario('nombre', e.target.value)} className="w-full border p-2 rounded" required />
            </div>
            <div>
              <label className="block text-sm font-medium">Documento</label>
              <input type="text" value={formulario.documento} onChange={(e) => actualizarFormulario('documento', e.target.value)} className="w-full border p-2 rounded" required />
            </div>
            <div>
              <label className="block text-sm font-medium">Correo</label>
              <input type="email" value={formulario.correo} onChange={(e) => actualizarFormulario('correo', e.target.value)} className="w-full border p-2 rounded" required />
            </div>
            <div>
              <label className="block text-sm font-medium">Tipo de Vehiculo</label>
              <input type="text" value={formulario.tipo_vehiculo} onChange={(e) => actualizarFormulario('tipo_vehiculo', e.target.value)} className="w-full border p-2 rounded" required />
            </div>
            <button type="button" onClick={iniciarCamara} className="w-full bg-blue-600 text-white py-2 rounded hover:bg-blue-700">
              Tomar Foto con Camara
            </button>
            {errorCamara && <p className="text-sm text-red-600">{errorCamara}</p>}
            {camaraActiva && (
              <div className="space-y-4">
                <video ref={videoRef} autoPlay playsInline muted className="w-full rounded border bg-slate-950" />
                <canvas ref={canvasRef} className="hidden" />
                <button type="button" onClick={handleRegistroCamara} className="w-full bg-blue-600 text-white py-2 rounded hover:bg-blue-700">
                  Capturar y Registrar
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {categoriaSeleccionada && metodoSeleccionado === 'camara' && categoriaSeleccionada === 'rostro' && (
        <div className="animate-fadeIn">
          <button
            type="button"
            onClick={volverPasoMetodo}
            className="mb-6 inline-flex items-center gap-2 bg-slate-100 text-slate-700 py-2 px-4 rounded hover:bg-slate-200"
          >
            <ArrowLeft className="w-4 h-4" />
            Volver
          </button>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium">Nombre del Usuario</label>
              <input type="text" value={formulario.nombre} onChange={(e) => actualizarFormulario('nombre', e.target.value)} className="w-full border p-2 rounded" required />
            </div>
            <button type="button" onClick={iniciarCamaraRostro} className="w-full bg-blue-600 text-white py-2 rounded hover:bg-blue-700">
              Capturar Rostro con Camara
            </button>
            {errorCamaraRostro && (
              <p className={`text-sm ${errorCamaraRostro.includes('No te veo bien') ? 'text-orange-600' : 'text-red-600'}`}>{errorCamaraRostro}</p>
            )}
            {camaraRostroActiva && (
              <div className="space-y-4">
                <div className="relative">
                  <video ref={videoRostroRef} autoPlay playsInline muted className="w-full rounded border bg-slate-950" />
                  {flashRostro && <div className="absolute inset-0 rounded bg-white/90 pointer-events-none" />}
                  {contadorRostro !== null && contadorRostro > 0 && (
                    <div className="absolute inset-0 flex items-center justify-center rounded bg-black/35 pointer-events-none">
                      <span className="text-white text-6xl font-bold">{contadorRostro}</span>
                    </div>
                  )}
                </div>
                <canvas ref={canvasRostroRef} className="hidden" />
                {previewRostro && (
                  <div>
                    <p className="text-sm text-slate-600 mb-2">Ultima captura</p>
                    <img src={previewRostro} alt="Vista previa del rostro" className="w-32 h-24 object-cover rounded border border-slate-200" />
                  </div>
                )}
                <button
                  type="button"
                  onClick={iniciarCuentaRegresivaRostro}
                  disabled={procesandoRostro || contadorRostro !== null}
                  className="w-full bg-blue-600 text-white py-2 rounded hover:bg-blue-700 disabled:bg-blue-300 disabled:cursor-not-allowed"
                >
                  {procesandoRostro ? 'Procesando...' : contadorRostro !== null ? 'Preparando captura...' : 'Capturar y Registrar Rostro'}
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      <StatusOverlay
        isProcessing={isProcessing}
        showResult={showResult}
        result={resultModal}
        onClose={() => {
          setShowResult(false);
          setResultModal(null);
        }}
      />
    </div>
  );
};

export default Registro;
