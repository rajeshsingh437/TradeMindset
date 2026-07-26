import sqlite3
import json
from datetime import datetime, timezone
from database import get_connection

VALID_STATES = [
    "Draft", "Planned", "Ready", "Triggered", "Active", 
    "Scaling", "Completed", "Invalidated", "Skipped", 
    "AwaitingReview", "Reviewed", "Archived"
]

ALLOWED_TRANSITIONS = {
    "Draft": ["Planned"],
    "Planned": ["Ready", "Invalidated", "Skipped"],
    "Ready": ["Triggered", "Invalidated", "Skipped"],
    "Triggered": ["Active", "Invalidated", "Skipped"],
    "Active": ["Scaling", "Completed"],
    "Scaling": ["Active", "Completed"],
    "Completed": ["AwaitingReview"],
    "Invalidated": ["AwaitingReview"],
    "Skipped": ["AwaitingReview"],
    "AwaitingReview": ["Reviewed"],
    "Reviewed": ["Archived"],
    "Archived": []
}

def transition_trade_status(trade_id: str, new_status: str, validation_override: bool = False):
    """Transitions a trade to a new lifecycle state following TLE v1.1 rules."""
    if new_status not in VALID_STATES:
        raise ValueError(f"Invalid status '{new_status}'. Must be one of {VALID_STATES}")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT status, version, lifecycle_history, readiness_verdict, execution_entries, exit_legs
        FROM trades WHERE trade_id = ?
    ''', (trade_id,))
    row = cursor.fetchone()

    if not row:
        conn.close()
        raise ValueError(f"Trade ID '{trade_id}' not found.")

    current_status, current_version, history_json, readiness_verdict, exec_entries_json, exit_legs_json = row
    history = json.loads(history_json) if history_json else []

    if not validation_override and new_status not in ALLOWED_TRANSITIONS.get(current_status, []):
        conn.close()
        raise ValueError(f"🚨 INVALID TRANSITION: Cannot transition trade from '{current_status}' to '{new_status}'.")

    if new_status == "Ready" and readiness_verdict == "STOP":
        conn.close()
        raise ValueError("🚨 DISCIPLINE GATEKEEPER: Cannot set trade to 'Ready' when Readiness Verdict is 'STOP'.")

    if new_status == "Completed" and not exit_legs_json:
        conn.close()
        raise ValueError("🚨 VALIDATION ERROR: Status 'Completed' requires an Exit record.")

    timestamp = datetime.now(timezone.utc).isoformat()
    history.append({"status": new_status, "timestamp": timestamp})
    
    new_version = current_version + 1

    cursor.execute('''
        UPDATE trades
        SET status = ?,
            version = ?,
            lifecycle_history = ?
        WHERE trade_id = ?
    ''', (new_status, new_version, json.dumps(history), trade_id))

    conn.commit()
    conn.close()

    print(f"✅ [Lifecycle Updated]: Trade {trade_id} moved '{current_status}' ➔ '{new_status}' (Version {new_version})")
    return True

if __name__ == "__main__":
    from database import init_db, create_draft_trade
    
    print("--- Testing Lifecycle Transition Engine ---")
    init_db()

    # Generate a fresh unique test ID each run
    test_id = f"TOS-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    
    create_draft_trade(test_id, "Tester", "NIFTY", "INDEX", 25, 1.0)
    
    # 1. Valid Transition: Draft -> Planned
    transition_trade_status(test_id, "Planned")

    # 2. Guardrail Test: Planned -> Completed (Illegal Jump - Should Fail)
    try:
        transition_trade_status(test_id, "Completed")
    except ValueError as e:
        print(f"Expected Test Guardrail Catch: {e}")