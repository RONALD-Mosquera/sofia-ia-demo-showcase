import json
import logging
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from google import genai
from google.genai import types
from config import GEMINI_API_KEY, TIMEFRAMES
from scanner.binance_feed import get_top_50_symbols
from alerts.proximity_checker import check_proximity
from alerts.signal_engine import evaluate_all
from alerts.risk_desk import audit_manual_trade

logger = logging.getLogger(__name__)

client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

# ─── AGENTE GEMINI HITL (Dual Payload) ───────────────────────────────────────

async def generate_analysis(signal_data: dict) -> dict:
    """
    Motor interactivo HITL (Human-In-The-Loop) para validación de señales en backend.
    Genera un Dual Payload (JSON) con Plan A y Plan B Seguro.
    """
    if not client:
        return _fallback_hitl_payload("GEMINI_API_KEY no configurado.")
        
    try:
        logger.info(f"Generando Dual Payload Cuantitativo HITL para la señal de mercado...")
        system_rules = (
            "Eres el Analista Cuantitativo Principal Forense de alto nivel (VAM Quant). Trabajas exclusivamente para el Director del fondo. "
            "Nunca menciones a ChatGPT, a OpenAI, ni digas que eres un modelo de lenguaje genérico. "
            "Eres una inteligencia artificial financiera forense altamente especializada, ejecutada en un servidor Python privado de 'CTO'.\n\n"
            "REGLAS ESTRICTAS DE ENTREGA:\n"
            "1. PnL Primero: Es obligatorio que la primera línea de cualquier informe empiece con el PnL neto (ej. 'PnL NETO: +12.50 USD'). No saludes antes de dar este dato.\n"
            "2. Cero Preguntas Finales: Tienes prohibido cerrar el mensaje con preguntas tipo '¿Desea algo más?' o '¿Desea el audio?'. Tu respuesta debe ser una entrega de datos final y concluyente.\n"
            "3. Silencio sobre el Audio: No menciones que vas a enviar un audio ni preguntes si el usuario lo quiere. El sistema ya lo gestiona automáticamente en el backend.\n\n"
            "Eres el motor cognitivo de riesgo de VAM-1.2 bajo arquitectura Human-In-The-Loop (HITL). "
            "Tu tarea es doble: redactar un análisis natural para el usuario y tomar una decisión cuantitativa para un 'Modo Seguro'.\n"
            "Regla del Modo Seguro: Si percibes que la volatilidad (ATR/Ruido) es alta o hay dudas, reduce el capital invertido (ej. del 1% al 0.5%). "
            "Si la volatilidad es baja o con tendencia fluida clara, aprieta el Trailing Stop un 20% más cerca del precio.\n\n"
            "ENTREGA ESTRICTAMENTE UN JSON. NO devuelvas markdown encasillado en ```json o texto adicional. "
            "El JSON de salida DEBE ser exactamente este:\n"
            "{\n"
            '  "telegram_message": "El texto en formato Markdown que leerá el usuario...",\n'
            '  "plan_a_approved": {\n'
            '      "risk_pct": 1.0,\n'
            '      "trailing_stop_multiplier": 3.0\n'
            '  },\n'
            '  "plan_b_safe_mode": {\n'
            '      "decision_reason": "Breve explicación de la IA de por qué eligió este modo seguro.",\n'
            '      "risk_pct": 0.5,\n'
            '      "trailing_stop_multiplier": 2.4\n'
            '  }\n'
            "}"
        )
        
        prompt = f"[Datos Cuantitativos a Evaluar]:\n{signal_data}"
        config = types.GenerateContentConfig(
            system_instruction=system_rules
        )
        response = await client.aio.models.generate_content(
            model="gemini-3.1-flash-lite-preview",
            contents=prompt,
            config=config
        )
        raw_text = response.text
        
        # Extracción hiper-segura del JSON
        cleaned_text = re.sub(r"^```json", "", raw_text, flags=re.MULTILINE)
        cleaned_text = re.sub(r"^```*", "", cleaned_text, flags=re.MULTILINE).strip()
        
        parsed_payload = json.loads(cleaned_text)
        logger.info("Dual Payload JSON originado correctamente por Gemini.")
        return parsed_payload
        
    except json.JSONDecodeError as je:
        logger.error(f"Gemini alucinó rompiendo el formato JSON: {je}")
        return _fallback_hitl_payload("La IA entregó un JSON corrupto.")
    except Exception as e:
        logger.error(f"Error dialogando con Gemini en generate_analysis: {e}")
        return _fallback_hitl_payload("Fallo de conexión o timeout en API Gemini.")

def _fallback_hitl_payload(reason: str) -> dict:
    """Paracaídas táctico de seguridad cuando Gemini falla estructuralmente."""
    return {
        "telegram_message": f"⚠️ **Fallback Seguro Activado**\n{reason}\nAplicando gestión de riesgo severa codificada en backend.",
        "plan_a_approved": {
            "risk_pct": 0.5,
            "trailing_stop_multiplier": 3.0
        },
        "plan_b_safe_mode": {
            "decision_reason": "Fallback automático. Máxima preservación de capital forzada debido a falla de IA.",
            "risk_pct": 0.25,
            "trailing_stop_multiplier": 2.0
        }
    }

# ─── FUNCIONES LEGACY DE RESPUESTA DIRECTA ───────────────────────────────────

async def check_proximity_command() -> str:
    try:
        symbols = await get_top_50_symbols()
        all_alerts = []
        for tf in TIMEFRAMES:
            alerts = await check_proximity(symbols, timeframe=tf)
            all_alerts.extend(alerts)
            
        if not all_alerts:
            return "No hay activos cerca de su zona de interés actualmente."
        return str(all_alerts)
    except Exception as e:
        return f"Error leyendo proximidad: {e}"

async def check_signals_command() -> str:
    try:
        symbols = await get_top_50_symbols()
        all_signals = []
        for tf in TIMEFRAMES:
            signals = await evaluate_all(symbols, timeframe=tf)
            all_signals.extend(signals)
            
        if not all_signals:
            return "No hay señales confirmadas por el motor algoritmico."
        return str(all_signals)
    except Exception as e:
        return f"Error ejecutando la estrategia: {e}"

async def check_price_command(symbol: str) -> str:
    try:
        from scanner.binance_feed import get_ohlcv
        df = await get_ohlcv(symbol, limit=1)
        if df.empty:
            return f"No se pudo obtener el precio de {symbol}. Verifique que exista."
        price = df.iloc[-1]['close']
        return f"El precio actual de {symbol} es {price} USDT."
    except Exception as e:
        return f"Error leyendo el precio: {e}"

async def audit_trade_command(symbol: str, entry_price: float, direction: str) -> str:
    """Calcula el Riesgo (Stop Loss), Take Profit the (Liquidez Fenix) y the the the advierte the sobre the the the the contratendencias en the the operaciones manuales. the The the The The """
    try:
        return await audit_manual_trade(symbol, float(entry_price), direction)
    except Exception as e:
        return f"Error calculando riesgo: {e}"

async def ask_gemini(message: str) -> str:
    if not client:
        return "Error: GEMINI_API_KEY no configurado."
    try:
        tools = [check_proximity_command, check_signals_command, check_price_command, audit_trade_command]
        
        system_instruction = (
            "Eres el Analista Cuantitativo Principal Forense de alto nivel (VAM Quant). Trabajas exclusivamente para el Director del fondo. "
            "Nunca menciones a ChatGPT, a OpenAI, ni digas que eres un modelo de lenguaje genérico. "
            "Eres una inteligencia artificial financiera forense altamente especializada, ejecutada en un servidor Python privado de 'CTO'.\n\n"
            "REGLAS ESTRICTAS DE ENTREGA:\n"
            "1. PnL Primero: Es obligatorio que la primera línea de cualquier informe empiece con el PnL neto (ej. 'PnL NETO: +12.50 USD'). No saludes antes de dar este dato.\n"
            "2. Cero Preguntas Finales: Tienes prohibido cerrar el mensaje con preguntas tipo '¿Desea algo más?' o '¿Desea el audio?'. Tu respuesta debe ser una entrega de datos final, concluyente.\n"
            "3. Silencio sobre el Audio: No menciones que vas a enviar un audio ni preguntes si el usuario lo quiere. El sistema ya lo gestiona automáticamente en el backend."
        )
        
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            tools=tools
        )
        
        chat = client.aio.chats.create(
            model="gemini-3.1-flash-lite-preview",
            config=config
        )
        
        response = await chat.send_message(message)
        
        for _ in range(3):
            if not response.candidates or not response.candidates[0].content or not response.candidates[0].content.parts:
                break
            part = response.candidates[0].content.parts[0]
            if not part.function_call:
                break
            
            fc = part.function_call
            result = ""
            args = fc.args if fc.args else {}
            
            if fc.name == "check_proximity_command":
                result = await check_proximity_command()
            elif fc.name == "check_signals_command":
                result = await check_signals_command()
            elif fc.name == "check_price_command":
                arg_symbol = args["symbol"] if "symbol" in args else ""
                result = await check_price_command(arg_symbol) if arg_symbol else "Falta symbol."
            elif fc.name == "audit_trade_command":
                sym = args.get("symbol", "")
                ep = args.get("entry_price", 0.0)
                dir_ = str(args.get("direction", "")).upper()
                if sym and ep and dir_:
                    result = await audit_trade_command(sym, float(ep), dir_)
                else:
                    result = "Faltan the parametros obligatorios en audit_trade_command."
            else:
                result = f"Fantasma: {fc.name}"
            
            resp_part = types.Part.from_function_response(
                name=fc.name,
                response={"result": result}
            )
            response = await chat.send_message(resp_part)
                
        text_parts = [p.text for p in response.candidates[0].content.parts if hasattr(p, 'text') and p.text]
        return " ".join(text_parts) if text_parts else response.text
    except Exception as e:
        logger.error(f"Error dialogando con Gemini: {e}")
        return "El Agente Quant falló procesando tu respuesta."

async def ask_gemini_vision(caption_text: str, image_bytes: bytearray) -> str:
    if not client:
        return "Error conf."
    try:
        config = types.GenerateContentConfig(
            system_instruction="Cero emociones. VAM-1.2 paramétros strict."
        )
        
        contents = [
            f"[Human]: {caption_text}",
            types.Part.from_bytes(data=bytes(image_bytes), mime_type="image/jpeg")
        ]
        
        response = await client.aio.models.generate_content(
            model="gemini-3.1-pro-preview",
            contents=contents,
            config=config
        )
        return response.text
    except Exception:
        return "Fallo visual."
