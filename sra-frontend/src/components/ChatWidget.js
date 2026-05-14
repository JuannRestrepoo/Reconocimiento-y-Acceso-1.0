import React, { useMemo, useState } from 'react';
import axios from 'axios';
import { Send, Shield } from 'lucide-react';

const API_URL = process.env.REACT_APP_AGENT_API_URL || 'http://127.0.0.1:8002/api/chat';

const initialMessages = [
  {
    id: 'welcome',
    role: 'assistant',
    content: 'Asistente de seguridad listo. Consulta accesos, usuarios o reportes operativos.',
    containsHtml: false,
  },
];

function ChatBubble({ message }) {
  const isAssistant = message.role === 'assistant';
  const bubbleClass = isAssistant
    ? 'border border-slate-200 bg-[#f8f9fa] text-[#2c3e50]'
    : 'bg-[#007bff] text-white';

  return (
    <div
      className={`max-h-80 max-w-[85%] overflow-x-auto overflow-y-auto rounded-[15px] px-4 py-3 text-sm shadow-[0_8px_24px_rgba(15,23,42,0.08)] ${bubbleClass} ${isAssistant ? 'self-start' : 'self-end'}`}
      style={{ wordBreak: 'break-word' }}
    >
      {message.containsHtml ? (
        <div
          className="chat-html-content"
          dangerouslySetInnerHTML={{ __html: message.content }}
        />
      ) : (
        <p className="whitespace-pre-wrap leading-relaxed">{message.content}</p>
      )}
    </div>
  );
}

export default function ChatWidget() {
  const [messages, setMessages] = useState(initialMessages);
  const [input, setInput] = useState('');
  const [isSending, setIsSending] = useState(false);
  const [isOpen, setIsOpen] = useState(false);

  const disabled = useMemo(() => isSending || !input.trim(), [input, isSending]);

  const handleSubmit = async (event) => {
    event.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || isSending) {
      return;
    }

    const userMessage = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: trimmed,
      containsHtml: false,
    };

    setMessages((current) => [...current, userMessage]);
    setInput('');
    setIsSending(true);

    try {
      const response = await axios.post(
        API_URL,
        { message: trimmed },
        { withCredentials: true }
      );

      setMessages((current) => [
        ...current,
        {
          id: `assistant-${Date.now()}`,
          role: 'assistant',
          content: response.data?.message || 'No hubo respuesta del asistente.',
          containsHtml: Boolean(response.data?.contains_html),
        },
      ]);
    } catch (error) {
      const detail =
        error.response?.data?.detail ||
        error.response?.data?.message ||
        'No fue posible contactar el asistente de seguridad.';

      setMessages((current) => [
        ...current,
        {
          id: `assistant-error-${Date.now()}`,
          role: 'assistant',
          content: detail,
          containsHtml: false,
        },
      ]);
    } finally {
      setIsSending(false);
    }
  };

  return (
    <div className="fixed bottom-6 right-6 z-50">
      {isOpen ? (
        <div
          className="flex h-[40rem] min-w-[400px] w-[28rem] flex-col overflow-hidden rounded-[15px] border border-white/60 bg-[rgba(255,255,255,0.85)] shadow-[0_8px_32px_rgba(0,0,0,0.1)] backdrop-blur-[10px]"
          style={{ fontFamily: "'Inter', 'Segoe UI', 'Roboto', sans-serif" }}
        >
          <div className="flex items-center justify-between border-b border-slate-200/80 bg-white/60 px-5 py-4 text-slate-900">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-[#007bff] text-white shadow-[0_10px_24px_rgba(0,123,255,0.25)]">
                <Shield size={18} strokeWidth={2.4} />
              </div>
              <div>
                <p className="text-sm font-semibold tracking-wide text-slate-900">SRA Assistant</p>
                <p className="text-xs text-slate-500">Seguridad perimetral y auditoria</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setIsOpen(false)}
              className="rounded-full border border-slate-200 bg-white px-3 py-1 text-xs font-semibold text-slate-700 transition hover:bg-slate-50"
            >
              Cerrar
            </button>
          </div>

          <div className="flex-1 overflow-y-auto bg-transparent px-4 py-4">
            <div className="flex flex-col gap-3">
              {messages.map((message) => (
                <ChatBubble key={message.id} message={message} />
              ))}
            </div>
          </div>

          <form onSubmit={handleSubmit} className="border-t border-slate-200/80 bg-white/65 p-4">
            <textarea
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder="Escribe una consulta de seguridad..."
              rows={3}
              className="w-full resize-none rounded-[15px] border border-slate-200 bg-white/90 px-4 py-3 text-sm text-slate-800 outline-none transition focus:border-[#007bff] focus:ring-2 focus:ring-blue-100"
            />
            <div className="mt-3 flex items-center justify-between">
              <p className="text-xs text-slate-500">
                {isSending ? 'Consultando al orquestador...' : 'El historial de la sesion se conserva en el backend.'}
              </p>
              <button
                type="submit"
                disabled={disabled}
                className="flex items-center gap-2 rounded-full bg-[#007bff] px-4 py-2 text-sm font-semibold text-white transition hover:bg-[#0069d9] disabled:cursor-not-allowed disabled:bg-slate-300"
              >
                <Send size={15} strokeWidth={2.3} />
                Enviar
              </button>
            </div>
          </form>
        </div>
      ) : (
        <button
          type="button"
          onClick={() => setIsOpen(true)}
          className="flex items-center gap-2 rounded-full border border-white/70 bg-[rgba(255,255,255,0.88)] px-5 py-3 text-sm font-semibold text-slate-800 shadow-[0_8px_32px_rgba(0,0,0,0.12)] backdrop-blur-[10px] transition hover:bg-white"
          style={{ fontFamily: "'Inter', 'Segoe UI', 'Roboto', sans-serif" }}
        >
          <div className="flex h-7 w-7 items-center justify-center rounded-full bg-[#007bff] text-white">
            <Shield size={15} strokeWidth={2.4} />
          </div>
          Abrir asistente
        </button>
      )}
    </div>
  );
}
