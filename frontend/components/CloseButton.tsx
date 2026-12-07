"use client";
import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import { toast } from 'sonner';

export default function CloseButton({ symbol }: { symbol: string }) {
  const [loading, setLoading] = useState(false);
  const router = useRouter();

  const handleClose = async () => {
    if (!confirm(`¿Cerrar manualmente la posición ${symbol} al precio de mercado actual?`)) return;
    
    setLoading(true);
    const url = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
    
    const promise = fetch(`${url}/api/trades/close/${symbol}`, { method: 'POST' })
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) {
           throw new Error(data.detail || "Error en el servidor");
        }
        if (!data.ok) {
           throw new Error(data.error || "Algo sucedió en la conexión");
        }
        return data; 
      })
      .finally(() => {
        setTimeout(() => setLoading(false), 500);
        router.refresh();
      });

    toast.promise(promise, {
      loading: 'Cerrando posición...',
      success: (data) => data.message || `Posición ${symbol} cerrada`,
      error: (err) => err.message
    });
  };

  return (
    <button 
      onClick={handleClose} 
      disabled={loading}
      className={`
        relative overflow-hidden transition-all duration-300 font-sans tracking-wide active:scale-95
        ${loading 
          ? 'bg-rose-500/20 text-rose-500 cursor-not-allowed opacity-50 px-5' 
          : 'bg-rose-500/10 hover:bg-rose-500 text-rose-500 hover:text-white px-4 hover:shadow-[0_0_15px_rgba(244,63,94,0.4)]'}
        text-xs font-semibold py-1.5 rounded-full
      `}
    >
      {loading ? "Cerrando..." : "Cerrar"}
    </button>
  );
}
