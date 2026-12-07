"use client";

import { useState } from "react";
import TradingChart from "./TradingChart";
import CloseButton from "./CloseButton";

export default function ActiveRiskDashboard({ openTrades, openPositionsCount }: { openTrades: any[], openPositionsCount: number }) {
  const [selectedTrade, setSelectedTrade] = useState<any>(null);

  return (
    <>
      <section className="mb-12">
        <h2 className="text-lg tracking-wide font-medium text-white mb-6 px-1">Inspección de Riesgo</h2>
        {selectedTrade ? (
          <TradingChart symbol={selectedTrade.symbol} stopLoss={selectedTrade.sl_price} />
        ) : (
          <div className="w-full h-[400px] flex items-center justify-center bg-[#0B0D0F] rounded-3xl border border-white/[0.05] shadow-inner text-slate-500 font-light tracking-wide text-sm px-6 text-center">
            Selecciona una posición activa en la tabla debajo para visualizar la acción del precio y sus zonas de liquidación.
          </div>
        )}
      </section>

      <section>
        <h2 className="text-lg tracking-wide font-medium text-white mb-6 px-1">Posiciones Activas <span className="opacity-40 text-sm ml-2">({openPositionsCount})</span></h2>
        {openPositionsCount > 0 ? (
           <div className="bg-[#0B0D0F] rounded-3xl p-6 shadow-2xl border border-white/[0.05] mb-12 overflow-x-auto">
             <table className="w-full text-left border-collapse">
               <thead>
                 <tr className="text-slate-500 font-semibold tracking-wider text-[10px] uppercase border-b border-white/[0.05]">
                   <th className="pb-4 pr-4">Símbolo</th>
                   <th className="pb-4 pr-4">Dirección</th>
                   <th className="pb-4 pr-4">Entrada</th>
                   <th className="pb-4 pr-4">Riesgo (Margen)</th>
                   <th className="pb-4 pr-4">Stop Loss</th>
                   <th className="pb-4 pr-4">ATR</th>
                   <th className="pb-4 pr-4">Estado</th>
                   <th className="pb-4 pr-4 text-right">PNL Vivo</th>
                   <th className="pb-4 text-right">Acciones</th>
                 </tr>
               </thead>
               <tbody className="text-sm">
                 {openTrades.map((t: any) => {
                   const currentPriceEstimate = t.direction === 'LONG' 
                      ? t.entry_price + (t.current_pnl / (t.position_size || 1))
                      : t.entry_price - (t.current_pnl / (t.position_size || 1));
                      
                   const isCloseToSL = Math.abs(currentPriceEstimate - t.sl_price) / (t.sl_price || 1) < 0.05;

                   return (
                   <tr 
                     key={t.id} 
                     onClick={() => setSelectedTrade(t)}
                     className={`border-b border-white/[0.02] last:border-0 hover:bg-white/[0.05] transition-colors duration-200 cursor-pointer ${selectedTrade?.id === t.id ? 'bg-white/[0.05]' : ''}`}
                   >
                     <td className="py-4 pr-4 font-medium text-white">{t.symbol}</td>
                     <td className="py-4 pr-4">
                       <div className="flex items-center space-x-2">
                         <div className={`w-1.5 h-1.5 rounded-full ${t.direction === 'LONG' ? 'bg-emerald-400' : 'bg-rose-500'}`} style={{ boxShadow: t.direction === 'LONG' ? '0 0 8px rgba(52,211,153,0.5)' : '0 0 8px rgba(244,63,94,0.5)' }} />
                         <span className="text-[10px] font-bold tracking-widest text-slate-300 uppercase">
                           {t.direction}
                         </span>
                       </div>
                     </td>
                     <td className="py-4 pr-4 text-slate-400 font-mono">${t.entry_price > 100 ? t.entry_price?.toFixed(2) : t.entry_price?.toFixed(4)}</td>
                     <td className="py-4 pr-4 font-medium text-slate-300 font-mono">${t.margin_used?.toFixed(2)}</td>
                     <td className={`py-4 pr-4 font-mono transition-colors duration-300 ${isCloseToSL && t.is_breakeven === 0 ? 'text-amber-400/90 drop-shadow-[0_0_4px_rgba(251,191,36,0.3)]' : (t.is_breakeven === 1 ? 'text-emerald-400' : 'text-slate-500')}`}>
                       ${t.sl_price > 100 ? t.sl_price?.toFixed(2) : t.sl_price?.toFixed(4)}
                     </td>
                     <td className="py-4 pr-4 text-slate-500 font-mono">{t.atr ? t.atr.toFixed(4) : "0.0000"}</td>
                     <td className="py-4 pr-4">
                       {t.is_breakeven === 1 ? (
                         <span className="inline-flex items-center px-2 py-1 rounded-md bg-emerald-500/10 text-emerald-400 text-[10px] font-bold tracking-wider border border-emerald-500/20">
                           <span className="mr-1.5">🛡️</span>PROTEGIDO
                         </span>
                       ) : (
                         <span className="inline-flex items-center px-2 py-1 text-slate-400 text-[10px] font-bold tracking-wider">
                           ACTIVO
                         </span>
                       )}
                     </td>
                     <td className={`py-4 pr-4 text-right font-medium tracking-tight font-mono ${t.current_pnl >= 0 ? 'text-emerald-500' : 'text-rose-500'}`}>
                       {t.current_pnl >= 0 ? '+' : '-'}${Math.abs(t.current_pnl || 0).toFixed(2)}
                     </td>
                     <td className="py-4 text-right" onClick={(e) => e.stopPropagation()}>
                       <CloseButton symbol={t.symbol} />
                     </td>
                   </tr>
                 )})}
               </tbody>
             </table>
           </div>
        ) : (
          <div className="bg-[#0B0D0F] rounded-3xl p-10 shadow-2xl border border-white/[0.05] text-center mb-12">
            <p className="text-slate-500 font-light tracking-wide">Mercado limpio. No hay flotas activas actualmente.</p>
          </div>
        )}
      </section>
    </>
  );
}
