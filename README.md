# SOFIA IA Demo (VAM) — FastAPI + Escáner Python + Dashboard Next.js

> **Repositorio showcase limpio** (historial desde cero, sin credenciales, bases `.db` ni artefactos de logs) de la versión demo/prototipo de **SOFIA IA**, compuesto por un backend en **Python + FastAPI** y un panel de telemetría y gráficos en **Next.js 16**.

---

## Estructura del Proyecto

```text
sofia-ia-demo-showcase/
├── backend/
│   ├── api.py                  # API FastAPI y endpoints de estadísticas/estado
│   ├── main.py / runner.py     # Ciclo de arranque y ejecución en segundo plano
│   ├── config.py               # Carga de variables desde .env (python-dotenv)
│   ├── scanner/                # Feeds de mercado y motores de análisis (vam12, super_fenix)
│   ├── alerts/                 # Gestión de portafolio, señales, risk_desk y notificaciones
│   ├── notifier/               # Asistente de alertas (ai_agent.py)
│   └── .env.example            # Plantilla de variables backend
├── frontend/
│   ├── app/                    # App Router Next.js 16 (React 19) + login por cookie HttpOnly
│   ├── components/             # ActiveRiskDashboard, TradingChart (lightweight-charts), SofiaChat
│   ├── lib/pushUtils.ts        # Utilidades Web Push (VAPID)
│   └── .env.example            # Plantilla de variables frontend
├── ESTADO_DEL_PROYECTO_VAM.md  # Notas de arquitectura y evolución del prototipo
└── informe_frontend.md         # Notas del panel frontend
```

---

## Seguridad y Limpieza Aplicada
- Se eliminaron todos los archivos de entorno, dumps de variables, bases SQLite y logs del historial original.
- Autenticación del frontend en [`frontend/app/login/actions.ts`](./frontend/app/login/actions.ts) endurecida en modo *fail-closed* exigiendo `process.env.APP_PASSWORD` sin contraseñas de respaldo en código.
- Scripts de verificación parametrizados por variable de entorno (`API_URL`).

---

## Puesta en Marcha Local

### Backend (Python + FastAPI)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn api:app --host 127.0.0.1 --port 8000 --reload
```

### Frontend (Next.js 16)
```bash
cd frontend
cp .env.example .env.local
npm ci
npm run dev
```
