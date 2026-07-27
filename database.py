import sqlite3

def get_connection():
    conn = sqlite3.connect("trademindset.db")
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trades (
            trade_id TEXT PRIMARY KEY,
            trader_name TEXT DEFAULT 'Trader',
            instrument_type TEXT,
            symbol TEXT,
            lot_size INTEGER,
            status TEXT,
            gross_pnl REAL DEFAULT 0.0,
            total_charges REAL DEFAULT 0.0,
            net_pnl REAL DEFAULT 0.0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
