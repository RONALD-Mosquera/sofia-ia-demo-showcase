"""
config.py — Configuración centralizada del Crypto Scanner Bot.

Regla de arquitectura:
  - SECRETS  → se cargan desde .env via python-dotenv (API keys, tokens).
  - CONSTANTES → valores fijos en código, nunca en .env.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Resuelve .env relativo al propio config.py, independiente del CWD
_ENV_PATH = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=_ENV_PATH)

# ─────────────────────────────────────────────
# Binance  (secrets desde .env / constantes fijas en código)
# ─────────────────────────────────────────────
BINANCE_API_KEY: str = os.getenv("BINANCE_API_KEY", "")
BINANCE_API_SECRET: str = os.getenv("BINANCE_API_SECRET", "")

BINANCE_BASE_URL: str = "https://api.binance.com"
BINANCE_OHLCV_LIMIT: int = 1500  # histórico extendido para trinquete 6H/1D
TIMEFRAMES: list[str] = ["1h"]   # granularidad temporal mínima the the the para el resampling.
TOP_N_ASSETS: int = 50           # universo dinámico: top N por volumen 24h
QUOTE_ASSET: str = "USDT"        # moneda de cotización para filtrado



# Google Gemini Auth
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")

# ─────────────────────────────────────────────
# Configuración del escáner (horarios en UTC)
# Estrategia Super Fénix
# ─────────────────────────────────────────────
EMA_FAST: int = 16               # EMA rápida para cruce de tendencia
EMA_SLOW: int = 64               # EMA lenta para cruce de tendencia
EMA_MACRO: int = 200             # EMA macro para filtro de tendencia primaria
EMA_TREND: int = 50              # EMA intermedia de confirmación de tendencia

RSI_PERIOD: int = 14             # período RSI Wilder
RSI_OVERBOUGHT: int = 70         # umbral sobrecompra
RSI_OVERSOLD: int = 30           # umbral sobreventa

ATR_MULTIPLIER_TRAILING: float = 3.0   # multiplicador ATR para trailing stop
TRAILING_PERIOD: int = 5               # período de velas para trailing

SUPPORT_RESISTANCE_PERIOD: int = 20    # ventana para cálculo de S/R
PROXIMITY_THRESHOLD: float = 0.04      # distancia máx. aceptada a S/R (4%)

STOP_LOSS_MIN_PCT: float = 0.10        # stop-loss mínimo dinámico (10%)
STOP_LOSS_MAX_PCT: float = 0.15        # stop-loss máximo dinámico (15%)

# ─────────────────────────────────────────────
# Estrategia VAM-1.2
# ─────────────────────────────────────────────
EWMAC_ENTRY_THRESHOLD: float = 1.0     # umbral mínimo EWMAC normalizado para entrada
EWMAC_EXIT_THRESHOLD: float = 0.2      # umbral mínimo EWMAC normalizado para salida

# ─────────────────────────────────────────────
# Sistema de Alertas
# ─────────────────────────────────────────────
# "dry_run" → solo loguea en consola | "live" → envía mensajes a Telegram
ALERT_MODE: str = os.getenv("ALERT_MODE", "dry_run")
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

# ─────────────────────────────────────────────
# Scheduler (APScheduler)
# ─────────────────────────────────────────────
SCAN_HOUR_UTC: int = 0              # hora UTC del escaneo diario principal
SCAN_MINUTE_UTC: int = 5            # minuto UTC del escaneo diario principal
PROXIMITY_INTERVAL_HOURS: int = 4   # intervalo de re-escaneo de proximidad a S/R
SCHEDULER_TIMEZONE: str = "UTC"
SCHEDULER_MAX_INSTANCES: int = 1    # máximo 1 instancia concurrente del job
