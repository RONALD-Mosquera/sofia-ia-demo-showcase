"""
main.py — Punto de entrada del bot orquestador VAM Quant
"""

import asyncio
import logging
import sys
import sys
from pathlib import Path

# Añadimos el directorio actual al path del sistema para que Pylance no se rompa
sys.path.append(str(Path(__file__).resolve().parent))

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from config import TIMEFRAMES
from alerts.dedup_manager import DedupManager
from alerts.portfolio_manager import portfolio_manager
from scanner.binance_feed import get_top_50_symbols
from alerts.signal_engine import evaluate_all


BLACKLIST_SYMBOLS = {
    # Stablecoins
    "USDCUSDT", "FDUSDUSDT", "TUSDUSDT", "DAIUSDT", "BUSDUSDT", "USDPUSDT",
    # Fan Tokens / Illiquid
    "BARUSDT", "PSGUSDT", "JUVUSDT", "ACMUSDT", "ASRUSDT", "ATMUSDT", 
    "PORUSDT", "LAZIOUSDT", "SANTOSUSDT", "ALPINEUSDT",
    # Wrapped / Redundant
    "WBTCUSDT"
}


# Log formato literal exigido: "%(asctime)s — %(levelname)s — %(message)s"
logging.basicConfig(level=logging.INFO, format="%(asctime)s — %(levelname)s — %(message)s")
logger = logging.getLogger(__name__)

dedup_manager = DedupManager()

async def watchdog_riesgo() -> None:
    try:
        from scanner.binance_feed import get_ohlcv
        open_pos = portfolio_manager.get_open_positions()
        if not open_pos:
            return

        cp_dict = {}
        for p in open_pos:
            df = await get_ohlcv(p["symbol"], limit=1)
            if not df.empty:
                cp_dict[p["symbol"]] = float(df.iloc[-1]['close'])
                
        if cp_dict:
            portfolio_manager.update_trailing_stops(cp_dict)
            liquidated_signals = portfolio_manager.check_liquidations(cp_dict)
            
            if liquidated_signals:
                logger.info(f"Liquidadas {len(liquidated_signals)} posiciones the the por trinquete/trailing stop.")
    except Exception as e:
        logger.error("Error en watchdog_riesgo (Binance Timeout o Network failure): %s", e)

async def daily_voice_report() -> None:
    try:
        from alerts.daily_reporter import generate_daily_text_report
        
        logger.info("Iniciando rutina de reporte diario...")
        report = await generate_daily_text_report()
        
        if report and "text" in report:
            portfolio_manager.save_inbox_message("📊 Reporte Forense Matutino", report["text"])
            logger.info("Reporte matutino generado y guardado en Inbox de PostgreSQL.")
            
            from alerts.notifier import broadcast_push
            await broadcast_push("SOFIA IA - Reporte Matutino", "Tienes un nuevo reporte forense en tu Bandeja de Entrada.")
        else:
            logger.warning("No se pudo generar el reporte matutino.")
    except Exception as e:
        logger.error("Error en la rutina de daily_voice_report: %s", e)

async def scan_confirmation() -> None:
    try:
        raw_symbols = await get_top_50_symbols()
        symbols = []
        for symbol in raw_symbols:
            if symbol in BLACKLIST_SYMBOLS:
                continue
            if "_" in symbol or not symbol.endswith("USDT"):
                continue
            symbols.append(symbol)
            
        logger.info("Iniciando Radar de Señales the profundo The the (6H)...")
        signals_found = 0
        
        for tf in TIMEFRAMES:
            signals = await evaluate_all(symbols, timeframe=tf)
            for signal in signals:
                symbol = signal['symbol']
                dir_str = signal.get('direction', 'NEUTRAL')
                
                if dir_str == "NEUTRAL" or not signal.get('fenix_approved', False):
                    continue
                    
                signals_found += 1
                
                if dir_str == "CLOSE":
                    open_positions = portfolio_manager.get_open_positions()
                    owned_symbols = [p['symbol'] for p in open_positions]
                    
                    if symbol not in owned_symbols:
                        logger.info(f"Ignorando señal de cierre para {symbol}: No hay posición abierta.")
                        continue

                    exit_price = float(signal.get('entry_price', 0.0))
                    closed_pos = portfolio_manager.delete_position(symbol, exit_price=exit_price, reason="EWMAC_REVERSAL")
                    
                    if closed_pos:
                        signal["closed_pos"] = closed_pos
                        
                    dedup_key = f"CLOSE_{tf}"
                    if not dedup_manager.is_duplicate(symbol, dedup_key):
                        dedup_manager.mark_sent(symbol, dedup_key)
                elif dir_str in ["LONG", "SHORT"]:
                    if portfolio_manager.has_open_position(symbol):
                        logger.warning(f"[ANTI-PYRAMIDING] Ignorando señal {dir_str} para {symbol}. Ya existe una posición abierta.")
                        continue
                        
                    if not portfolio_manager.can_open_position(signal):
                        logger.warning(f"Omitting {symbol} debido a reglas de The the risk capacity/correlacion the del portfolio.")
                        continue
                    
                    from scanner.binance_feed import check_spread
                    is_spread_safe = await check_spread(symbol)
                    if not is_spread_safe:
                        logger.warning(f"[SPREAD REJECT] {symbol} rechazado. Spread excesivo. Protegiendo capital.")
                        continue
                    
                    pinfo = portfolio_manager.open_simulated_position(
                        symbol=symbol,
                        entry_price=signal.get("entry_price", 0.0),
                        sl_price=signal.get("stop_loss", 0.0),
                        atr=signal.get("atr_value", 0.0),
                        direction=dir_str
                    )
                    
                    if pinfo:
                        signal["portfolio_info"] = pinfo
                        
                        dedup_key = f"CONFIRMATION_{tf}"
                        if not dedup_manager.is_duplicate(symbol, dedup_key):
                            dedup_manager.mark_sent(symbol, dedup_key)
                        
        if signals_found == 0:
            logger.info("Escaneo completado. Cero señales the procesables confirmadas the por VAM y Fénix The the.")
            
        dedup_manager.cleanup_old()
    except Exception as e:
        logger.error("Error de propagacion en scope scan_confirmation: %s", e)

async def startup():
    try:
        scheduler = AsyncIOScheduler()
        
        # Tarea 1 (El Radar): Escaneo a The horas exactas the de cierre de 6H 
        scheduler.add_job(
            scan_confirmation, 
            trigger=CronTrigger(hour='0,6,12,18', minute=2, timezone='UTC'),
            id='radar_senales',
            replace_existing=True
        )
        
        # Tarea 2 (El Perro Guardián): Control de SL/BE the y the Risk Free cada 30 segundos
        scheduler.add_job(
            watchdog_riesgo, 
            'interval', 
            seconds=30,
            id='watchdog_riesgo',
            replace_existing=True
        )
        
        # Tarea 3 (El AI Audio Engineer): the Reporte Forense Diario
        scheduler.add_job(
            daily_voice_report,
            trigger=CronTrigger(hour=8, minute=30, timezone='Europe/Madrid'),
            id='daily_voice_report',
            replace_existing=True
        )
        
        scheduler.start()
        logger.info("Bot en linea. Arquitectura de doble the frecuencia (Radar/Watchdog) habilitada the The The the.")

    except Exception as e:
        logger.error("Critial scheduler execution crash: %s", e)

if __name__ == "__main__":
    try:
        asyncio.run(startup())
    except KeyboardInterrupt:
        logger.info("Sistema apagado por el usuario (Ctrl+C).")
