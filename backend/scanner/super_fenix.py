"""
scanner/super_fenix.py — Estrategia macro direccional
"""

import logging
import numpy as np
import pandas as pd
import pandas_ta as ta

logger = logging.getLogger(__name__)

def analyze(df: pd.DataFrame) -> dict:
    try:
        if len(df) < 200:
            return {}

        d = df.copy()
        close = d["close"]
        low = d["low"]
        high = d["high"]

        # Indicadores
        d["ema_50"] = ta.ema(close, length=50)
        d["ema_200"] = ta.ema(close, length=200)
        d["rsi"] = ta.rsi(close, length=14)
        d["support"] = low.rolling(window=20).min()
        d["resistance"] = high.rolling(window=20).max()
        d["trailing_support"] = low.rolling(window=5).min()
        d["trailing_resistance"] = high.rolling(window=5).max()

        # Vectorización Estricta
        d["cycle"] = np.where(close > d["ema_200"], "bull", "bear")
        
        # RSI state
        rsi_array = d["rsi"]
        d["rsi_state"] = np.where(rsi_array < 30, "cheap", np.where(rsi_array > 70, "expensive", "neutral"))

        d["long_signal"] = (d["cycle"] == "bull") & (rsi_array < 35) & (close <= d["support"] * 1.02)
        d["short_signal"] = (d["cycle"] == "bear") & (rsi_array > 65) & (close >= d["resistance"] * 0.98)

        last = d.iloc[-1]
        if pd.isna(last["ema_200"]):
            return {}

        return {
            "ema_50": float(last["ema_50"]),
            "ema_200": float(last["ema_200"]),
            "rsi": float(last["rsi"]),
            "support": float(last["support"]),
            "resistance": float(last["resistance"]),
            "trailing_support": float(last["trailing_support"]),
            "trailing_resistance": float(last["trailing_resistance"]),
            "cycle": str(last["cycle"]),
            "rsi_state": str(last["rsi_state"]),
            "current_price": float(last["close"]),
            "long_signal": bool(last["long_signal"]),
            "short_signal": bool(last["short_signal"]),
        }
    except Exception as e:
        logger.error("Error en analyze (Super Fénix): %s", e)
        return {}
