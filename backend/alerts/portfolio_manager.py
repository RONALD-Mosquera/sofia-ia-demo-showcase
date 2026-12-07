import os
import logging
import json
import time
from datetime import datetime, timedelta
from contextlib import contextmanager

import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor

logger = logging.getLogger(__name__)

class PortfolioManager:
    def __init__(self):
        self.db_url = os.getenv("DATABASE_URL")
        # Retry mechanism for pool initialization if DB is starting up
        self.pool = None
        self._init_pool()
        
        self.balance = 1000.0
        self.max_heat = 0.06
        self.risk_per_trade = 0.01
        self._init_db()

    def _init_pool(self):
        if not self.db_url:
            logger.warning("DATABASE_URL no configurada, fallarán las conexiones a BD.")
            return

        retries = 5
        while retries > 0:
            try:
                self.pool = psycopg2.pool.SimpleConnectionPool(1, 10, self.db_url)
                logger.info("Conexión exitosa a PostgreSQL")
                break
            except Exception as e:
                retries -= 1
                logger.error(f"Error conectando a BD: {e}. Reintentos restantes: {retries}")
                time.sleep(2)
        if not self.pool:
            logger.error("No se pudo establecer el pool de conexiones a PostgreSQL.")
        else:
            try:
                conn = self.pool.getconn()
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                conn.commit()
                cursor.close()
                self.pool.putconn(conn)
                logger.info("Health Check DB OK: Conexión y permisos verificados con éxito.")
            except Exception as e:
                logger.critical(f"HEALTH CHECK FAIL: PostgreSQL no responde a peticiones o faltan permisos. ERROR: {e}")

    @contextmanager
    def get_connection(self):
        conn = None
        try:
            if not self.pool:
                self._init_pool()
            if not self.pool:
                raise Exception("Pool de conexiones no disponible.")
            conn = self.pool.getconn()
            yield conn
            conn.commit()
        except Exception as e:
            if conn:
                conn.rollback()
            raise e
        finally:
            if conn and self.pool:
                self.pool.putconn(conn)

    def _init_db(self):
        if not self.pool:
            return
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        CREATE TABLE IF NOT EXISTS open_positions (
                            id SERIAL PRIMARY KEY,
                            symbol TEXT,
                            direction TEXT,
                            entry_price DOUBLE PRECISION,
                            sl_price DOUBLE PRECISION,
                            atr DOUBLE PRECISION,
                            position_size DOUBLE PRECISION,
                            risk_amount DOUBLE PRECISION,
                            margin_used DOUBLE PRECISION,
                            is_breakeven INTEGER DEFAULT 0,
                            opened_at TIMESTAMP,
                            extreme_price DOUBLE PRECISION
                        )
                    ''')
                    
                    try:
                        cursor.execute("ALTER TABLE open_positions ADD COLUMN IF NOT EXISTS extreme_price DOUBLE PRECISION")
                        cursor.execute("UPDATE open_positions SET extreme_price = entry_price WHERE extreme_price IS NULL")
                    except Exception as alt_e:
                        logger.warning(f"Migración extreme_price: {alt_e}")
                    cursor.execute('''
                        CREATE TABLE IF NOT EXISTS inbox_messages (
                            id SERIAL PRIMARY KEY,
                            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            title VARCHAR(255),
                            content TEXT,
                            is_read BOOLEAN DEFAULT FALSE
                        )
                    ''')
                    try:
                        cursor.execute("ALTER TABLE inbox_messages ADD COLUMN IF NOT EXISTS audio_base64 TEXT")
                        cursor.execute("ALTER TABLE inbox_messages ADD COLUMN IF NOT EXISTS is_hidden BOOLEAN DEFAULT FALSE")
                    except Exception as alt_e:
                        logger.warning(f"Migración inbox_messages: {alt_e}")
                    cursor.execute('''
                        CREATE TABLE IF NOT EXISTS closed_positions (
                            id SERIAL PRIMARY KEY,
                            symbol TEXT,
                            direction TEXT,
                            entry_price DOUBLE PRECISION,
                            exit_price DOUBLE PRECISION,
                            pnl DOUBLE PRECISION,
                            reason TEXT,
                            opened_at TIMESTAMP,
                            closed_at TIMESTAMP
                        )
                    ''')
                    cursor.execute('''
                        CREATE TABLE IF NOT EXISTS push_subscriptions (
                            id SERIAL PRIMARY KEY,
                            endpoint TEXT UNIQUE,
                            p256dh TEXT,
                            auth TEXT
                        )
                    ''')
        except Exception as e:
            logger.error("Error inicializando DB de portfolio: %s", e)

    def get_current_heat(self) -> float:
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT COUNT(*) FROM open_positions")
                    row = cursor.fetchone()
                    count = row[0] if row and row[0] else 0
                    return float(count * self.risk_per_trade)
        except Exception as e:
            logger.error("Error calculando heat: %s", e)
            return 0.0

    def get_open_positions(self):
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("SELECT * FROM open_positions")
                    return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error("Error en get_open_positions: %s", e)
            return []

    def has_open_position(self, symbol: str) -> bool:
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT 1 FROM open_positions WHERE symbol = %s", (symbol,))
                    return cursor.fetchone() is not None
        except Exception as e:
            logger.error("Error en has_open_position: %s", e)
            return True # failsafe to block duplicates

    def can_open_position(self, signal_data: dict) -> bool:
        if self.get_current_heat() >= self.max_heat:
            logger.warning("VETO RISK DESK: Calor de cartera superado (Límite 6%). Ignorando señal.")
            return False

        current_heat = self.get_current_heat()
        if (current_heat + self.risk_per_trade) > self.max_heat:
            logger.warning(f"[HEAT MAXIMUM REACHED] Cancelando {signal_data.get('symbol')} - Heat Actual: {current_heat*100:.2f}%")
            
            # Survival of the fittest trigger:
            self.survival_of_the_fittest()
            
            # Evaluate anew
            current_heat_post = self.get_current_heat()
            if (current_heat_post + self.risk_per_trade) > self.max_heat:
                return False
            
        sym = signal_data.get('symbol')
        open_pos = self.get_open_positions()
        for p in open_pos:
            if p['symbol'] == sym:
                logger.warning(f"[CORRELATION] Se omite {sym} porque ya existe posicion del mismo symbol en cartera.")
                return False

        return True

    def open_simulated_position(self, symbol: str, entry_price: float, sl_price: float, atr: float, direction: str) -> dict | None:
        try:
            entry_price = float(entry_price)
            sl_price = float(sl_price)
            atr = float(atr)
            
            # Blindaje secundario: Garantizar un ATR > 0
            if atr <= 0:
                atr = entry_price * 0.015
                
            risk_amount_dollars = self.balance * self.risk_per_trade
            sl_distance = abs(entry_price - sl_price)
            if sl_distance == 0:
                sl_distance = atr if atr > 0 else (entry_price * 0.01) # fallback
                
            position_size = risk_amount_dollars / sl_distance
            margin_used = position_size * entry_price
            
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """INSERT INTO open_positions (symbol, direction, entry_price, sl_price, atr, position_size, risk_amount, margin_used, is_breakeven, opened_at, extreme_price)
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                        (symbol, direction, entry_price, sl_price, atr, position_size, risk_amount_dollars, margin_used, 0, datetime.now(), entry_price)
                    )
                conn.commit()
            logger.info(f"[PAPER TRADE] Opened: {symbol} en {direction} | Riesgo: ${risk_amount_dollars:.2f} | Margen: ${margin_used:.2f} | Qty: {position_size:.4f}")
            
            return {
                "risk_amount": risk_amount_dollars,
                "position_size": position_size,
                "margin_used": margin_used,
                "current_heat": self.get_current_heat()
            }
        except Exception as e:
            logger.error(f"Error DB al guardar posición: {e}")
            return None

    def update_trailing_stops(self, current_prices_dict: dict):
        try:
            open_pos = self.get_open_positions()
            for p in open_pos:
                sym = p['symbol']
                if sym in current_prices_dict:
                    current_price = current_prices_dict[sym]
                    direction = p['direction']
                    entry = p['entry_price']
                    atr = p['atr']
                    
                    # Paso 1: Actualizar Extremo
                    extreme_price = p.get('extreme_price')
                    if extreme_price is None:
                        extreme_price = entry
                        
                    moved_extreme = False
                    if direction == "LONG" and current_price > extreme_price:
                        extreme_price = current_price
                        moved_extreme = True
                    elif direction == "SHORT" and current_price < extreme_price:
                        extreme_price = current_price
                        moved_extreme = True
                        
                    # Paso 2: Calcular Chandelier Stop (3x ATR)
                    atr_distance = 3.0 * atr
                    if direction == "LONG":
                        new_sl = extreme_price - atr_distance
                    else:
                        new_sl = extreme_price + atr_distance
                        
                    current_sl = p['sl_price']
                    is_breakeven = p['is_breakeven']
                    
                    # Paso 3: Regla del Trinquete (Ratchet)
                    sl_moved = False
                    if direction == "LONG" and new_sl > current_sl:
                        current_sl = new_sl
                        sl_moved = True
                    elif direction == "SHORT" and new_sl < current_sl:
                        current_sl = new_sl
                        sl_moved = True
                        
                    # Evaluar nivel de breakeven por SL dinámico
                    if direction == "LONG" and current_sl >= entry:
                        is_breakeven = 1
                    elif direction == "SHORT" and current_sl <= entry:
                        is_breakeven = 1
                        
                    if moved_extreme or sl_moved:
                        with self.get_connection() as conn:
                            with conn.cursor() as cursor:
                                cursor.execute(
                                    "UPDATE open_positions SET extreme_price = %s, sl_price = %s, is_breakeven = %s WHERE id = %s",
                                    (float(extreme_price), float(current_sl), int(is_breakeven), p['id'])
                                )
                        if sl_moved:
                            logger.info(f"[CHANDELIER RATC] {sym} {direction} SL ajustado a {current_sl:.4f} (Extremo: {extreme_price:.4f})")
        except Exception as e:
            logger.error("Error actualizando trailing stops: %s", e)

    def check_liquidations(self, current_prices_dict: dict) -> list:
        liquidated = []
        try:
            open_pos = self.get_open_positions()
            for p in open_pos:
                sym = p['symbol']
                if sym in current_prices_dict:
                    current_price = current_prices_dict[sym]
                    direction = p['direction']
                    sl_price = p['sl_price']
                    
                    is_liquidated = False
                    if direction == "LONG" and current_price <= sl_price:
                        is_liquidated = True
                    elif direction == "SHORT" and current_price >= sl_price:
                        is_liquidated = True
                        
                    if is_liquidated:
                        entry_price = p['entry_price']
                        position_size = p['position_size']
                        if direction == "LONG":
                            pnl = (current_price - entry_price) * position_size
                        else:
                            pnl = (entry_price - current_price) * position_size
                            
                        logger.warning(f"[LIQUIDATION] {sym} cerrado por Stop Loss a {current_price:.4f}. PnL: {pnl:.2f}")
                        
                        closed_pos = self.delete_position(sym, exit_price=current_price, reason="STOP_LOSS")
                        if closed_pos:
                            liquidated.append({
                                "symbol": sym,
                                "direction": "CLOSE",
                                "entry_price": current_price,
                                "closed_pos": closed_pos
                            })
        except Exception as e:
            logger.error("Error validando liquidaciones: %s", e)
        return liquidated

    def survival_of_the_fittest(self):
        try:
            current_heat = self.get_current_heat()
            if current_heat < self.max_heat:
                return None
            
            open_pos = self.get_open_positions()
            non_be = [p for p in open_pos if p['is_breakeven'] == 0]
            if not non_be:
                return None
                
            # Cierra la operación con la mayor antiguedad
            worst = sorted(non_be, key=lambda x: x['opened_at'])[0]
            
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("DELETE FROM open_positions WHERE id = %s", (worst['id'],))
                
            logger.warning(f"[SURVIVAL OF THE FITTEST] Destruyendo pasivamente la posicion en {worst['symbol']} para reducir calor asfixiante.")
            return worst
        except Exception as e:
            logger.error("Error en survival of the fittest: %s", e)
            return None
            
    def get_daily_forensic_data(self, days: int = 1) -> dict:
        try:
            target_date = datetime.now() - timedelta(days=days)
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("SELECT * FROM closed_positions WHERE closed_at >= %s", (target_date,))
                    closed_trades = [dict(row) for row in cursor.fetchall()]
                
            if not closed_trades:
                return {"pnl_total": 0.0, "win_rate": 0.0, "trades": [], "message": "SIN OPERACIONES EN ESTE PERIODO"}
                
            pnl_total = sum(t["pnl"] for t in closed_trades)
            wins = sum(1 for t in closed_trades if t["pnl"] > 0)
            win_rate = (wins / len(closed_trades)) * 100
            
            # Formatear datetime a string ISO para el JSON si aplica
            for t in closed_trades:
                for k, v in t.items():
                    if isinstance(v, datetime):
                        t[k] = v.isoformat()

            return {
                "pnl_total": pnl_total,
                "win_rate": win_rate,
                "total_trades": len(closed_trades),
                "trades": closed_trades,
                "message": ""
            }
        except Exception as e:
            logger.error("Error the forensic data: %s", e)
            return {"pnl_total": 0.0, "win_rate": 0.0, "trades": [], "message": "SIN OPERACIONES EN ESTE PERIODO"}

    def get_symbol_forensic_data(self, symbol: str) -> dict:
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("SELECT * FROM closed_positions WHERE symbol = %s", (symbol,))
                    closed_trades = [dict(row) for row in cursor.fetchall()]

            if not closed_trades:
                return {"pnl_total": 0.0, "win_rate": 0.0, "trades": [], "message": "SIN OPERACIONES EN ESTE PERIODO"}
                
            pnl_total = sum(t["pnl"] for t in closed_trades)
            wins = sum(1 for t in closed_trades if t["pnl"] > 0)
            win_rate = (wins / len(closed_trades)) * 100
            
            for t in closed_trades:
                for k, v in t.items():
                    if isinstance(v, datetime):
                        t[k] = v.isoformat()

            return {
                "pnl_total": pnl_total,
                "win_rate": win_rate,
                "total_trades": len(closed_trades),
                "trades": closed_trades,
                "message": ""
            }
        except Exception as e:
            logger.error("Error the forensic data for symbol %s: %s", symbol, e)
            return {"pnl_total": 0.0, "win_rate": 0.0, "trades": [], "message": "SIN OPERACIONES EN ESTE PERIODO"}

    def _archive_position(self, cursor, pos, exit_price: float, reason: str):
        pnl = 0.0
        if exit_price > 0:
            if pos['direction'] == 'LONG':
                pnl = (exit_price - pos['entry_price']) * pos['position_size']
            else:
                pnl = (pos['entry_price'] - exit_price) * pos['position_size']
                
        cursor.execute(
            """INSERT INTO closed_positions (symbol, direction, entry_price, exit_price, pnl, reason, opened_at, closed_at)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
            (pos['symbol'], pos['direction'], pos['entry_price'], exit_price, pnl, reason, pos['opened_at'], datetime.now())
        )

    def delete_position(self, symbol: str, exit_price: float = 0.0, reason: str = "MANUAL_CLOSE") -> dict | None:
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("SELECT * FROM open_positions WHERE symbol = %s", (symbol,))
                    pos = cursor.fetchone()
                    if pos:
                        self._archive_position(cursor, dict(pos), exit_price, reason)
                        cursor.execute("DELETE FROM open_positions WHERE symbol = %s", (symbol,))
                        conn.commit()
                        return dict(pos)
                conn.commit()
            return None
        except Exception as e:
            logger.error(f"Error DB al guardar posición: cerrando {symbol}: {e}")
            return None

    def save_inbox_message(self, title: str, content: str, audio_base64: str | None = None):
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "INSERT INTO inbox_messages (title, content, is_read, audio_base64, is_hidden) VALUES (%s, %s, %s, %s, %s)",
                        (title, content, False, audio_base64, False)
                    )
                conn.commit()
        except Exception as e:
            logger.error(f"Error al guardar inbox message: {e}")

    def get_inbox_messages(self, limit: int = 50):
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("SELECT * FROM inbox_messages WHERE is_hidden = FALSE ORDER BY timestamp DESC LIMIT %s", (limit,))
                    messages = [dict(row) for row in cursor.fetchall()]
                    
            for m in messages:
                for k, v in m.items():
                    if isinstance(v, datetime):
                        m[k] = v.isoformat()
            return messages
        except Exception as e:
            logger.error(f"Error obtiendo inbox messages: {e}")
            return []

    def hide_inbox_message(self, message_id: int):
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("UPDATE inbox_messages SET is_hidden = TRUE WHERE id = %s", (message_id,))
                conn.commit()
        except Exception as e:
            logger.error(f"Error ocultando inbox message (soft delete): {e}")

    def save_push_subscription(self, endpoint: str, p256dh: str, auth: str):
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        INSERT INTO push_subscriptions (endpoint, p256dh, auth) 
                        VALUES (%s, %s, %s)
                        ON CONFLICT (endpoint) DO UPDATE 
                        SET p256dh = EXCLUDED.p256dh, auth = EXCLUDED.auth
                    ''', (endpoint, p256dh, auth))
                conn.commit()
        except Exception as e:
            logger.error(f"Error guardando suscripcion push: {e}")

    def get_all_push_subscriptions(self):
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("SELECT * FROM push_subscriptions")
                    return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error obteniendo suscripciones push: {e}")
            return []

portfolio_manager = PortfolioManager()

