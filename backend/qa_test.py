import asyncio
import logging
import sys
from pathlib import Path

# Resolver Python path
sys.path.append(str(Path(__file__).resolve().parent))

from config import TIMEFRAMES
from scanner.binance_feed import get_top_50_symbols
from alerts.proximity_checker import check_proximity
from alerts.signal_engine import evaluate_all

logging.basicConfig(level=logging.INFO, format="%(asctime)s — %(levelname)s — QA SUBAGENT — %(message)s")
logger = logging.getLogger(__name__)

async def test_pipeline():
    try:
        logger.info("Iniciando Pruebas Unitarias Integradas...")
        
        # 1. Obtencion del Top 50
        symbols = await get_top_50_symbols()
        if not symbols:
            logger.error("Fallo obteniendo las monedas de Binance.")
            return
            
        test_syms = symbols[:5]
        logger.info(f"Top 5 conseguidas: {test_syms}")
        
        # 2. Testing Proximity
        logger.info("Testeando Proximity Checker (Super Fenix distancias)...")
        all_prox = []
        for tf in TIMEFRAMES:
            prox = await check_proximity(test_syms, timeframe=tf)
            all_prox.extend(prox)
        logger.info(f"Proximity Final: {len(all_prox)} avisos detectados. Estructura: {all_prox}")
        
        # 3. Testing Signal Engine
        logger.info("Testeando Signal Engine (VAM-1.2 + Fenix)...")
        all_signals = []
        for tf in TIMEFRAMES:
            signals = await evaluate_all(test_syms, timeframe=tf)
            all_signals.extend(signals)
        logger.info(f"Signals Final: {len(all_signals)} senales procesadas. Estructura: {all_signals}")

        logger.info("PRUEBAS DE QA COMPLETADAS CON EXITO (0 crashes)")
    except Exception as e:
        logger.error(f"Falla crítica en QA: {e}")

if __name__ == "__main__":
    asyncio.run(test_pipeline())
