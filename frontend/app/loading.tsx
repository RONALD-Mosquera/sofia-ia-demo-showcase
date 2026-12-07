export default function Loading() {
  return (
    <main className="min-h-screen bg-[#06080A] text-slate-300 font-sans p-6 md:p-12 lg:p-20 selection:bg-emerald-500/30 selection:text-emerald-100">
      <div className="max-w-6xl mx-auto">
        <header className="mb-12 md:mb-16 pb-6 border-b border-white/[0.04] flex flex-col md:flex-row md:items-end justify-between">
          <div>
            <h1 className="text-4xl md:text-5xl font-light tracking-tighter text-white">
              SOFIA IA
            </h1>
            <p className="text-slate-500 mt-3 font-medium tracking-widest uppercase text-[10px]">
              SOFIA_IA - Explorador Analítico
            </p>
          </div>
        </header>

        <div className="space-y-12 animate-pulse">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            <div className="h-[120px] bg-[#0B0D0F] shadow-2xl border border-white/[0.05] rounded-3xl"></div>
            <div className="h-[120px] bg-[#0B0D0F] shadow-2xl border border-white/[0.05] rounded-3xl"></div>
            <div className="h-[120px] bg-[#0B0D0F] shadow-2xl border border-white/[0.05] rounded-3xl"></div>
          </div>
          <div className="h-[400px] bg-[#0B0D0F] shadow-2xl border border-white/[0.05] rounded-3xl"></div>
          <div className="h-[300px] bg-[#0B0D0F] shadow-2xl border border-white/[0.05] rounded-3xl"></div>
        </div>
      </div>
    </main>
  );
}
