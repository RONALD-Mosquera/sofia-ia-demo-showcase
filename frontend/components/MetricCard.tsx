import React from 'react';

interface MetricCardProps {
  title: string;
  value: number;
  formatAsCurrency?: boolean;
  formatAsPercentage?: boolean;
}

export default function MetricCard({ title, value, formatAsCurrency, formatAsPercentage }: MetricCardProps) {
  const isPositive = value >= 0;
  // Green for positive, Rose for negative constraints.
  const colorClass = isPositive ? 'text-emerald-400' : 'text-rose-400';
  
  let formattedValue = Math.abs(value).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  
  let prefix = isPositive ? '' : '-';
  if (formatAsCurrency) {
    formattedValue = `${prefix}$${formattedValue}`;
  } else if (formatAsPercentage) {
    formattedValue = `${prefix}${formattedValue}%`;
  } else {
    formattedValue = `${prefix}${formattedValue}`;
  }

  return (
    <div className="bg-[#111315]/80 backdrop-blur-xl rounded-3xl p-8 shadow-2xl border border-white/[0.03] flex flex-col justify-center items-center h-full transition-all duration-300 hover:bg-[#16181A] hover:border-white/[0.08] hover:-translate-y-1">
      <h3 className="text-slate-400/80 text-[11px] font-semibold tracking-widest uppercase mb-4">{title}</h3>
      <p className={`text-4xl md:text-5xl font-light tracking-tighter ${colorClass}`} style={{ textShadow: isPositive ? '0 0 30px rgba(52,211,153,0.2)' : '0 0 30px rgba(244,63,94,0.2)' }}>
        {formattedValue}
      </p>
    </div>
  );
}
