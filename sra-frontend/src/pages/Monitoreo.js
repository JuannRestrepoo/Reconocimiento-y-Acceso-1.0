import React, { useEffect, useState } from 'react';
import axios from 'axios';

const Monitoreo = () => {
  const [logsPlacas, setLogsPlacas] = useState([]);
  const [logsRostros, setLogsRostros] = useState([]);
  const urlBase = "http://127.0.0.1:8000/";

  useEffect(() => {
    const fetchLogs = async () => {
      try {
        // Asumiendo que crearás estos endpoints pronto
        const resPlacas = await axios.get('http://localhost:8000/logs');
        setLogsPlacas(resPlacas.data);
        
        const resRostros = await axios.get('http://localhost:8001/logs');
        setLogsRostros(resRostros.data);
      } catch (e) {
        console.log("Esperando endpoints de logs...");
      }
    };
    fetchLogs();
  }, []);

  return (
    <div>
      <h2 style={{ marginBottom: '20px' }}>Panel de Auditoría (Admin)</h2>
      
      <div style={{ display: 'flex', flexDirection: 'column', gap: '30px' }}>
        {/* Tabla Postgres */}
        <section style={{ background: 'white', padding: '20px', borderRadius: '8px' }}>
          <h3 style={{ color: '#334155', borderBottom: '2px solid #e2e8f0', paddingBottom: '10px' }}>
            Historial de Placas (PostgreSQL)
          </h3>
          <table style={{ width: '100%', borderCollapse: 'collapse', marginTop: '10px' }}>
            <thead>
              <tr style={{ textAlign: 'left', backgroundColor: '#f8fafc' }}>
                <th style={{ padding: '10px' }}>Fecha</th>
                <th>Placa</th>
                <th>Resultado</th>
                <th>Foto</th>
              </tr>
            </thead>
            <tbody>
              {logsPlacas.length > 0 ? logsPlacas.map(log => (
                <tr key={log.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                  <td style={{ padding: '10px' }}>{new Date(log.fecha_acceso).toLocaleString()}</td>
                  <td>{log.placa_leida}</td>
                  <td style={{ color: log.exitoso ? 'green' : 'red' }}>{log.exitoso ? 'EXITOSO' : 'DENEGADO'}</td>
                  <td>
                    {log.photo_path ? (
                      <button
                        type="button"
                        onClick={() => {
                          const pathLimpio = log.photo_path.replace(/\\/g, "/");
                          window.open(urlBase + pathLimpio, "_blank");
                        }}
                        style={{
                          backgroundColor: '#2563eb',
                          color: 'white',
                          border: 'none',
                          borderRadius: '6px',
                          padding: '8px 12px',
                          cursor: 'pointer'
                        }}
                      >
                        Ver Foto
                      </button>
                    ) : (
                      <span style={{ color: '#94a3b8' }}>Sin imagen</span>
                    )}
                  </td>
                </tr>
              )) : (
                <tr><td colSpan="4" style={{ padding: '10px', color: '#94a3b8' }}>No hay registros de placas aún.</td></tr>
              )}
            </tbody>
          </table>
        </section>

        {/* Tabla MongoDB */}
        <section style={{ background: 'white', padding: '20px', borderRadius: '8px' }}>
          <h3 style={{ color: '#334155', borderBottom: '2px solid #e2e8f0', paddingBottom: '10px' }}>
            Historial de Rostros (MongoDB)
          </h3>
          <table style={{ width: '100%', borderCollapse: 'collapse', marginTop: '10px' }}>
            <thead>
              <tr style={{ textAlign: 'left', backgroundColor: '#f8fafc' }}>
                <th style={{ padding: '10px' }}>Fecha</th>
                <th>Usuario</th>
                <th>Confianza</th>
              </tr>
            </thead>
            <tbody>
              {logsRostros.length > 0 ? logsRostros.map((log, index) => (
                <tr key={index} style={{ borderBottom: '1px solid #f1f5f9' }}>
                  <td style={{ padding: '10px' }}>{new Date(log.fecha).toLocaleString()}</td>
                  <td>{log.usuario}</td>
                  <td>{log.resultado}</td>
                </tr>
              )) : (
                <tr><td colSpan="3" style={{ padding: '10px', color: '#94a3b8' }}>No hay registros de biometría aún.</td></tr>
              )}
            </tbody>
          </table>
        </section>
      </div>
    </div>
  );
};

export default Monitoreo;
