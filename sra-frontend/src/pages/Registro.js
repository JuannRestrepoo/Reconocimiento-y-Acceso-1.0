// src/pages/Registro.js
import React, { useState } from 'react';
import axios from 'axios';

const Registro = () => {
  const [nombre, setNombre] = useState('');
  const [archivo, setArchivo] = useState(null);
  const [tipo, setTipo] = useState('placa'); // 'placa' o 'rostro'

      const handleRegistro = async (e) => {
      e.preventDefault();
      
      const formData = new FormData();
      // Nota: El orden a veces importa en FastAPI, intenta poner el archivo primero
      formData.append('file', archivo); 
      formData.append('nombre', nombre); 

      try {
          const url = tipo === 'placa' 
              ? 'http://127.0.0.1:8000/registrar-usuario-ia'
              : 'http://127.0.0.1:8001/registrar-rostro';

          // 3. ENVIAMOS SIN HEADERS MANUALES
          await axios.post(url, formData); // <--- Axios detecta el FormData y pone los headers correctos solo

          alert(`¡Registro de ${tipo} exitoso para ${nombre}!`);
          
          // Limpiar el formulario
          setNombre('');
          setArchivo(null);
          e.target.reset(); // Para limpiar el input de tipo file visualmente
          
      } catch (error) {
          // Esto te dirá exactamente qué dice el servidor
          const mensajeError = error.response?.data?.detail || error.message;
          console.error("Error detallado:", mensajeError);
          
          if (mensajeError.includes("already exists")) {
              alert("Error: Esa placa ya está registrada en la base de datos.");
          } else {
              alert("Error al registrar: " + mensajeError);
          }
      }
  };

  return (
    <div className="bg-white p-8 rounded-lg shadow-md max-w-md">
      <h2 className="text-2xl font-bold mb-6">Nuevo Registro</h2>
      <form onSubmit={handleRegistro} className="space-y-4">
        <div>
          <label className="block text-sm font-medium">Nombre del Usuario</label>
          <input type="text" onChange={(e) => setNombre(e.target.value)} className="w-full border p-2 rounded" required />
        </div>
        <div>
          <label className="block text-sm font-medium">Tipo de Acceso</label>
          <select onChange={(e) => setTipo(e.target.value)} className="w-full border p-2 rounded">
            <option value="placa">Vehicular (Placa)</option>
            <option value="rostro">Peatonal (Rostro)</option>
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium">Foto (Placa o Cara)</label>
          <input type="file" onChange={(e) => setArchivo(e.target.files[0])} className="w-full" required />
        </div>
        <button className="w-full bg-blue-600 text-white py-2 rounded hover:bg-blue-700">Registrar en Sistema</button>
      </form>
    </div>
  );
};

export default Registro;