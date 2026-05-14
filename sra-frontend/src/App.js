import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link, useLocation } from 'react-router-dom';
import Registro from './pages/Registro';
import Monitoreo from './pages/Monitoreo';
import Acceso from './pages/Acceso';
import ChatWidget from './components/ChatWidget';

// Componente para los links del menú con detección de ruta activa
const NavItem = ({ to, icon, label }) => {
  const location = useLocation();
  const isActive = location.pathname === to;

  return (
    <Link
      to={to}
      className={`flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-200 group ${
        isActive
          ? 'bg-blue-600 text-white shadow-lg shadow-blue-500/30'
          : 'text-slate-400 hover:bg-slate-800 hover:text-white'
      }`}
    >
      <span className={`text-xl ${isActive ? 'scale-110' : 'group-hover:scale-110 transition-transform'}`}>
        {icon}
      </span>
      <span className="font-medium">{label}</span>
    </Link>
  );
};

function App() {
  return (
    <Router>
      <div className="flex min-h-screen bg-slate-50 font-sans text-slate-900">
        
        {/* SIDEBAR LATERAL */}
        <nav className="w-72 bg-slate-900 text-white p-6 flex flex-col shadow-2xl fixed h-full">
          {/* Logo / Header del Sistema */}
          <div className="mb-10 px-2">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 bg-blue-500 rounded-lg flex items-center justify-center font-black text-white">
                S
              </div>
              <h2 className="text-2xl font-black tracking-tight text-white">
                SRA <span className="text-blue-500">PRO</span>
              </h2>
            </div>
            <p className="text-slate-500 text-[10px] uppercase tracking-widest mt-2 font-bold">
              Control de Acceso Híbrido
            </p>
          </div>

          {/* Enlaces de Navegación */}
          <div className="flex flex-col gap-2 flex-1">
            <NavItem to="/" icon="📸" label="Punto de Acceso" />
            
            <div className="my-6 border-t border-slate-800 pt-6">
              <p className="text-[10px] uppercase tracking-widest text-slate-500 mb-4 px-4 font-bold">
                Módulo Administrativo
              </p>
              <NavItem to="/registro" icon="👤" label="Registro de Usuarios" />
              <NavItem to="/monitoreo" icon="📊" label="Panel de Monitoreo" />
            </div>
          </div>

          {/* Indicador de Estado */}
          <div className="mt-auto p-4 bg-slate-800/40 rounded-2xl border border-slate-700/50">
            <div className="flex items-center gap-3">
              <div className="relative">
                <div className="w-3 h-3 bg-green-500 rounded-full"></div>
                <div className="w-3 h-3 bg-green-500 rounded-full absolute top-0 left-0 animate-ping"></div>
              </div>
              <div>
                <p className="text-[10px] text-slate-400 font-bold uppercase">Estado Servidores</p>
                <p className="text-xs text-green-400 font-mono">ONLINE (PORT 8000/8001)</p>
              </div>
            </div>
          </div>
        </nav>

        {/* CONTENIDO PRINCIPAL (Desplazado por el sidebar fixed) */}
        <main className="flex-1 ml-72 p-12 overflow-y-auto">
          <div className="max-w-5xl mx-auto">
            {/* Header de la página actual (opcional, podrías ponerlo en cada componente) */}
            <Routes>
              <Route path="/" element={<Acceso />} />
              <Route path="/registro" element={<Registro />} />
              <Route path="/monitoreo" element={<Monitoreo />} />
            </Routes>
          </div>
        </main>
        <ChatWidget />
      </div>
    </Router>
  );
}

export default App;
