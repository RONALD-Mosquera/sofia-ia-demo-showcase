import logging
import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor
import json
import time
import os
from datetime import date
from pathlib import Path

logger = logging.getLogger(__name__)

class DedupManager:
    def __init__(self):
        self.sent_alerts: dict[str, bool] = {}
        self.db_url = os.getenv("DATABASE_URL")
        self.pg_pool = None
        
        if self.db_url:
            try:
                self.pg_pool = psycopg2.pool.SimpleConnectionPool(1, 10, self.db_url)
            except Exception as e:
                logger.error("Error inicializando pool de PostgreSQL para DedupManager: %s", e)
        else:
            logger.error("DATABASE_URL no está configurada. La persistencia de señales fallará.")
            
        self._init_db()

    def _init_db(self):
        if not self.pg_pool:
            return
            
        try:
            conn = self.pg_pool.getconn()
            with conn.cursor() as cursor:
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS pending_signals (
                        signal_id VARCHAR PRIMARY KEY,
                        symbol VARCHAR,
                        payload_json TEXT,
                        timestamp DOUBLE PRECISION
                    )
                ''')
            conn.commit()
            self.pg_pool.putconn(conn)
        except Exception as e:
            logger.error("Error inicializando tabla en Postgres (pending_signals): %s", e)

    # ─────── Anti-spam Original ─────── 
    def is_duplicate(self, symbol: str, signal_type: str) -> bool:
        try:
            key = f"{symbol}_{signal_type}_{date.today()}"
            return self.sent_alerts.get(key, False)
        except Exception as e:
            logger.error("Error validando duplicate: %s", e)
            return False

    def mark_sent(self, symbol: str, signal_type: str) -> None:
        try:
            key = f"{symbol}_{signal_type}_{date.today()}"
            self.sent_alerts[key] = True
        except Exception as e:
            logger.error("Error marcando sent_alert: %s", e)

    def cleanup_old(self) -> None:
        try:
            today_str = str(date.today())
            to_delete = [k for k in list(self.sent_alerts.keys()) if not k.endswith(today_str)]
            for k in to_delete:
                self.sent_alerts.pop(k, None)
        except Exception as e:
            logger.error("Error purgando logs antispam: %s", e)

    # ─────── HITL Persistence: pending_signals ───────
    async def save_pending_signal(self, signal_id: str, symbol: str, payload_dict: dict) -> None:
        if not self.pg_pool:
            logger.error("No hay conexión a Postgres para save_pending_signal")
            return
            
        try:
            conn = self.pg_pool.getconn()
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO pending_signals (signal_id, symbol, payload_json, timestamp) 
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (signal_id) DO UPDATE 
                    SET symbol = EXCLUDED.symbol, 
                        payload_json = EXCLUDED.payload_json, 
                        timestamp = EXCLUDED.timestamp
                    """,
                    (signal_id, symbol, json.dumps(payload_dict), time.time())
                )
            conn.commit()
            self.pg_pool.putconn(conn)
            logger.info("Señal HITL [%s] guardada en pending_signals.", signal_id)
        except Exception as e:
            logger.error("Error guardando pending_signal en Postgres: %s", e)

    async def get_pending_signal(self, signal_id: str) -> dict | None:
        if not self.pg_pool:
            return None
            
        try:
            payload = None
            conn = self.pg_pool.getconn()
            with conn.cursor() as cursor:
                cursor.execute("SELECT payload_json FROM pending_signals WHERE signal_id = %s", (signal_id,))
                row = cursor.fetchone()
                if row:
                    payload = json.loads(row[0])
                    cursor.execute("DELETE FROM pending_signals WHERE signal_id = %s", (signal_id,))
            conn.commit()
            self.pg_pool.putconn(conn)
            return payload
        except Exception as e:
            logger.error("Error extrayendo pending_signal de Postgres: %s", e)
            return None

    async def clean_expired_signals(self, ttl_minutes=60) -> list[dict]:
        expired_safe_plans = []
        if not self.pg_pool:
            return expired_safe_plans
            
        try:
            exp_time = time.time() - (ttl_minutes * 60)
            conn = self.pg_pool.getconn()
            with conn.cursor() as cursor:
                cursor.execute("SELECT signal_id, payload_json FROM pending_signals WHERE timestamp < %s", (exp_time,))
                rows = cursor.fetchall()
                for row in rows:
                    sig_id, p_json = row
                    p_dict = json.loads(p_json)
                    if "plan_b_safe_mode" in p_dict:
                        safe_plan = p_dict["plan_b_safe_mode"]
                        safe_plan["signal_id"] = sig_id 
                        expired_safe_plans.append(safe_plan)

                if rows:
                    cursor.execute("DELETE FROM pending_signals WHERE timestamp < %s", (exp_time,))
                    logger.info("Purgadas %d señales caducadas. Aplicando sus Plan B safe_mode.", len(rows))
            conn.commit()
            self.pg_pool.putconn(conn)
                    
            return expired_safe_plans
        except Exception as e:
            logger.error("Error eliminando señales caducadas en Postgres: %s", e)
            return []

# Instancia global para el motor
dedup_manager = DedupManager()
