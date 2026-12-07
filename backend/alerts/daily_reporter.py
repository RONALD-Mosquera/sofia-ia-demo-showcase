import logging
import asyncio
from pathlib import Path
from google import genai
from google.genai import types
import os

from config import GEMINI_API_KEY
from alerts.portfolio_manager import portfolio_manager

logger = logging.getLogger(__name__)

async def generate_daily_text_report(report_type: str = "DIARIO", symbol: str = None) -> dict:
    if not GEMINI_API_KEY:
        logger.error("GEMINI_API_KEY no detectado. Modo forense de voz anulado.")
        return {}

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)

        # PASO 1: Generacion The The the de The the Data the Consolidada The
        if report_type == "SEMANAL":
            forensic_data = portfolio_manager.get_daily_forensic_data(days=7)
            time_label = "7 DÍAS"
        elif report_type == "ESPECIFICO_MONEDA" and symbol:
            forensic_data = portfolio_manager.get_symbol_forensic_data(symbol)
            time_label = f"HISTÓRICO DE {symbol}"
        else:
            forensic_data = portfolio_manager.get_daily_forensic_data(days=1)
            time_label = "24H"

        if forensic_data.get("message") == "SIN OPERACIONES EN ESTE PERIODO":
            return {"text": f"No se han registrado operaciones para el filtro {report_type} ({time_label}).", "audio_path": ""}
        
        win_rate = forensic_data.get("win_rate", 0.0)
        pnl_total = forensic_data.get("pnl_total", 0.0)
        trades = forensic_data.get("trades", [])

        # Buscar la operacion the the maestra y the de aprendizaje
        mejor_trade = None
        peor_trade = None
        if trades:
            mejor_trade = max(trades, key=lambda x: x["pnl"])
            peor_trade = min(trades, key=lambda x: x["pnl"])
        
        if report_type == "SEMANAL":
            cap_inicial = 1000.0
            cap_actual = cap_inicial + pnl_total
            estado_raw = f"""
Operaciones en últimos {time_label}: {len(trades)}
Ganancia Neta (PnL): ${pnl_total:.2f}
Win Rate: {win_rate:.1f}%
Capital Inicial: ${cap_inicial:.2f} -> Capital Final: ${cap_actual:.2f}

Operacion Maestra (Mejor PnL): {mejor_trade['symbol'] if mejor_trade else 'N/A'}, PnL Resultante: ${mejor_trade['pnl']:.2f} if mejor_trade else 0
Operacion de Aprendizaje (Falla tecnica): {peor_trade['symbol'] if peor_trade else 'N/A'}, PnL Resultante: ${peor_trade['pnl']:.2f} if peor_trade else 0
"""
        else:
            estado_raw = f"""
Operaciones en últimos {time_label}: {len(trades)}
Ganancia Neta (PnL): ${pnl_total:.2f}
Win Rate: {win_rate:.1f}%

Operacion Maestra (Mejor PnL): {mejor_trade['symbol'] if mejor_trade else 'N/A'}, PnL Resultante: ${mejor_trade['pnl']:.2f} if mejor_trade else 0
Operacion de Aprendizaje (Falla tecnica): {peor_trade['symbol'] if peor_trade else 'N/A'}, PnL Resultante: ${peor_trade['pnl']:.2f} if peor_trade else 0
"""

        # PASO 2: SCRIPT DE AUDIO PROFUNDO
        prompt = (
            f"Asume el rol de Senior Data Scientist & AI Audio Engineer de VAM Quant.\n"
            f"Crea el reporte de voz local para el modo {report_type} (tono estilo Bloomberg, 3 minutos aprox).\n"
            "Estructura:\n"
            "1. Resumen Ejecutivo (Estado actual y rendimiento)\n"
            "2. Análisis de Campo (Entradas del bot, Fénix, Correlacion).\n"
            "3. Lecciones de Machine Learning (Patrones de error detected).\n"
            "4. Perspectiva (Calor actual y aperturas de las bolsas).\n\n"
            f"DATOS DEL BACKEND EN {time_label}:\n{estado_raw}\n\n"
            "Escribe exactly lo que leerá la voz."
        )

        config = types.GenerateContentConfig(
            system_instruction=(
                "Actúa como un Analista Forense de alto nivel y presentador senior de noticias financieras de Bloomberg. "
                "Usa un tono profesional, pausado y enfatiza las métricas de PnL y riesgo con autoridad.\n\n"
                "REGLAS ESTRICTAS DE ENTREGA:\n"
                "1. PnL Primero: Es obligatorio que la primera línea de cualquier informe empiece con el PnL neto (ej. 'PnL NETO: +12.50 USD'). No saludes antes de dar este dato.\n"
                "2. Cero Preguntas Finales: Tienes prohibido cerrar el mensaje con preguntas tipo '¿Desea algo más?' o '¿Desea el audio?'. Tu respuesta debe ser una entrega de datos final.\n"
                "3. Silencio sobre el Audio: No menciones que vas a enviar un audio ni preguntes si el usuario lo quiere. El sistema ya lo gestiona automáticamente en el backend."
            )
        )

        logger.info("Solicitando reporte multimodal (texto + audio) nativo a Gemini...")
        response = await client.aio.models.generate_content(
            model="gemini-3.1-flash-lite-preview",
            contents=prompt,
            config=config
        )
        
        audio_script = ""
        
        if response.candidates and response.candidates[0].content.parts:
            for part in response.candidates[0].content.parts:
                if part.text:
                    audio_script += part.text
        
        if not audio_script and getattr(response, "text", ""):
            audio_script = response.text

        return {
            "text": audio_script
        }
    except Exception as e:
        logger.error(f"Falla crítica en generador de reportes diarios: {e}")
        return {}
