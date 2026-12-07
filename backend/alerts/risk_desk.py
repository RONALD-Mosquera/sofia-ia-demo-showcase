import logging
import json
from scanner.binance_feed import get_ohlcv
from scanner.vam12 import analyze as vam_analyze
from scanner.super_fenix import analyze as fenix_analyze

logger = logging.getLogger(__name__)

async def audit_manual_trade(symbol: str, entry_price: float, direction: str) -> str:
    """
    Risk Desk Auditor para operaciones manuales.
    Calcula el Stop Loss basado en ATR 6H y Take Profit basado en clústers de Super Fénix.
    """
    try:
        direction = direction.upper()
        # Lógica de Datos: 1500 velas de 1H
        df = await get_ohlcv(symbol, limit=1500)
        if df.empty:
            return json.dumps({"error": f"No se pudo descargar datos para {symbol}."})
            
        # Cálculo de Riesgo (VAM-1.2)
        vam_result = vam_analyze(df, symbol)
        if not vam_result:
            return json.dumps({"error": f"VAM-1.2 falló al inicializar para {symbol}."})
            
        atr = vam_result.get("atr_value", 0.0)
        vam_trend = vam_result.get("direction", "NEUTRAL")
        
        # Stop loss dinámico base ATR * 3.0
        if direction == "LONG":
            stop_loss = entry_price - (atr * 3.0)
        elif direction == "SHORT":
            stop_loss = entry_price + (atr * 3.0)
        else:
            stop_loss = entry_price
            
        # Advertencia de Tendencia
        if vam_trend == direction:
            trend_warning = "ALINEADA con la macros-tendencia."
        else:
            trend_warning = f"CONTRATENDENCIA. Precaución: VAM-1.2 marca tendencia {vam_trend}."
            
        # Búsqueda de Liquidez (Take Profit)
        fenix_result = fenix_analyze(df)
        take_profit = "DESCUBRIMIENTO_DE_PRECIO"
        
        if fenix_result:
            if direction == "LONG":
                # Buscar en clústeres superiores
                resistances = [
                    fenix_result.get("resistance", 0),
                    fenix_result.get("trailing_resistance", 0)
                ]
                valid_res = [r for r in resistances if r > entry_price]
                if valid_res:
                    take_profit = min(valid_res)  # el más cercano mayor que entry
                    
            elif direction == "SHORT":
                # Buscar en clústeres inferiores
                supports = [
                    fenix_result.get("support", 0),
                    fenix_result.get("trailing_support", 0)
                ]
                valid_sup = [s for s in supports if s < entry_price]
                if valid_sup:
                    take_profit = max(valid_sup)  # el más cercano menor que entry
                    
        result_payload = {
            "symbol": symbol,
            "direction": direction,
            "entry_price": entry_price,
            "suggested_stop_loss": stop_loss,
            "suggested_take_profit": take_profit,
            "vam12_trend_status": trend_warning,
            "atr_6h": atr
        }
        
        return json.dumps(result_payload)
        
    except Exception as e:
        logger.error("Error en Risk Desk audit_manual_trade: %s", e)
        return json.dumps({"error": f"Error auditando la operación: {e}"})
