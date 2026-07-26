import sqlite3
import json
from datetime import datetime, timezone
from database import get_connection

def ingest_execution_fills(trade_id: str, fill_records: list[dict], broker_name: str = "GenericBroker"):
    """
    Ingests execution fills for a trade, computes weighted average entry, 
    total slippage/fees, and updates execution entries in the database.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT status, execution_entries, lot_size, contract_multiplier 
        FROM trades WHERE trade_id = ?
    ''', (trade_id,))
    row = cursor.fetchone()

    if not row:
        conn.close()
        raise ValueError(f"Trade ID '{trade_id}' not found.")

    status, existing_entries_json, lot_size, contract_multiplier = row
    existing_entries = json.loads(existing_entries_json) if existing_entries_json else []

    # Calculate weighted metrics across fills
    total_qty = 0
    total_cost = 0.0
    total_charges = 0.0

    processed_fills = []
    for fill in fill_records:
        qty = fill.get("quantity", 0)
        price = fill.get("price", 0.0)
        charges = fill.get("charges", 0.0)
        timestamp = fill.get("timestamp", datetime.now(timezone.utc).isoformat())

        total_qty += qty
        total_cost += (qty * price)
        total_charges += charges

        processed_fills.append({
            "fill_id": fill.get("fill_id", f"FILL-{len(processed_fills)+1}"),
            "timestamp": timestamp,
            "side": fill.get("side", "BUY"),
            "quantity": qty,
            "price": price,
            "charges": charges
        })

    avg_entry = (total_cost / total_qty) if total_qty > 0 else 0.0
    all_entries = existing_entries + processed_fills

    cursor.execute('''
        UPDATE trades
        SET execution_entries = ?,
            average_entry = ?,
            broker = ?
        WHERE trade_id = ?
    ''', (json.dumps(all_entries), avg_entry, broker_name, trade_id))

    conn.commit()
    conn.close()

    print(f"✅ [Broker Fills Ingested]: {len(fill_records)} fills processed for {trade_id}.")
    print(f"   📊 Total Quantity: {total_qty} | Avg Entry Price: {avg_entry:.2f} | Total Brokerage Charges: {total_charges:.2f}")
    return avg_entry

if __name__ == "__main__":
    from database import init_db, create_draft_trade
    from lifecycle import transition_trade_status
    
    print("--- Testing Broker Ingestion Engine ---")
    init_db()

    test_id = f"TOS-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    create_draft_trade(test_id, "Tester", "BANKNIFTY", "INDEX", 15, 1.0)
    
    # Move to Planned
    transition_trade_status(test_id, "Planned")

    # Mock fills from broker
    mock_fills = [
        {"fill_id": "F-001", "side": "BUY", "quantity": 15, "price": 48250.50, "charges": 45.0},
        {"fill_id": "F-002", "side": "BUY", "quantity": 15, "price": 48260.00, "charges": 45.0}
    ]

    ingest_execution_fills(test_id, mock_fills, broker_name="Zerodha")