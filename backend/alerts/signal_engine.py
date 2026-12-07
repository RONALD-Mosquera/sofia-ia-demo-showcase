"""
alerts/signal_engine.py — Orquestador jerárquico de señales
"""
import asyncio
import logging

import sys
from pathlib import Path

# Fix de enrutamiento para permitir ejecución suelta o por Pylance (resuelve la raíz crypto_scanner_bot)
sys.path.append(str(Path(__file__).resolve().parent.parent))

from scanner.binance_feed import get_ohlcv
from scanner.super_fenix import analyze as fenix_analyze
from scanner.vam12 import analyze as vam_analyze

logger = logging.getLogger(__name__)

async def evaluate_all(symbols: list[str], timeframe: str) -> list[dict]:
    try:
        if not symbols: return []
        tasks = [get_ohlcv(sym, timeframe=timeframe) for sym in symbols]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        alerts = []

        for symbol, df in zip(symbols, results):
            if isinstance(df, Exception) or df.empty:
                continue
                
            fenix = fenix_analyze(df)
            vam = vam_analyze(df)
            
            if not fenix or not vam:
                continue

            cycle = fenix.get("cycle", "")
            rsi_state = fenix.get("rsi_state", "neutral")
            
            # FASE 1: FILTRO MACRO
            v_long = vam.get("long_signal", False)
            v_short = vam.get("short_signal", False)
            v_close = vam.get("close_signal", False)

            if cycle == "bear":
                v_long = False
            if cycle == "bull":
                v_short = False

            # FASE 2: VAM-1.2 aprueba si super fenix permite direccion
            direction = ""
            if v_long:
                direction = "LONG"
            elif v_short:
                direction = "SHORT"
            elif v_close:
                direction = "CLOSE"
            else:
                continue

            # Extraccion segura
            entry = fenix["current_price"]
            sl = vam["sl_long"] if direction == "LONG" else vam["sl_short"]
            ts = fenix["trailing_support"] if direction == "LONG" else fenix["trailing_resistance"]
            
            # Division por cero prevención
            sl_pct = 0.0
            if entry > 0 and direction in ["LONG", "SHORT"]:
                sl_pct = abs(entry - sl) / entry

            strat = "VAM-1.2"
            if (direction == "LONG" and fenix.get("long_signal")) or (direction == "SHORT" and fenix.get("short_signal")):
                strat = "COMBINED"

            alerts.append({
                "symbol": symbol,
                "direction": direction,
                "entry_price": float(entry),
                "stop_loss": float(sl),
                "stop_loss_pct": float(sl_pct),
                "trailing_stop": float(ts),
                "cycle": str(cycle),
                "rsi_state": str(rsi_state),
                "fenix_approved": bool(cycle == "bull" if direction=="LONG" else (cycle=="bear" if direction=="SHORT" else True)),
                "strategy": strat,
                "signal_type": "CONFIRMATION",
                "timeframe": timeframe
            })
                
        return alerts
    except Exception as e:
        logger.error("Error catastrófico en signal engine: %s", e)
        return []
