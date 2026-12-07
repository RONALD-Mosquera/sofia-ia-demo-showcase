import MetricCard from '@/components/MetricCard';
import ForensicList from '@/components/ForensicList';
import CloseButton from '@/components/CloseButton';
import AutoRefresh from '@/components/AutoRefresh';
import ActiveRiskDashboard from '@/components/ActiveRiskDashboard';
import InboxWidget from '@/components/InboxWidget';
import { logoutAction } from './actions';

// Force server-side rendering
export const dynamic = 'force-dynamic';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

async function fetchWithRetry(url: string, retries = 3) {
  for (let i = 0; i < retries; i++) {
    try {
      const res = await fetch(url, { cache: 'no-store' });
      if (res.ok) return await res.json();
    } catch (e) {
      if (i === retries - 1) throw e;
    }
    await new Promise(r => setTimeout(r, 1000));
  }
  throw new Error('Fetch failed');
}

async function fetchStats() { return await fetchWithRetry(`${API_URL}/api/stats`); }
async function fetchForensicClosed() { return await fetchWithRetry(`${API_URL}/api/forensic/closed?days=7`); }
async function fetchForensicOpen() { return await fetchWithRetry(`${API_URL}/api/forensic/open`); }

export default async function Home() {
  try {
    const [stats, forensicClosed, forensicOpen] = await Promise.all([
      fetchStats(), 
      fetchForensicClosed(),
      fetchForensicOpen()
    ]);

    const openTrades = forensicOpen.positions || [];
    const openPositionsCount = forensicOpen.total_open || 0;

    // Conectando el puente directo FastAPI -> Next.js como Lead Data Engineer
    const pnlFlotante = stats.total_unrealized_pnl || 0.0;

    return (
      <main className="min-h-screen bg-[#06080A] text-slate-300 font-sans p-6 md:p-12 lg:p-20 selection:bg-emerald-500/30 selection:text-emerald-100">
        <AutoRefresh intervalMs={10000} />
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
            <div className="mt-6 md:mt-0 flex items-center space-x-3">
              <InboxWidget />
              <form action={logoutAction}>
                <button type="submit" className="px-4 py-2 bg-white/[0.02] hover:bg-white/[0.06] border border-white/[0.05] text-slate-300 transition-all rounded-full text-xs font-medium flex items-center space-x-2 shrink-0 active:scale-95 cursor-pointer">
                  <svg className="w-3.5 h-3.5 opacity-70" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"></path></svg>
                  <span>Cerrar Sesión</span>
                </button>
              </form>
            </div>
          </header>

          <div className="space-y-12">
            <section className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              <MetricCard 
                title="PnL Global Aprobado" 
                value={stats.pnl_total || 0} 
                formatAsCurrency={true}
              />
              <MetricCard 
                title="PnL Flotante (Abierto)" 
                value={pnlFlotante} 
                formatAsCurrency={true}
              />
              <MetricCard 
                title="Calor de Cartera" 
                value={stats.current_heat || 0} 
                formatAsPercentage={true}
              />
            </section>

            <ActiveRiskDashboard openTrades={openTrades} openPositionsCount={openPositionsCount} />

            <section>
              <h2 className="text-lg tracking-wide font-medium text-white mb-6 px-1">Registros de Liquidación</h2>
              <ForensicList trades={forensicClosed.trades || []} />
            </section>
          </div>
        </div>
      </main>
    );
  } catch (error) {
    return (
      <main className="min-h-screen bg-[#06080A] text-slate-300 font-sans p-6 md:p-12 lg:p-20 flex items-center justify-center">
        <div className="p-10 text-center bg-[#0B0D0F] rounded-3xl border border-rose-500/20 shadow-2xl animate-pulse">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-full bg-rose-500/10 mb-6">
            <svg className="w-5 h-5 text-rose-500 animate-spin" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3"></circle>
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
          </div>
          <h3 className="font-medium tracking-wide text-lg mb-2 text-rose-400">Desvío de Conexión</h3>
          <p className="font-light text-slate-500 max-w-sm mx-auto text-sm leading-relaxed">El motor SOFIA_IA podría estar realizando un rebalanceo o inicializando. Por favor, reintenta en un momento.</p>
        </div>
      </main>
    );
  }
}
