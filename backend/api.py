import os
import time
import requests
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from alerts.portfolio_manager import portfolio_manager

app = FastAPI(
    title="VAM Quant API",
    description="Read-only API bridge connecting VAM Quant PostgreSQL database with Next.js Frontend."
)

@app.on_event("startup")
async def start_background_tasks():
    import asyncio
    from main import startup
    asyncio.create_task(startup())


# Configuración dinámica de CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_price_cache = {}
_price_cache_time = 0

def get_live_prices():
    global _price_cache, _price_cache_time
    now = time.time()
    # Cache de 10 segundos para no saturar Binance
    if now - _price_cache_time < 10:
        return _price_cache
        
    try:
        resp = requests.get("https://api.binance.com/api/v3/ticker/price", timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            _price_cache = {item["symbol"]: float(item["price"]) for item in data}
            _price_cache_time = now
    except Exception as e:
        print(f"Error fetching Binance prices: {e}")
        
    return _price_cache

@app.get("/api/stats")
def get_global_stats():
    """
    Devuelve las estadísticas globales del portfolio.
    Al dejar la función como 'def' (no 'async def'), FastAPI la ejecuta 
    en un threadpool separado, evitando bloquear el bucle de eventos principal 
    cuando Psycopg2 hace consultas asíncronas bloqueantes a Postgres.
    """
    total_stats = portfolio_manager.get_daily_forensic_data(days=30) # Usamos 30 días como histórico general
    
    # Extraemos posiciones abiertas
    open_positions = portfolio_manager.get_open_positions()
    total_open_positions = len(open_positions)
    
    # Riesgo = 1% fijo por operación
    calor_cartera = total_open_positions * 1.0
    
    live_prices = get_live_prices()
    total_unrealized_pnl = 0.0
    total_exposure = 0.0
    
    for pos in open_positions:
        total_exposure += pos.get("margin_used", 0.0)
        
        sym = pos.get("symbol")
        entry = pos.get("entry_price", 0.0)
        qty = pos.get("position_size", 0.0)
        direction = pos.get("direction", "LONG")
        
        if sym in live_prices and entry > 0 and qty > 0:
            current_price = live_prices[sym]
            if direction == "LONG":
                total_unrealized_pnl += (current_price - entry) * qty
            else:
                total_unrealized_pnl += (entry - current_price) * qty
    
    return {
        "pnl_total": total_stats.get("pnl_total", 0.0),
        "win_rate": total_stats.get("win_rate", 0.0),
        "total_trades": total_stats.get("total_trades", 0),
        "current_heat": calor_cartera,
        "total_unrealized_pnl": total_unrealized_pnl,
        "total_exposure": total_exposure,
        "max_heat": portfolio_manager.max_heat,
        "balance": portfolio_manager.balance
    }

@app.post("/api/trades/close/{symbol}")
def close_trade_manual(symbol: str):
    """
    Cierra de forma manual un asset recuperando su último precio desde el caché en vivo.
    """
    try:
        live_prices = get_live_prices()
        current_price = live_prices.get(symbol, 0.0)
        
        portfolio_manager.delete_position(symbol, exit_price=current_price, reason="MANUAL_CLOSE")
        return {
            "ok": True,
            "message": f"Posición {symbol} cerrada exitosamente a precio {current_price}",
            "symbol": symbol,
            "exit_price": current_price
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"detail": str(e)})

@app.get("/api/forensic/closed")
def get_closed_positions(days: int = 7):
    """
    Devuelve el historial forense de operaciones cerradas en los últimos 'days' días.
    """
    stats = portfolio_manager.get_daily_forensic_data(days=days)
    return {
        "days_queried": days,
        "trades": stats.get("trades", []),
        "message": stats.get("message", "")
    }

@app.get("/api/forensic/open")
def get_open_positions():
    try:
        positions = portfolio_manager.get_open_positions()
        live_prices = get_live_prices()
        
        # format dt objects and calculate live PNL
        from datetime import datetime
        for p in positions:
            for k, v in p.items():
                if isinstance(v, datetime):
                    p[k] = v.isoformat()
            
            sym = p.get("symbol")
            entry = p.get("entry_price", 0.0)
            qty = p.get("position_size", 0.0)
            direction = p.get("direction", "LONG")
            
            current_pnl = 0.0
            if sym in live_prices and entry > 0 and qty > 0:
                current_price = live_prices[sym]
                if direction == "LONG":
                    current_pnl = (current_price - entry) * qty
                else:
                    current_pnl = (entry - current_price) * qty
            
            p["current_pnl"] = current_pnl

            # Asegurar explícitamente la inyección de los parámetros de riesgo
            p["sl_price"] = p.get("sl_price", 0.0)
            p["is_breakeven"] = p.get("is_breakeven", 0)
            p["atr"] = p.get("atr", 0.0)

        return {"total_open": len(positions), "positions": positions}
    except Exception as e:
        return {"total_open": 0, "positions": [], "error": str(e)}

@app.post("/api/chat")
async def chat_streaming(data: dict):
    from google import genai
    import os
    from fastapi.responses import StreamingResponse
    
    prompt = data.get("prompt", "")
    
    # Snapshot BDD para proveer contexto pasivo/oculto
    stats_data = portfolio_manager.get_daily_forensic_data(days=2)
    closed_trades_data = stats_data.get('trades', [])
    
    context = (
        f"Eres SOFIA IA, el analista cuantitativo principal del fondo VAM. "
        f"Tu tarea es analizar las siguientes operaciones cerradas: {closed_trades_data}. "
        f"Ignora definiciones teóricas. Explica las ganancias, pérdidas, MFE/MAE y da lecciones algorítmicas de estos datos reales.\n\n"
        f"Consulta del usuario: {prompt}"
    )
    
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    
    def event_stream():
        # Generar contenido en modo stream invocando google-genai Gemini 2.5
        response = client.models.generate_content_stream(
            model='gemini-2.5-flash',
            contents=context,
        )
        for chunk in response:
            if chunk.text:
                yield chunk.text

    return StreamingResponse(event_stream(), media_type="text/event-stream")

@app.get("/api/inbox")
def get_inbox():
    """
    Lista de mensajes del inbox (reportes forenses matutinos, resúmenes, etc).
    """
    return portfolio_manager.get_inbox_messages(limit=20)

@app.patch("/api/inbox/{message_id}/hide")
def hide_inbox_message(message_id: int):
    try:
        portfolio_manager.hide_inbox_message(message_id)
        return {"ok": True, "message": f"Message {message_id} hidden successfully."}
    except Exception as e:
        return JSONResponse(status_code=500, content={"detail": str(e)})

class PushSubscription(BaseModel):
    endpoint: str
    keys: dict

@app.post("/api/notifications/subscribe")
def subscribe_to_push(sub: PushSubscription):
    """
    Registra/Actualiza una suscripción Push VAPID PWA
    """
    try:
        p256dh = sub.keys.get("p256dh", "")
        auth = sub.keys.get("auth", "")
        portfolio_manager.save_push_subscription(sub.endpoint, p256dh, auth)
        return {"ok": True, "message": "Subscription stored."}
    except Exception as e:
        return JSONResponse(status_code=500, content={"detail": str(e)})

@app.get("/api/notifications/public-key")
def get_vapid_public_key():
    public_key = os.getenv("VAPID_PUBLIC_KEY", "")
    return {"publicKey": public_key}

@app.post("/api/inbox/generate-extraordinary")
async def generate_extraordinary_report():
    from alerts.daily_reporter import generate_daily_text_report
    from alerts.notifier import broadcast_push
    from fastapi.responses import JSONResponse
    
    try:
        report = await generate_daily_text_report()
        
        if report and "text" in report:
            portfolio_manager.save_inbox_message(
                "⚡ Reporte Extraordinario (Solicitado)", 
                report["text"]
            )
            
            try:
                await broadcast_push("SOFIA IA - Reporte Extraordinario", "Tu reporte bajo demanda está listo.")
            except Exception as push_err:
                print(f"Error sending push: {push_err}")
            
            return {"status": "success", "message": "Reporte generado"}
        else:
            return JSONResponse(status_code=500, content={"detail": "Error generando contenido en Gemini"})
    except Exception as e:
        return JSONResponse(status_code=500, content={"detail": str(e)})
