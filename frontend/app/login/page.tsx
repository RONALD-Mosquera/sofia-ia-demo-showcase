'use client';

import { useState } from 'react';
import { loginAction } from './actions';

export default function LoginPage() {
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (formData: FormData) => {
    const result = await loginAction(formData);
    if (result?.error) {
      setError(result.error);
    }
  };

  return (
    <main className="min-h-screen bg-slate-950 flex flex-col items-center justify-center p-6 text-slate-200 font-sans">
      <div className="w-full max-w-sm bg-slate-900 border border-white/5 shadow-2xl p-8 rounded-2xl">
        <div className="mb-10 text-center">
          <h1 className="text-3xl font-light tracking-tight text-white">
            SOFIA IA
          </h1>
          <p className="text-slate-400 mt-2 text-sm font-medium tracking-wide">
            Autorización Requerida
          </p>
        </div>
        
        <form action={handleSubmit} className="flex flex-col gap-4">
          <div>
            <input
              type="password"
              name="password"
              placeholder="Contraseña"
              required
              className="w-full px-4 py-3 bg-slate-950 text-white border border-slate-800 rounded-xl focus:outline-none focus:ring-2 focus:ring-emerald-500/50 focus:border-transparent transition-all text-center text-lg placeholder:font-light"
            />
          </div>
          
          {error && (
            <p className="text-rose-500 text-sm text-center font-medium">{error}</p>
          )}

          <button
            type="submit"
            className="w-full py-3 px-4 bg-slate-800 text-white border border-slate-700/50 rounded-xl font-medium tracking-wide hover:bg-slate-700 transition-colors focus:outline-none focus:ring-2 focus:ring-slate-900 focus:ring-offset-2 focus:ring-offset-slate-900 mt-2"
          >
            Entrar
          </button>
        </form>
      </div>
    </main>
  );
}
