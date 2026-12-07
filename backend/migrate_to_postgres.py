import os
from dotenv import load_dotenv
import sqlite3
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime

load_dotenv()
SQLITE_DB_PATH = "portfolio_sim.db"

def migrate():
    print("--- INICIANDO MIGRACIÓN DE SQLITE A POSTGRESQL ---")
    
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        print("ERROR: La variable de entorno DATABASE_URL no está configurada.")
        print("Asegúrate de configurarla en Railway o tu entorno local antes de continuar.")
        return

    # Verificar existencia db origen
    if not os.path.exists(SQLITE_DB_PATH):
        print(f"ERROR: No se encontró la base de datos de origen: {SQLITE_DB_PATH}")
        return

    # Conectar a base de datos de origen
    sqlite_conn = sqlite3.connect(SQLITE_DB_PATH)
    sqlite_conn.row_factory = sqlite3.Row
    sqlite_cursor = sqlite_conn.cursor()

    # Conectar a PostgreSQL
    try:
        pg_conn = psycopg2.connect(db_url)
        pg_cursor = pg_conn.cursor()
    except Exception as e:
        print(f"ERROR: No se pudo conectar a PostgreSQL en la URL proporcionada. Detalles: {e}")
        return

    # Asegurarnos de que las tablas estén creadas en pg antes de insertar
    try:
        pg_cursor.execute('''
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
                opened_at TIMESTAMP
            )
        ''')
        pg_cursor.execute('''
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
        pg_conn.commit()
    except Exception as e:
        print(f"Error asegurando el schema en Postgres: {e}")
        return

    # Leer data antigua y preparar inserción
    sqlite_cursor.execute("SELECT count(*) FROM open_positions")
    sq_open_count = sqlite_cursor.fetchone()[0]

    sqlite_cursor.execute("SELECT count(*) FROM closed_positions")
    sq_closed_count = sqlite_cursor.fetchone()[0]

    print(f"Encontrados en SQLite - Posiciones abiertas: {sq_open_count}, cerradas: {sq_closed_count}")

    def safe_datetime(dt_string):
        if not dt_string:
            return None
        try:
            return datetime.fromisoformat(dt_string.replace('Z', '+00:00'))
        except Exception:
            return None

    # MIGRAR OPEN POSITIONS
    sqlite_cursor.execute("SELECT * FROM open_positions")
    open_pos = sqlite_cursor.fetchall()
    open_pos_inserted = 0
    for pos in open_pos:
        pos = dict(pos)
        dt_opened = safe_datetime(pos.get("opened_at"))
        
        try:
            pg_cursor.execute(
                """INSERT INTO open_positions 
                   (symbol, direction, entry_price, sl_price, atr, position_size, risk_amount, margin_used, is_breakeven, opened_at)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (pos.get("symbol"), pos.get("direction"), pos.get("entry_price"), pos.get("sl_price"), 
                 pos.get("atr"), pos.get("position_size"), pos.get("risk_amount"), pos.get("margin_used"), 
                 pos.get("is_breakeven", 0), dt_opened)
            )
            open_pos_inserted += 1
        except Exception as e:
            print(f"Error al insertar open position fallido, symbol {pos.get('symbol')}: {e}")

    # MIGRAR CLOSED POSITIONS
    sqlite_cursor.execute("SELECT * FROM closed_positions")
    closed_pos = sqlite_cursor.fetchall()
    closed_pos_inserted = 0
    for pos in closed_pos:
        pos = dict(pos)
        dt_opened = safe_datetime(pos.get("opened_at"))
        dt_closed = safe_datetime(pos.get("closed_at"))
        
        try:
            pg_cursor.execute(
                """INSERT INTO closed_positions 
                   (symbol, direction, entry_price, exit_price, pnl, reason, opened_at, closed_at)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                (pos.get("symbol"), pos.get("direction"), pos.get("entry_price"), pos.get("exit_price"), 
                 pos.get("pnl"), pos.get("reason"), dt_opened, dt_closed)
            )
            closed_pos_inserted += 1
        except Exception as e:
            print(f"Error al insertar closed position fallido, symbol {pos.get('symbol')}: {e}")

    pg_conn.commit()

    # Verify Counts
    pg_cursor.execute("SELECT count(*) FROM open_positions")
    pg_open_count = pg_cursor.fetchone()[0]

    pg_cursor.execute("SELECT count(*) FROM closed_positions")
    pg_closed_count = pg_cursor.fetchone()[0]

    print("\n--- RESUMEN DE MIGRACIÓN ---")
    print("OPEN POSITIONS:")
    print(f"  SQLite Origen: {sq_open_count}")
    print(f"  PostgreSQL Obtenidos Post-Inserción: {pg_open_count} (Insertados: {open_pos_inserted})")
    
    print("CLOSED POSITIONS:")
    print(f"  SQLite Origen: {sq_closed_count}")
    print(f"  PostgreSQL Obtenidos Post-Inserción: {pg_closed_count} (Insertados: {closed_pos_inserted})")

    if sq_open_count == open_pos_inserted and sq_closed_count == closed_pos_inserted:
        print("\n¡MIGRACIÓN COMPLETA Y EXITOSA! Los registros coinciden sin pérdida de datos.")
    else:
        print("\nADVERTENCIA: Alguna discrepancia entre conteos detectada. Verifica los logs.")

    # Cleanup
    pg_cursor.close()
    pg_conn.close()
    sqlite_cursor.close()
    sqlite_conn.close()

if __name__ == "__main__":
    migrate()
