# Informe de Auditoría Frontend: VAM Quant Dashboard

## 1. Stack Tecnológico de Vanguadria
Tras escanear el directorio `frontend/`, compruebo que la capa de presentación de VAM Quant es extremadamente puntera. Se alinea con los estándares de rendimiento más recientes de Vercel y el ecosistema React:

- **Framework Core:** Next.js 16.2.3 bajo el paradigma **App Router**.
- **Librería UI:** React 19.2.4 (y `react-dom`).
- **Estilización:** Tailwind CSS version 4, con directivas puestas a través del sistema unificado de `@tailwindcss/postcss`. No hay dependencias pesadas de Emotion o UI toolkits pre-fabricadas; se ha preferido artesanía directa para dar una sensación limpia y premium ("Minimalismo Bloomberg").
- **Lenguaje:** TypeScript (`strict` enforcing type safety) compilado en paralelo usando el motor SWC de Next.
- **Linter & Code Quality:** ESLint Flat Config (`eslint.config.mjs`) estandarizando el código de los desarrolladores.

---

## 2. Arquitectura de Directorios (App Router)

El sistema usa el patrón `app/` para definir las rutas y capas de servidor:

- **`app/page.tsx` (Dashboard Principal):**
  - **Componente de Servidor (RSC):** Renderiza completamente del lado del servidor forzando el comportamiento dinámico (`export const dynamic = 'force-dynamic';`). No hay envío de JS excesivo al cliente.
  - **Estrategia Asíncrona (Parallel Fetching):** Consume la API concurrente con `Promise.all([fetchStats(), fetchForensic()])` para que los requests al backend en `localhost:8000/api/*` no se bloqueen secuencialmente y aceleren el despliegue del LCP (Largest Contentful Paint).
  - **Manejo de Carga Suave (UX):** Usa `<Suspense fallback={<LoadingSkeleton />}>` para proyectar un armazón visual ("pulse") elegante mientras los datos son solicitados al orquestador backend de FastAPI. En caso de fallo (API Down), reacciona proveyendo un mensaje cautivo y profesional al usuario con instrucciones.
  
- **`app/login/page.tsx` (Acceso Seguro):**
  - Está delimitado bajo estado de cliente `'use client';` pero invoca las mutaciones **Server Actions** (`loginAction` de `actions.ts`) usando HTML `<form action={handleSubmit}>`. Esto es una práctica elitista que previene los tradicionales redibujos sin sentido de React SPA, abrazando progresivamente el manejo nativo del formulario del explorador.
  - Diseño seguro, minimalista, limpio (`text-slate-900`, `focus:ring-slate-300`).

---

## 3. Catálogo de Componentes (Design System)

La carpeta `/components` sirve como el Design System modular de la App:

- **`MetricCard.tsx`:** 
  Componente agnóstico para ilustrar KPIs. Actualmente configurado para visualizar el *PnL Global Aprobado* y el *Calor de Cartera (%)*. Gestiona inteligentemente la inyección de perfijos (moneda o porcentual) con una paleta de colores reactiva (`text-emerald-500` vs `text-rose-500`) según si es positivo o negativo.
- **`ForensicList.tsx`:** 
  Una tabla o listado responsivo de operaciones en vivo. Diseñado para mostrar la última telemetría del robot en bloques visuales legibles. Asigna dinámicamente esferas coloreadas a la dirección del trade (`bg-emerald-400` para LONG; `bg-rose-400` para SHORT) y evalúa en un vistazo la sanidad ganando o perdiendo `trade.pnl`.

---

## 4. Conclusión del Director RONALD_MOSQUERA

El frontend se encuentra perfectamente engranado para recibir la integración con el Backend desplegado en Railway de manera escalable. **No se trata de un simple frontend, es un dashboard asíncrono y tolerante a fallos**, diseñado para sentirse elitista, altamente veloz y que prioriza la transmisión de señal-a-ruido por encima del adorno innecesario.

**Próximos vectores de acción recomendados para el UI/UX:**
1. Alinear la URL remota del backend `NEXT_PUBLIC_API_URL` con la infraestructura ya desplegada en Railway (SOFIA_VAM endpoint).
2. Incorporar gráficos de Chart.js o TradingView (Lightweight-charts) en una tercera "section" de la `page.tsx` una vez que la API empiece a acumular bastantes horas de telemetría e Historial MAE/MFE de cierres que hemos añadido recientemente.
