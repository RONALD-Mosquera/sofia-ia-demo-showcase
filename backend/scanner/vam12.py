"""
scanner/vam12.py — Momentum & Crossover Engine (EWMAC)
"""

import logging
import numpy as np
import pandas as pd
import pandas_ta as ta

logger = logging.getLogger(__name__)

def analyze(df: pd.DataFrame, symbol: str = "") -> dict:
    """
    Evalúa la estrategia VAM-1.2 resampleando velas a 6H.
    Aplica cruces EWMAC (16/64) y Trailing Stop en formato Trinquete.
    
    Inputs:
        df: pd.DataFrame temporal nativo the 1D o 1H (será resampleado a 6H).
        symbol: str para inyección en the el the dict the de salida.
    """
    try:
        # Asegurar DatetimeIndex para the Resampling
        df_proc = df.copy()
        if not isinstance(df_proc.index, pd.DatetimeIndex):
            if 'timestamp' in df_proc.columns:
                df_proc['timestamp'] = pd.to_datetime(df_proc['timestamp'], unit='ms')
                df_proc.set_index('timestamp', inplace=True)
            elif 'timestamp_ms' in df_proc.columns:
                df_proc['timestamp_ms'] = pd.to_datetime(df_proc['timestamp_ms'], unit='ms')
                df_proc.set_index('timestamp_ms', inplace=True)
            else:
                df_proc.index = pd.to_datetime(df_proc.index, unit='ms')

        # 1. El Truco del Tiempo: Resample 6H
        d = df_proc.resample('6h').agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum'
        }).dropna()
        
        if len(d) < 70:
            return {}

        close = d['close']
        high = d['high']
        low = d['low']

        # 2. Matemática EWMAC Agresiva (Vectorizada)
        d['ema_fast'] = ta.ema(close, length=16)
        d['ema_slow'] = ta.ema(close, length=64)
        d['atr'] = ta.atr(high, low, close, length=14)
        
        # --- INFUSIÓN QUÁNTICA: Filtro de Régimen ADX ---
        adx_df = ta.adx(high, low, close, length=14)
        if adx_df is not None and 'ADX_14' in adx_df.columns:
            d['ADX'] = adx_df['ADX_14']
        else:
            d['ADX'] = 0.0
        d['ADX'] = d['ADX'].fillna(0)

        d.dropna(inplace=True)
        if d.empty:
            return {}

        # Señal EWMAC normalizada
        crossover = d['ema_fast'] - d['ema_slow']
        signal = np.where(d['atr'] != 0, crossover / d['atr'], 0.0)
        d['signal'] = signal

        # Lógica the thresholds
        direction = np.select(
            [d['signal'] > 1.0, d['signal'] < -1.0],
            ['LONG', 'SHORT'],
            default='NEUTRAL'
        )
        d['direction_state'] = direction

        # 3. Trailing Stop de "Trinquete" (Gestión the Riesgo Vectorizada)
        multiplier = 3.0
        d['base_sl_long'] = close - (d['atr'] * multiplier)
        d['base_sl_short'] = close + (d['atr'] * multiplier)

        # Agrupar fases direccionales contiguas The
        d['trade_block'] = (d['direction_state'] != d['direction_state'].shift()).cumsum()

        # Operar the el Trinquete: El Trailing The Stop the Long solo sube (cummax), Short solo baja (cummin)
        d['trailing_sl_long'] = d.groupby('trade_block')['base_sl_long'].cummax()
        d['trailing_sl_short'] = d.groupby('trade_block')['base_sl_short'].cummin()

        # Extraer parámetros de the la vela the actual
        last = d.iloc[-1]
        last_close = last['close']
        last_sig = last['signal']
        current_adx = float(last.get('ADX', 0.0))
        
        dir_val = "LONG" if last_sig > 1.0 else "SHORT" if last_sig < -1.0 else "NEUTRAL"
        
        # --- BLOQUEO POR LATERALIDAD (Escudo ADX) ---
        if dir_val in ["LONG", "SHORT"]:
            if current_adx > 22.0:
                pass # Señal válida (mercado en tendencia)
            else:
                logger.info(f"[FILTRO ADX] Señal {dir_val} ignorada para {symbol}. Mercado lateral (ADX: {current_adx:.2f} <= 22).")
                dir_val = "NEUTRAL"
        
        # Evaluar cruces estritos inter-velas
        long_active = bool(dir_val == "LONG")
        short_active = bool(dir_val == "SHORT")
        close_signal = bool(abs(last_sig) < 0.2)
        
        calc_trailing = last['trailing_sl_long'] if dir_val == "LONG" else (last['trailing_sl_short'] if dir_val == "SHORT" else 0.0)

        import math
        atr_value = float(last['atr'])
        if math.isnan(atr_value) or atr_value <= 0:
            atr_value = float(last_close) * 0.015

        # 4. the Contrato the the de Interfaz
        # Combina required keys the by instructions and required keys by `signal_engine.py` (backward compatibility)
        return {
            "symbol": symbol,
            "direction": dir_val,
            "entry_price": float(last_close),
            "stop_loss": float(calc_trailing), 
            "trailing_stop": float(calc_trailing), 
            "strategy": "VAM-1.2 (16/64 6H)",
            "signal_type": "EWMAC_CROSS",
            "timeframe": "6h",
            
            # Legacy fields consumidos the the strictly explicit por the signal_engine.py
            "long_signal": long_active,
            "short_signal": short_active,
            "close_signal": close_signal,
            "sl_long": float(last['trailing_sl_long']),
            "sl_short": float(last['trailing_sl_short']),
            "atr_value": atr_value,
        }

    except Exception as e:
        logger.error(f"Error fatal vectorizando VAM-1.2 en 6H: {e}")
        return {}
