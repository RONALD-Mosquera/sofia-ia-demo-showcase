"""
scanner/binance_feed.py — Ingesta asíncrona de datos desde Binance REST API.

Utiliza httpx (async) para consumir endpoints públicos de Binance sin necesidad
de credenciales. Cumple estrictamente con el stack de EXPERTO_QUANT_SCANNER_BOT:
  - Sin bucles for en cálculos; operaciones vectorizadas con pandas/numpy.
  - Índice del DataFrame como datetime UTC.
  - dropna() garantizado para series temporales limpias.
  - Logging estructurado de errores de red con símbolo afectado.
"""

import logging
from typing import Optional

import httpx
import numpy as np
import pandas as pd

from config import (
    BINANCE_BASE_URL,
    BINANCE_OHLCV_LIMIT,
    TIMEFRAMES,
)

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────
# Stablecoins a excluir del universo de activos
# ─────────────────────────────────────────────
_STABLECOINS: set[str] = {
    "USDCUSDT", "BUSDUSDT", "TUSDUSDT",
    "FDUSDUSDT", "DAIUSDT", "USDPUSDT",
}

# ─────────────────────────────────────────────
# Mapeo de timeframe legible → parámetro Binance REST
# ─────────────────────────────────────────────
_TIMEFRAME_MAP: dict[str, str] = {
    "1m": "1m", "3m": "3m", "5m": "5m", "15m": "15m", "30m": "30m",
    "1h": "1h", "2h": "2h", "4h": "4h", "6h": "6h", "8h": "8h", "12h": "12h",
    "1d": "1d", "3d": "3d", "1w": "1w", "1M": "1M",
}

# Columnas devueltas por el endpoint /klines de Binance
_KLINE_COLUMNS: list[str] = [
    "timestamp", "open", "high", "low", "close", "volume",
    "close_time", "quote_asset_volume", "num_trades",
    "taker_buy_base_volume", "taker_buy_quote_volume", "ignore",
]

# Columnas que conservamos en el DataFrame final
_OHLCV_COLUMNS: list[str] = ["open", "high", "low", "close", "volume"]


# ─────────────────────────────────────────────
# get_top_50_symbols
# ─────────────────────────────────────────────

async def get_top_50_symbols() -> list[str]:
    """
    Retorna los 50 símbolos USDT con mayor volumen de negociación en 24h.

    Consulta el endpoint público /api/v3/ticker/24hr de Binance, filtra
    únicamente los pares terminados en 'USDT', ordena por quoteVolume
    descendente y toma los 50 primeros.

    Returns:
        Lista de símbolos en formato 'BTCUSDT', ordenados por volumen 24h.

    Raises:
        httpx.HTTPStatusError: Si Binance responde con código de error HTTP.
        httpx.RequestError: Si hay un fallo de red al conectar con Binance.
    """
    url = f"{BINANCE_BASE_URL}/api/v3/ticker/24hr"

    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            response = await client.get(url)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            logger.error(
                "Error HTTP al obtener tickers 24h: status=%s url=%s",
                exc.response.status_code,
                url,
            )
            return []
        except httpx.RequestError as exc:
            logger.error(
                "Error de red al obtener tickers 24h: %s — url=%s",
                exc,
                url,
            )
            return []

    tickers: list[dict] = response.json()

    # ── Filtrado 100% vectorizado: pares USDT sin stablecoins ──
    df_tickers = pd.DataFrame(tickers)[["symbol", "quoteVolume"]]
    df_tickers["quoteVolume"] = df_tickers["quoteVolume"].astype(float)

    mask = (
        df_tickers["symbol"].str.endswith("USDT")
        & ~df_tickers["symbol"].isin(_STABLECOINS)
        & (df_tickers["quoteVolume"] >= 15000000.0)
    )
    top_50: list[str] = (
        df_tickers[mask]
        .sort_values("quoteVolume", ascending=False)
        .head(50)["symbol"]
        .tolist()
    )

    logger.info(
        "get_top_50_symbols: %d pares USDT válidos encontrados → tomando top 50.",
        df_tickers[mask].shape[0],
    )

    return top_50

# ─────────────────────────────────────────────
# check_spread (Micro Escudo de Liquidez)
# ─────────────────────────────────────────────

async def check_spread(symbol: str) -> bool:
    """
    Evalúa si la liquidez inmediata en libro (Spread) es segura para operar.
    Spread máximo permitido: <= 0.3% (0.003).
    """
    url = f"{BINANCE_BASE_URL}/api/v3/ticker/bookTicker"
    params = {"symbol": symbol}
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            bidPrice = float(data.get("bidPrice", 0.0))
            askPrice = float(data.get("askPrice", 0.0))
            if bidPrice == 0.0:
                return False
            spread_pct = (askPrice - bidPrice) / bidPrice
            return spread_pct <= 0.003
        except Exception as e:
            logger.error("Error en check_spread [%s]: %s", symbol, e)
            return False

# ─────────────────────────────────────────────
# get_ohlcv
# ─────────────────────────────────────────────

async def get_ohlcv(
    symbol: str,
    limit: int = BINANCE_OHLCV_LIMIT,
    timeframe: Optional[str] = None,
) -> pd.DataFrame:
    """
    Descarga velas OHLCV de Binance superando el límite the the 1000 mediante paginación.
    """
    clean_symbol: str = symbol.replace("/", "")
    tf = timeframe or TIMEFRAMES[0]
    binance_interval: str = _TIMEFRAME_MAP.get(tf, "1h")
    url = f"{BINANCE_BASE_URL}/api/v3/klines"

    async with httpx.AsyncClient(timeout=20.0) as client:
        try:
            # 1. Petición A: Las velas más the Thecientes (hasta 1000)
            first_limit = min(limit, 1000)
            params = {"symbol": clean_symbol, "interval": binance_interval, "limit": first_limit}
            
            resp1 = await client.get(url, params=params)
            resp1.raise_for_status()
            raw1 = resp1.json()
            
            if not raw1:
                return pd.DataFrame()
                
            raw2 = []
            # 2. Petición B: Si the the necesitamos the The más de 1000
            if limit > 1000:
                remaining_limit = limit - 1000
                oldest_timestamp = raw1[0][0] # Timestamp de la vela más antigua the 
                
                params2 = {
                    "symbol": clean_symbol,
                    "interval": binance_interval,
                    "limit": remaining_limit,
                    "endTime": oldest_timestamp - 1
                }
                resp2 = await client.get(url, params=params2)
                resp2.raise_for_status()
                raw2 = resp2.json()

        except httpx.HTTPStatusError as exc:
            logger.error("Error HTTP en get_ohlcv [%s]: status=%s", symbol, exc.response.status_code)
            return pd.DataFrame()
        except httpx.RequestError as exc:
            logger.error("Error de de red en get_ohlcv [%s]: %s", symbol, exc)
            return pd.DataFrame()

    # 3. Concatenación cronológica: [Las antiguas] + [Las recientes]
    raw_combined = raw2 + raw1
    
    if not raw_combined:
        return pd.DataFrame()

    df = pd.DataFrame(raw_combined, columns=_KLINE_COLUMNS)
    df.index = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
    df.index.name = "datetime"
    df = df[_OHLCV_COLUMNS].astype(np.float64)
    df = df.dropna()

    logger.debug(
        "get_ohlcv [%s]: %d velas descargadas (tf=%s, param_limit=%d).",
        symbol, len(df), binance_interval, limit
    )

    return df
