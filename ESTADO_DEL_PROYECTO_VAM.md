# ESTADO DEL PROYECTO: SOFIA IA (VAM Quant)
**Documento de Arquitectura y Avance**
**Rol:** Lead Technical Architect & Documentation Specialist
**Director del Proyecto:** Equipo RONALD_MOSQUERA (Multi-Agente)

---

## 1. Visión General

**Definición de la App:**  
Un sistema de trading algorítmico cuantitativo avanzado con una capa de auditoría cognitiva integrada. El sistema no solo identifica y procesa señales de mercado, sino que también evalúa de manera inteligente el rendimiento y provee feedback al usuario a través de inteligencia artificial.

**Objetivo del Sistema:**  
La gestión automatizada e inteligente de un fondo inicial de **1.000€ (Paper Trading)**, manteniendo medidas estrictas de riesgo, incluyendo un límite máximo de exposición del **1% por operación**.

---

## 2. Stack Tecnológico

La plataforma está construida utilizando herramientas y frameworks de última generación para asegurar operaciones no bloqueantes, persistencia robusta de datos y capacidades cognitivas:

| Capa | Tecnología | Descripción |
| --- | --- | --- |
| **Backend** | Python 3.12 (Asyncio) | Lógica concurrente para el escaneo de mercados y manejo de webhooks sin bloqueos I/O. |
| **Cerebro AI** | Gemini 3.1 Flash-Lite | Implementado vía el nuevo SDK oficial `google-genai`, usado para la toma de decisiones cognitivas y reportes narrativos. |
| **Base de Datos** | PostgreSQL (Railway) | Persistencia segura en la nube (sustituyendo SQLite) para registro de posiciones abiertas, previniendo cuellos de botella mediante un Connection Pooler para archivo forense. |
| **Cloud Hosting** | Railway | Despliegues ininterrumpidos y alojamiento continuo del bot en producción y test. |
| **Interfaz (C2)** | Telegram Bot API | Interfaz principal de Command & Control (C2) y alertas on-demand, con notificaciones forenses enriquecidas. |
| **Audio** | Motor Nativo Gemini | Capacidades multimodales que generan audio de forma nativa. |

---

## 3. Módulos Core (El Motor)

La arquitectura principal rige bajo el control de 3 submódulos independientes:

- **VAM-1.2:**  
  Motor principal de señales. Emplea la estrategia **EWMAC** acoplado a lecturas de volatilidad **ATR** para calcular expansiones de precio.

- **Super Fénix:**  
  Capa semántica y de contexto. Actúa como el filtro definitivo de liquidez institucional, identificando muros de soporte y resistencia en zonas de conflicto.

- **Risk Desk & Ruleset:**  
  Motor enfocado en preservar el capital. Se encarga de la gestión dinámica calculando automáticamente el lotaje basado en el "Calor de Cartera" (Heat Tracker). Mantiene un límite duro del **6%** de calor máximo sobre el portfolio. Incluye un bloqueante **Anti-Pyramiding** estricto que impide la duplicidad de exposición por símbolo.

---

## 4. El Auditor Cognitivo (La Innovación)

El gran diferenciador de este sistema recae en la aplicación de modelos de LLM para la autoevaluación:

- **Enriquecimiento Forense (Cierres MFE/MAE en T.R):**  
  Las posiciones que el sistema liquida al detectar cambios en el momentum evalúan y transmiten Instantáneamente vía Telegram los márgenes de captura (Precio de Entrada vs. Salida calculando el PnL estimado en USD) asociados al Trade ID.
  
- **Reportes Duales Diarios (Texto + Audio):**  
  A las **08:30h**, el cronjob automatizado emite mediante push una sinopsis ejecutiva completa vía texto y acompaña un archivo de audio (estilo Bloomberg, nativo desde Gemini) reportando el Win Rate, PnL total, las mejores jugadas maestras y las fallas de aprendizaje.

- **Funciones On-Demand (NLP):**  
  El manejador heurístico permite extraer en Telegram sin usar comandos rígidos:
  - *Informe semanal / Auditoría semanal* -> Llama al reporte agrupado de 7 días.
  - *Informe de hoy / Auditoría diaria* -> Llama al reporte estándar de 24h.
  - *¿Cómo va [MONEDA]?* -> Auditoría específica para el símbolo dictado.

---

## 5. Hitos Alcanzados (Logros Recientes)

- ✅ **Re-branding y Modernización Frontend:** Transición de identidad a **SOFIA IA**. Se implementó un esquema visual de alto nivel "Deep Premium Dark" con Tailwind CSS en el dashboard principal (Next.js), dotando a la app de un look institucional.
- ✅ **Notificaciones Asíncronas e Interactivas (Sonner):** Se erradicaron los bloqueos de interfaz mediante `alert()` nativos; la retroalimentación de transacciones (cierres manuales) ahora opera vía Toasts renderizados elegantemente usando el estado de promesas asíncronas de la conexión al backend.
- ✅ **Hard Stop - Termómetro de Riesgo:** Refactorización en PostgreSQL para derivar el cálculo de calor de la cartera, implementando un bloqueo seco garantizado (VETO RISK DESK) para detener instantáneamente cualquier nueva exposición si el límite general de cartera excede el agresivo umbral de *Max Heat* (6%).
- ✅ **Despliegues en la Nube Eficientes:** Inicialización de `.railwayignore` nativo, protegiendo llaves secretas (`.env`) y eliminando lastres como bases `__pycache__` y entornos virtuales pesados de la imagen de Railway, permitiendo reintegros de memoria ultra-ligeros.
- ✅ **Transición de Arquitectura Persistente y Cloud:** Migración completa exitosa desde una base de datos local SQLite a un motor cloud en **PostgreSQL (Railway)** garantizando alta disponibilidad.
- ✅ **Anti-Pyramiding (Anti-DCA) & Survival of the Fittest:** Bloqueo estricto contra escaneos cruzados repetidos para un mismo par, e inicialización de lógicas de desplazamiento de stop loss si el riesgo satura la cartera.
- ✅ **Migración de SDK Inteligente & Reportes Forenses Multimodales:** Base de código conectada al último **SDK de Google GenAI (`google-genai`)** con capacidad productiva de Audio en streaming nativo e instantáneo, además del histórico forense enviado automáticamente por la red de Telegram con análisis de rentabilidad exactos (MFE/MAE).
- ✅ **Chandelier Exit & Motor de Liquidaciones en Tiempo Real:** Integración profunda algorítmica de Stops Dinámicos (*Chandelier Ratchet a 3x ATR*). Desarrollo de un *Watchdog Manager* con un cronjob en APScheduler de ultra-baja latencia (30 segundos) diseñado para escaneo agresivo e intercepción de Stop Loss, acoplado al canal de Telegram, con certificaciones QA en verde.
- ✅ **Corrección de "ATR Cero" & Fallback Matemático:** Mitigación del bug crítico de autoliquidaciones instantáneas implementando un fallback protector (1.5% del precio) en la estrategia VAM-1.2 y un blindaje secundario cruzado a nivel de base de datos dentro del enrutador de cartera de PostgreSQL.
- ✅ **Supresión de Alertas "Phantom" de Telegram:** Reorganización del árbol asíncrono para supeditar la confirmación final de Telegram a la transacción positiva exitosa de la capa de persistencia (PostgreSQL), erradicando las notificaciones sobre operaciones invisibles.
- ✅ **Panel de Inbox Forense y Refactorización Frontend:** Implementación de `InboxWidget.tsx`, un sistema interactivo de notificaciones tipo campana (Deep Premium Dark) en el Header superior. Creación de nuevos endpoints REST (`/api/inbox`) para servir reportes cognitivos y resultados forenses generados por el portfolio manager.

**Limpieza y Reducción de Deuda Técnica (Hoy):**
- 🗑️ **Eliminación del Componente de Reportes Clásico:** Se destruyó permanentemente el componente `ReportPanel.tsx` y todas las referencias de "Reportes Forenses" estáticas en la estructura principal del Frontend (`page.tsx`). Esto unifica la experiencia de evaluación cognitiva 100% dentro del nuevo subsistema de Inbox flotante.

---

## 6. Próximos Pasos

A futuro, el ecosistema SOFIA IA tiene un pipeline de desarrollo escalonado:

1. **Integración Bidireccional y Paneles Forenses en el Dashboard Web:**  
   Expandir el Frontend recíen rediseñado para incluir gráficos de calor, visualización forense de las operaciones capturadas en base de datos, resúmenes PnL globales en tiempo real interactuando con los nuevos Endpoints FastAPI.
2. **Integración de Inferencia de Machine Learning Pura:**  
   Inyectar los datos del histórico forense y de Momentum en algoritmos de ML/IA en el cerebro para sintonizar y optimizar iterativamente los parámetros del SL/TP adaptándose a la propia narrativa individual de cada criptoactivo.
