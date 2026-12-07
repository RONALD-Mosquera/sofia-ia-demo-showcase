"""
alerts/proximity_checker.py — Distancias porcentuales con filtro de RSI
"""

import asyncio
import logging

import sys
from pathlib import Path

# Añadimos la raíz del proyecto para resolver dependencias tanto si se importa o se ejecuta suelto.
sys.path.append(str(Path(__file__).resolve().parent.parent))

from config import PROXIMITY_THRESHOLD
from scanner.binance_feed import get_ohlcv
from scanner.super_fenix import analyze

logger = logging.getLogger(__name__)

async def check_proximity(symbols: list[str], timeframe: str) -> list[dict]:
    try:
        if not symbols: return []
        tasks = [get_ohlcv(sym, timeframe=timeframe) for sym in symbols]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        alerts = []

        for symbol, df in zip(symbols, results):
            if isinstance(df, Exception) or df.empty:
                continue
                
            fenix = analyze(df)
            if not fenix: continue

            p = fenix.get("current_price", 0.0)
            cyc = fenix.get("cycle", "")
            supp = fenix.get("support", 0.0)
            res = fenix.get("resistance", 0.0)
            rsi = fenix.get("rsi", 50.0)

            # Para evitar zerodivision
            if p <= 0 or supp <= 0 or res <= 0:
                continue

            if cyc == "bull":
                dist = abs(p - supp) / supp
                if dist <= PROXIMITY_THRESHOLD and rsi < 40:
                    alerts.append({
                        "symbol": symbol,
                        "direction": "approaching_long",
                        "current_price": float(p),
                        "target_zone": float(supp),
                        "distance_pct": float(dist * 100),
                        "cycle": cyc,
                        "rsi": float(rsi),
                        "timeframe": timeframe
                    })
            elif cyc == "bear":
                dist = abs(p - res) / res
                if dist <= PROXIMITY_THRESHOLD and rsi > 60:
                    alerts.append({
                        "symbol": symbol,
                        "direction": "approaching_short",
                        "current_price": float(p),
                        "target_zone": float(res),
                        "distance_pct": float(dist * 100),
                        "cycle": cyc,
                        "rsi": float(rsi),
                        "timeframe": timeframe
                    })
        return alerts
    except Exception as e:
        logger.error("Error crash proximity engine: %s", e)
        return []
