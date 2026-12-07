import os
import json
import logging
from pywebpush import webpush, WebPushException

logger = logging.getLogger(__name__)

async def broadcast_push(title: str, body: str):
    """
    Envía una notificación Push VAPID a todas las suscripciones de PWA guardadas en la BD.
    """
    private_key = os.getenv("VAPID_PRIVATE_KEY")
    public_key = os.getenv("VAPID_PUBLIC_KEY")
    claims_email = os.getenv("VAPID_CLAIMS_EMAIL", "mailto:test@test.com")
    
    if not private_key or not public_key:
        logger.warning("[PUSH] Faltan VAPID_PRIVATE_KEY / VAPID_PUBLIC_KEY en .env. Skipping Web Push.")
        return
        
    from alerts.portfolio_manager import portfolio_manager
    subs = portfolio_manager.get_all_push_subscriptions()
    
    if not subs:
        logger.info("[PUSH] No hay suscripciones de clientes Web Push PWA registadas.")
        return
        
    payload = json.dumps({"title": title, "body": body})
    
    success_count = 0
    fail_count = 0
    
    from concurrent.futures import ThreadPoolExecutor
    import asyncio
    
    # pywebpush.webpush es sincrónico bloqueante, usar threadpool
    loop = asyncio.get_event_loop()
    
    def send_sync(sub):
        try:
            subscription_info = {
                "endpoint": sub["endpoint"],
                "keys": {
                    "p256dh": sub["p256dh"],
                    "auth": sub["auth"]
                }
            }
            webpush(
                subscription_info=subscription_info,
                data=payload,
                vapid_private_key=private_key,
                vapid_claims={"sub": claims_email}
            )
            return True
        except WebPushException as ex:
            logger.error(f"[PUSH] Error Pushed to {sub['endpoint'][:20]}...: {ex}")
            # Considerar eliminar la suscripción si ex.response.status_code == 410 (Gone)
            return False
            
    with ThreadPoolExecutor() as executor:
        futures = [loop.run_in_executor(executor, send_sync, s) for s in subs]
        results = await asyncio.gather(*futures)
        
        success_count = sum(1 for r in results if r)
        fail_count = len(results) - success_count
        
    logger.info(f"[PUSH] Notificación enviada. Éxitos: {success_count}. Fallos: {fail_count}.")
