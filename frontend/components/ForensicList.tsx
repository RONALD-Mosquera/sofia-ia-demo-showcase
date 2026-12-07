import React from 'react';

interface Trade {
  id: number;
  symbol: string;
  pnl: number;
  direction: string;
  opened_at: string;
  closed_at: string;
}

interface ForensicListProps {
  trades: Trade[];
}

export default function ForensicList({ trades }: ForensicListProps) {
  if (!trades || trades.length === 0) {
    return (
      <div className="bg-[#0B0D0F] rounded-3xl p-12 text-center text-slate-500 border border-white/[0.05] shadow-xl">
        <p className="font-light text-lg">No hay operaciones recientes para mostrar.</p>
      </div>
    );
  }

  return (
    <div className="bg-[#0B0D0F] rounded-3xl overflow-hidden shadow-2xl border border-white/[0.05]">
      <div className="px-8 py-6 bg-white/[0.02] border-b border-white/[0.05]">
        <h3 className="text-slate-200 font-medium tracking-wide">Últimas Operaciones</h3>
      </div>
      <div className="divide-y divide-white/[0.02]">
        {trades.map((trade) => (
          <div key={trade.id} className="flex items-center justify-between px-8 py-5 hover:bg-white/[0.015] transition-colors duration-200">
            <div className="flex items-center space-x-5">
              <div 
                className={`w-2.5 h-2.5 rounded-full ${trade.direction === 'LONG' ? 'bg-emerald-400' : 'bg-rose-500'}`} 
                style={{ boxShadow: trade.direction === 'LONG' ? '0 0 10px rgba(52,211,153,0.5)' : '0 0 10px rgba(244,63,94,0.5)' }} 
              />
              <div>
                <p className="font-medium text-white tracking-tight">{trade.symbol}</p>
                <p className="text-[10px] text-slate-500 font-semibold tracking-widest uppercase mt-1">{trade.direction}</p>
              </div>
            </div>
            <div className="text-right">
              <p className={`font-medium text-lg tracking-tight ${trade.pnl >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                {trade.pnl >= 0 ? '+' : ''}{trade.pnl.toFixed(2)}
              </p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
