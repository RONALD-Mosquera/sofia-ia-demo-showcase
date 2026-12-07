"use client";

import { useState, useEffect } from 'react';
import { subscribeToPushNotifications } from '../lib/pushUtils';

type InboxMessage = {
  id: number;
  timestamp: string;
  title: string;
  content: string;
  is_read: boolean;
};

export default function InboxWidget() {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<InboxMessage[]>([]);
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [copiedId, setCopiedId] = useState<number | null>(null);

  const fetchMessages = async () => {
    try {
      const url = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      const res = await fetch(`${url}/api/inbox`);
      if (res.ok) {
        const data = await res.json();
        setMessages(data);
      }
    } catch (e: any) {
      console.warn("Error fetching inbox:", e.message || e);
    }
  };

  useEffect(() => {
    fetchMessages();
  }, []);

  useEffect(() => {
    if (isOpen) {
      fetchMessages();
    }
  }, [isOpen]);

  const handleHideMessage = async (e: React.MouseEvent, id: number) => {
    e.stopPropagation();
    try {
      const url = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      const res = await fetch(`${url}/api/inbox/${id}/hide`, { method: 'PATCH' });
      if (res.ok) {
        setMessages(messages.filter(m => m.id !== id));
      }
    } catch (e: any) {
      console.warn("Error hiding message:", e.message || e);
    }
  };

  const unreadCount = messages.filter(m => !m.is_read).length;

  const handleSubscribe = async () => {
    try {
      await subscribeToPushNotifications();
      alert("✅ Notificaciones Push habilitadas con éxito. Ahora recibirás reportes y alertas en tiempo real.");
    } catch (e: any) {
      console.warn("Subscription error:", e.message || e);
      alert("⚠️ No se pudo habilitar notificaciones: " + e.message);
    }
  };

  const handleCopy = async (id: number, content: string) => {
    try {
      await navigator.clipboard.writeText(content);
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 2000);
    } catch (err) {
      console.warn("Error copying to clipboard:", err);
    }
  };

  return (
    <div className="relative">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="relative p-2.5 rounded-full bg-white/[0.02] hover:bg-white/[0.06] border border-white/[0.05] text-slate-300 transition-all active:scale-95"
        title="Bandeja de Reportes (Inbox)"
      >
        <svg className="w-4 h-4 opacity-80" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
        </svg>
        {unreadCount > 0 && (
          <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-emerald-500 rounded-full animate-pulse shadow-[0_0_8px_rgba(16,185,129,0.5)] border border-[#06080A]"></span>
        )}
      </button>

      {isOpen && (
        <>
          <div className="fixed inset-0 z-40" onClick={() => setIsOpen(false)} />
          
          <div className="fixed top-20 left-4 right-4 sm:absolute sm:top-auto sm:left-auto sm:right-0 sm:mt-3 sm:w-96 max-h-[75vh] sm:max-h-[500px] md:max-h-[600px] bg-[#0B0D0F] border border-white/[0.04] rounded-2xl shadow-2xl z-50 flex flex-col overflow-hidden backdrop-blur-3xl">
            <div className="p-3 sm:p-4 border-b border-white/[0.04] flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-white/[0.01]">
              <div className="flex items-center justify-between sm:justify-start gap-2">
                <h3 className="text-xs font-semibold tracking-widest uppercase text-slate-200">
                  Inbox Forense
                </h3>
                <button 
                  onClick={async () => {
                    setIsGenerating(true);
                    try {
                      const url = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
                      const res = await fetch(`${url}/api/inbox/generate-extraordinary`, { method: 'POST' });
                      if (res.ok) {
                        await fetchMessages();
                      } else {
                        alert("Error al generar el reporte extraordinario");
                      }
                    } catch (e: any) {
                      console.warn("Generate error:", e.message || e);
                      alert("Error de red al invocar generación. Revisa que el backend esté ejecutándose.");
                    } finally {
                      setIsGenerating(false);
                    }
                  }}
                  disabled={isGenerating}
                  className="flex items-center gap-1.5 px-2 py-0.5 rounded border border-indigo-500/30 bg-indigo-500/10 text-indigo-300 hover:bg-indigo-500/20 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                  title="Generar reporte extraordinario ahora"
                >
                  <svg className={`w-3 h-3 ${isGenerating ? 'animate-spin' : ''}`} fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" /></svg>
                  <span className="text-[9px] font-mono whitespace-nowrap">{isGenerating ? 'Generando análisis...' : '🔄 Generar Ahora'}</span>
                </button>
              </div>
              <div className="flex flex-wrap items-center gap-2 justify-end">
                <button 
                  onClick={handleSubscribe} 
                  className="text-[9px] font-mono text-slate-400 hover:text-emerald-400 bg-white/[0.02] hover:bg-white/[0.05] border border-white/[0.05] rounded px-1.5 py-0.5 transition-colors"
                  title="Habilitar notificaciones en este dispositivo"
                >
                  activar push
                </button>
                {unreadCount > 0 && (
                  <span className="text-[10px] font-mono text-emerald-400 bg-emerald-400/10 px-2 py-0.5 rounded-full border border-emerald-400/20">
                    {unreadCount} Sin Leer
                  </span>
                )}
              </div>
            </div>

            <div className="overflow-y-auto flex-1 custom-scrollbar">
              {messages.length === 0 ? (
                <div className="p-8 text-center text-slate-500 font-light text-xs">
                  Aún no hay reportes en la bandeja entrada.
                </div>
              ) : (
                <div className="flex flex-col">
                  {messages.map(msg => (
                    <div key={msg.id} className="border-b border-white/[0.02] last:border-0 relative">
                      <div 
                        onClick={() => setExpandedId(expandedId === msg.id ? null : msg.id)}
                        role="button"
                        tabIndex={0}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter' || e.key === ' ') {
                            setExpandedId(expandedId === msg.id ? null : msg.id);
                          }
                        }}
                        className={`w-full text-left p-4 hover:bg-white/[0.02] transition-colors flex flex-col gap-1.5 focus:outline-none cursor-pointer ${!msg.is_read ? 'bg-white/[0.01]' : ''}`}
                      >
                        <div className="flex items-center justify-between">
                          <span className="text-[10px] font-mono text-slate-500/80">
                            {new Date(msg.timestamp).toLocaleString()}
                          </span>
                          
                          <div className="flex items-center gap-2">
                            <button 
                              onClick={(e) => handleHideMessage(e, msg.id)}
                              className="text-slate-500 hover:text-red-400 transition-colors p-1 rounded-full hover:bg-white/5"
                              title="Ocultar"
                            >
                              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" /></svg>
                            </button>
                            {!msg.is_read && <span className="w-1.5 h-1.5 bg-emerald-500 rounded-full shadow-[0_0_5px_rgba(16,185,129,0.5)]"></span>}
                          </div>
                        </div>
                        <h4 className={`text-sm tracking-wide leading-relaxed ${!msg.is_read ? 'text-emerald-100 font-medium' : 'text-slate-300 font-light'}`}>
                          {msg.title}
                        </h4>
                      </div>
                      
                      {expandedId === msg.id && (
                        <div className="p-4 pt-0 bg-white/[0.01] border-t border-white/[0.02] shadow-inner">
                          <div className="text-xs text-slate-350 font-light leading-relaxed whitespace-pre-wrap font-mono mt-3 break-words max-h-64 overflow-y-auto custom-scrollbar pr-2">
                            {msg.content}
                          </div>
                          <div className="flex justify-end gap-3 mt-2">
                            <button
                              onClick={(e) => { e.stopPropagation(); handleCopy(msg.id, msg.content); }}
                              className="flex items-center gap-1.5 transition-colors focus:outline-none"
                              title="Copiar reporte"
                            >
                              {copiedId === msg.id ? (
                                <>
                                  <svg className="w-4 h-4 text-emerald-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 13l4 4L19 7" />
                                  </svg>
                                  <span className="text-[10px] font-mono text-emerald-400 tracking-wide">Copiado</span>
                                </>
                              ) : (
                                <svg fill="none" viewBox="0 0 24 24" strokeWidth="1.5" stroke="currentColor" className="w-4 h-4 text-slate-400 hover:text-slate-200">
                                  <path strokeLinecap="round" strokeLinejoin="round" d="M15.75 16.5V19.5A2.25 2.25 0 0113.5 21.75h-9a2.25 2.25 0 01-2.25-2.25v-9A2.25 2.25 0 014.5 8.25H7.5M16.5 15.75h3a2.25 2.25 0 002.25-2.25v-9A2.25 2.25 0 0019.5 2.25h-9a2.25 2.25 0 00-2.25 2.25v3" />
                                </svg>
                              )}
                            </button>
                          </div>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </>
      )}
      
      <style dangerouslySetInnerHTML={{__html: `
        .custom-scrollbar::-webkit-scrollbar {
          width: 4px;
        }
        .custom-scrollbar::-webkit-scrollbar-track {
          background: transparent;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb {
          background: rgba(255, 255, 255, 0.1);
          border-radius: 10px;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb:hover {
          background: rgba(255, 255, 255, 0.2);
        }
      `}} />
    </div>
  );
}
