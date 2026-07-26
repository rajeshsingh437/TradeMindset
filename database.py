import sqlite3
import json
from datetime import datetime, timezone

DB_NAME = "trading_brain.db"

def get_connection():
    """Connect to SQLite database with JSON foreign keys enabled."""
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    """Initializes the master database schema compliant with TLE v1.1 Specification."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS trades (
            -- 1. IDENTITY
            trade_id TEXT PRIMARY KEY,
            created_date TEXT NOT NULL,
            created_by TEXT NOT NULL,
            status TEXT NOT NULL,
            version INTEGER NOT NULL DEFAULT 1,
            tags TEXT,
            lifecycle_history TEXT NOT NULL,

            -- 2. INSTRUMENT
            symbol TEXT NOT NULL,
            instrument_type TEXT NOT NULL,
            option_type TEXT,
            strike_price REAL,
            expiry_date TEXT,
            lot_size INTEGER NOT NULL,
            contract_multiplier REAL NOT NULL,

            -- 3. PLANNING
            why_this_trade TEXT,
            what_is_the_edge TEXT,
            strategy TEXT,
            timeframe TEXT,
            expected_risk_reward REAL,
            maximum_risk REAL,
            maximum_loss REAL,
            position_size INTEGER,
            capital_allocation REAL,
            market_context TEXT,
            supporting_thesis TEXT,
            invalidation TEXT,
            entry_trigger TEXT,

            -- 4. READINESS
            readiness_checklist TEXT,
            todays_mindset TEXT,
            revenge_trading_flag BOOLEAN DEFAULT 0,
            readiness_score REAL,
            readiness_verdict TEXT,

            -- 5. EXECUTION
            execution_entries TEXT,
            average_entry REAL,
            slippage REAL,
            broker TEXT,
            execution_notes TEXT,

            -- 6. TRADE MANAGEMENT
            management_events TEXT,

            -- 7. EXIT
            exit_legs TEXT,
            average_exit REAL,
            realised_pnl REAL,
            r_multiple REAL,
            exit_reason_category TEXT,
            exit_reason_note TEXT,

            -- 8. REVIEW
            plan_followed BOOLEAN,
            discipline_maintained BOOLEAN,
            sizing_correct BOOLEAN,
            did_interfere BOOLEAN,
            exit_was_emotional BOOLEAN,
            stop_respected BOOLEAN,
            would_take_again BOOLEAN,
            process_score REAL,

            -- 9. PSYCHOLOGY
            emotion_before TEXT,
            emotion_during TEXT,
            emotion_after TEXT,
            psych_confidence INTEGER,
            psych_stress INTEGER,
            psych_fear INTEGER,
            psych_greed INTEGER,
            psych_patience INTEGER,
            psych_distraction INTEGER,

            -- 10. LEARNING
            biggest_mistake TEXT,
            biggest_success TEXT,
            lesson_learned TEXT,
            rule_created TEXT,
            rule_broken TEXT,

            -- 11. ATTACHMENTS
            attachments TEXT
        )
    ''')

    conn.commit()
    conn.close()
    print("✅ [Fresh Database Initialized]: trading_brain.db is ready for TLE v1.1.")

def create_draft_trade(trade_id: str, created_by: str, symbol: str, instrument_type: str, lot_size: int, contract_multiplier: float = 1.0):
    """Creates a fresh Draft trade following Section 1 & 2 rules."""
    conn = get_connection()
    cursor = conn.cursor()
    
    timestamp = datetime.now(timezone.utc).isoformat()
    initial_history = json.dumps([{"status": "Draft", "timestamp": timestamp}])
    
    cursor.execute('''
        INSERT OR IGNORE INTO trades (
            trade_id, created_date, created_by, status, version, lifecycle_history,
            symbol, instrument_type, lot_size, contract_multiplier
        ) VALUES (?, ?, ?, 'Draft', 1, ?, ?, ?, ?, ?)
    ''', (trade_id, timestamp, created_by, initial_history, symbol.upper(), instrument_type, lot_size, contract_multiplier))
    
    conn.commit()
    conn.close()
    print(f"✅ [Draft Created]: Trade {trade_id} created successfully.")

if __name__ == "__main__":
    init_db()