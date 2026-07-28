
import streamlit as st
import sqlite3
import pandas as pd
import re
import pdfplumber
from datetime import datetime

# --- DATABASE SETUP & INITIALIZATION ---
DB_NAME = "trade_journal.db"

def get_connection():
    return sqlite3.connect(DB_NAME)

def ensure_db_schema():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trades (
            trade_id TEXT PRIMARY KEY,
            trader_name TEXT DEFAULT 'Trader',
            instrument_type TEXT,
            symbol TEXT,
            lot_size INTEGER DEFAULT 65,
            status TEXT,
            gross_pnl REAL DEFAULT 0.0,
            total_charges REAL DEFAULT 0.0,
            net_pnl REAL DEFAULT 0.0,
            review_notes TEXT DEFAULT '',
            trade_date TEXT DEFAULT '',
            trade_time TEXT DEFAULT '',
            day_of_week TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

# Initialize DB on load
ensure_db_schema()

# --- CONTRACT NOTE PARSER ENGINE ---
def parse_flattrade_cn(pdf_file, password=None):
    raw_lines = []
    full_text = ""
    try:
        with pdfplumber.open(pdf_file, password=password) as pdf:
            for page in pdf.pages:
                # Extract text line by line
                text = page.extract_text(layout=False) or ""
                full_text += text + "\n"
                for line in text.split("\n"):
                    if line.strip():
                        raw_lines.append(line.strip())
                        
                # Also extract tables directly if text extraction is fragmented
                tables = page.extract_tables() or []
                for table in tables:
                    for row in table:
                        if row:
                            clean_row = [str(cell).strip() for cell in row if cell]
                            if clean_row:
                                raw_lines.append(" ".join(clean_row))
    except Exception as e:
        return None, f"PDF Reading Error (Check Password): {e}"

    if not raw_lines:
        return None, "Unable to extract text. Please check if PDF password is required."

    # Line scanner that finds keywords and extracts the last numeric value on that line
    def extract_from_lines(keywords):
        for line in raw_lines:
            line_lower = line.lower()
            if any(kw.lower() in line_lower for kw in keywords):
                # Search for decimal numbers (e.g., 12.50 or -450.00)
                matches = re.findall(r"[-+]?\d[\d,]*\.\d{2}", line)
                if matches:
                    try:
                        clean_val = matches[-1].replace(",", "")
                        return float(clean_val)
                    except ValueError:
                        continue
        return 0.0

    # Line-based detection for Flattrade PDF layout
    gross_pnl = extract_from_lines(["Net Amount", "Payable/Receivable", "Net Realised", "Obligation", "Total Amount"])
    stt = extract_from_lines(["Securities Transaction Tax", "STT"])
    exchange_charges = extract_from_lines(["Exchange Transaction", "Txn Charges", "Exchange Charges"])
    sebi_charges = extract_from_lines(["SEBI Turnover", "SEBI Fee", "SEBI Charges"])
    gst = extract_from_lines(["IGST", "CGST", "SGST", "GST"])

    total_charges = stt + exchange_charges + sebi_charges + gst
    net_pnl = gross_pnl - total_charges

    return {
        "gross_pnl": gross_pnl,
        "stt": stt,
        "exchange_charges": exchange_charges,
        "sebi_charges": sebi_charges,
        "gst": gst,
        "total_charges": total_charges,
        "net_pnl": net_pnl
    }, full_text

# --- STREAMLIT UI SETUP ---
st.set_page_config(page_title="TradeMindset TLE v1.1", layout="wide")
st.title("TradeMindset TLE v1.1")

INDEX_LOT_SIZES = {"NIFTY": 65, "BANKNIFTY": 15, "FINNIFTY": 25, "MIDCPNIFTY": 50}

# Navigation Sidebar
st.sidebar.title("Navigation")
if st.sidebar.button("Lock Application"):
    st.sidebar.info("Application Locked")

page = st.sidebar.radio("Select Module", [
    "1. Draft & Readiness", 
    "2. Lifecycle Management", 
    "3. Broker Execution Ingest", 
    "4. Trade Review", 
    "5. Trade Log View"
])

# ==================== MODULE 1 ====================
if page == "1. Draft & Readiness":
    st.header("1. Draft Trade & Pre-Trade Readiness Check")
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("New Trade Identity")
        trade_id = st.text_input("Trade ID", value="TOS-20260727-124718")
        trader_name = st.text_input("Trader Name", value="Trader")
        
        # Date & Time Fields
        col_date, col_time = st.columns(2)
        with col_date:
            selected_date = st.date_input("Trade Date", value=datetime(2026, 7, 27))
            formatted_date = selected_date.strftime("%d-%m-%Y")
            day_name = selected_date.strftime("%A")
            st.caption(f"Day: **{day_name}** | Format: `{formatted_date}`")
        with col_time:
            selected_time = st.time_input("Trade Time", value=datetime.strptime("09:15", "%H:%M").time())
            formatted_time = selected_time.strftime("%H:%M:%S")

        instrument_type = st.selectbox("Instrument Type", ["INDEX", "STOCK", "COMMODITY"])
        
        if instrument_type == "INDEX":
            symbol = st.selectbox("Symbol / Ticker", list(INDEX_LOT_SIZES.keys()))
            default_lot = INDEX_LOT_SIZES.get(symbol, 65)
            lot_size = st.number_input("Lot Size / Unit Multiplier", value=default_lot, step=1)
        else:
            symbol = st.text_input("Symbol / Ticker", value="RELIANCE")
            lot_size = st.number_input("Lot Size / Unit Multiplier", value=250, step=1)
            
        if st.button("Create Draft Trade"):
            ensure_db_schema()
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO trades (trade_id, trader_name, instrument_type, symbol, lot_size, status, trade_date, trade_time, day_of_week)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(trade_id) DO UPDATE SET
                    trader_name=excluded.trader_name,
                    symbol=excluded.symbol,
                    lot_size=excluded.lot_size,
                    trade_date=excluded.trade_date,
                    trade_time=excluded.trade_time,
                    day_of_week=excluded.day_of_week
            """, (trade_id, trader_name, instrument_type, symbol, lot_size, "DRAFT", formatted_date, formatted_time, day_name))
            conn.commit()
            conn.close()
            st.success(f"Draft trade {trade_id} created for {symbol} on {formatted_date} ({day_name}) at {formatted_time}!")

# ==================== MODULE 2 ====================
elif page == "2. Lifecycle Management":
    st.header("2. Trade Lifecycle & Risk Execution Management")
    
    conn = get_connection()
    df_trades = pd.read_sql_query("SELECT trade_id FROM trades", conn)
    conn.close()
    
    if not df_trades.empty:
        trade_id = st.selectbox("Select Active Trade ID", df_trades["trade_id"].tolist())
    else:
        trade_id = st.text_input("Trade ID", value="TOS-20260727-124718")

    col_sl, col_cap = st.columns(2)
    with col_sl:
        stop_loss = st.number_input("Stop Loss Level", value=85.0, step=0.5)
    with col_cap:
        total_account_capital = st.number_input("Total Trading Capital", value=200000.0, step=10000.0)

    # Scale-in and Scale-out leg calculation inputs
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Scale-In (Entries)")
        entry_price = st.number_input("Entry Price Leg 1", value=100.0, step=0.5)
        entry_lots = st.number_input("Entry Lots Leg 1", value=1, min_value=1, step=1)
        
    with col2:
        st.subheader("Scale-Out (Exits)")
        exit_price = st.number_input("Exit Price Leg 1", value=110.0, step=0.5)
        exit_lots = st.number_input("Exit Lots Leg 1", value=1, min_value=1, step=1)

    realized_pnl_rupees = (exit_price - entry_price) * exit_lots * 65

    st.markdown(f"**Calculated Realized P&L:** RS {realized_pnl_rupees:,.2f}")

    if st.button("Save Lifecycle Updates"):
        ensure_db_schema()
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE trades 
            SET status = ?, net_pnl = ? 
            WHERE trade_id = ?
        """, ("LIFECYCLE_ACTIVE", realized_pnl_rupees, trade_id))
        conn.commit()
        conn.close()
        st.success(f"Lifecycle metrics and P&L saved to database for {trade_id}!")

# ==================== MODULE 3 ====================
elif page == "3. Broker Execution Ingest":
    st.header("3. Flattrade Contract Note Auto-Ingest Engine")
    
    conn = get_connection()
    df_trades = pd.read_sql_query("SELECT trade_id FROM trades", conn)
    conn.close()
    
    target_trade_id = st.selectbox("Target Trade ID to Sync", df_trades["trade_id"].tolist() if not df_trades.empty else ["TOS-20260727-124718"])
    
    pdf_password = st.text_input("PDF Password (PAN in UPPERCASE / Client ID)", type="password")
    uploaded_file = st.file_uploader("Upload Flattrade Contract Note (PDF)", type=["pdf"])

    # Initialize Session State values if they don't exist
    for key in ["gross_pnl", "stt", "exchange_charges", "sebi_charges", "gst", "raw_pdf_text"]:
        if key not in st.session_state:
            st.session_state[key] = 0.0 if key != "raw_pdf_text" else ""

    if uploaded_file and st.button("Parse Contract Note PDF"):
        parsed_data, raw_text = parse_flattrade_cn(uploaded_file, password=pdf_password if pdf_password else None)
        if parsed_data:
            st.session_state["gross_pnl"] = float(parsed_data["gross_pnl"])
            st.session_state["stt"] = float(parsed_data["stt"])
            st.session_state["exchange_charges"] = float(parsed_data["exchange_charges"])
            st.session_state["sebi_charges"] = float(parsed_data["sebi_charges"])
            st.session_state["gst"] = float(parsed_data["gst"])
            st.session_state["raw_pdf_text"] = raw_text
            st.success("PDF Parsed Successfully! Values loaded below.")
        else:
            st.error(f"Failed to parse PDF: {raw_text}")

    st.markdown("---")
    st.subheader("Confirm or Override Financial Breakdown")
    
    # Input boxes bound to session state
    col_g, col_c, col_n = st.columns(3)
    with col_g:
        gross_pnl_val = st.number_input("Gross P&L (Obligation)", value=st.session_state["gross_pnl"], step=100.0)
    with col_c:
        stt_val = st.number_input("STT", value=st.session_state["stt"], step=10.0)
        exch_val = st.number_input("Exchange Charges", value=st.session_state["exchange_charges"], step=5.0)
    with col_n:
        sebi_val = st.number_input("SEBI Fee", value=st.session_state["sebi_charges"], step=1.0)
        gst_val = st.number_input("GST / IGST", value=st.session_state["gst"], step=5.0)

    # Update session state with manual overrides
    st.session_state["gross_pnl"] = gross_pnl_val
    st.session_state["stt"] = stt_val
    st.session_state["exchange_charges"] = exch_val
    st.session_state["sebi_charges"] = sebi_val
    st.session_state["gst"] = gst_val

    total_charges_calc = stt_val + exch_val + sebi_val + gst_val
    net_pnl_calc = gross_pnl_val - total_charges_calc

    st.markdown(f"### **Summary:** Total Charges: **RS {total_charges_calc:,.2f}** | Net Realized P&L: **RS {net_pnl_calc:,.2f}**")

    if st.button("Save & Sync to Database"):
            ensure_db_schema()
            conn = get_connection()
            cursor = conn.cursor()
            
            # Check if record already exists to retain existing metadata
            cursor.execute("SELECT instrument_type, symbol FROM trades WHERE trade_id = ?", (target_trade_id,))
            existing = cursor.fetchone()
            
            if existing:
                cursor.execute("""
                    UPDATE trades 
                    SET status='EXECUTED_SYNCED',
                        gross_pnl=?,
                        total_charges=?,
                        net_pnl=?
                    WHERE trade_id=?
                """, (gross_pnl_val, total_charges_calc, net_pnl_calc, target_trade_id))
            else:
                cursor.execute("""
                    INSERT INTO trades (trade_id, status, gross_pnl, total_charges, net_pnl)
                    VALUES (?, 'EXECUTED_SYNCED', ?, ?, ?)
                """, (target_trade_id, gross_pnl_val, total_charges_calc, net_pnl_calc))
                
            conn.commit()
            conn.close()
            st.success(f"Trade {target_trade_id} updated with Gross P&L: RS {gross_pnl_val:,.2f}, Total Charges: RS {total_charges_calc:,.2f}, Net Return: RS {net_pnl_calc:,.2f}!")

    if st.session_state["raw_pdf_text"]:
        with st.expander("🔍 Inspect Extracted PDF Text (Troubleshooting)"):
            st.text_area("Extracted Raw Text", value=st.session_state["raw_pdf_text"], height=300)

# ==================== MODULE 4 ====================
elif page == "4. Trade Review":
    st.header("4. Post-Trade Review & Retrospective")
    ensure_db_schema()
    
    conn = get_connection()
    df_trades = pd.read_sql_query("SELECT trade_id, symbol, status, gross_pnl, net_pnl, review_notes, trade_date, trade_time, day_of_week FROM trades", conn)
    conn.close()
    
    if not df_trades.empty:
        selected_trade = st.selectbox("Select Trade ID to Review", df_trades["trade_id"].tolist())
        row = df_trades[df_trades["trade_id"] == selected_trade].iloc[0]
        
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Trade Details & Metrics")
            st.write(f"**Symbol:** {row['symbol']}")
            st.write(f"**Trade Date:** {row['trade_date']} ({row['day_of_week']})")
            st.write(f"**Execution Time:** {row['trade_time']}")
            st.write(f"**Status:** {row['status']}")
            st.write(f"**Gross P&L:** RS {row['gross_pnl']:,.2f}")
            st.write(f"**Net P&L:** RS {row['net_pnl']:,.2f}")
            if row['review_notes']:
                st.info(f"**Saved Journal Notes:**\n\n{row['review_notes']}")
            
        with col2:
            st.subheader("Post-Trade Journal & Learnings")
            
            c_date, c_time = st.columns(2)
            with c_date:
                review_date = st.date_input("Confirm/Edit Trade Date", value=datetime.strptime(row['trade_date'], "%d-%m-%Y") if row['trade_date'] else datetime(2026, 7, 27))
                formatted_rev_date = review_date.strftime("%d-%m-%Y")
                rev_day_name = review_date.strftime("%A")
            with c_time:
                review_time = st.text_input("Confirm/Edit Trade Time", value=row['trade_time'] if row['trade_time'] else "09:15:00")
            
            execution_rating = st.select_slider("Execution Rating", options=["1 - Poor", "2 - Subpar", "3 - Average", "4 - Good", "5 - Perfect"])
            review_notes = st.text_area("What went well? What rules were followed/broken?", value=row['review_notes'] if row['review_notes'] else "Followed stop loss strictly. Good entry timing.")
            
            if st.button("Save Trade Review"):
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE trades 
                    SET status = ?, review_notes = ?, trade_date = ?, trade_time = ?, day_of_week = ? 
                    WHERE trade_id = ?
                """, (f"REVIEWED ({execution_rating})", review_notes, formatted_rev_date, review_time, rev_day_name, selected_trade))
                conn.commit()
                conn.close()
                st.success(f"Review successfully saved for {selected_trade}!")
                st.rerun()
    else:
        st.info("No trades found in database to review. Create or ingest a trade first.")

# ==================== MODULE 5 ====================
elif page == "5. Trade Log View":
    st.header("5. Trade Log Master Database View")
    try:
        ensure_db_schema()
        conn = get_connection()
        df = pd.read_sql_query("""
            SELECT trade_id, trade_date, day_of_week, trade_time, trader_name, instrument_type, symbol, lot_size, status, gross_pnl, total_charges, net_pnl, review_notes 
            FROM trades
        """, conn)
        
        # Replace empty / None strings with clean placeholders
        df = df.fillna("-")
        df.replace("", "-", inplace=True)
        
        # Format P&L columns cleanly
        for col in ["gross_pnl", "total_charges", "net_pnl"]:
            df[col] = df[col].apply(lambda x: f"RS {float(x):,.2f}" if isinstance(x, (int, float)) or (isinstance(x, str) and x.replace('.','',1).replace('-','',1).isdigit()) else x)

        # Render clean table without the narrow index column
        st.dataframe(df, hide_index=True, use_container_width=True)
        conn.close()
    except Exception as e:
        st.error(f"Database Error: {e}")

# ==================== MODULE 6 ====================
elif page == "6. Performance Analytics":
    st.header("6. Performance & Trading Analytics Dashboard")

    try:
        ensure_db_schema()
        conn = get_connection()
        df = pd.read_sql_query("SELECT * FROM trades", conn)
        conn.close()

        if df.empty or df["net_pnl"].sum() == 0:
            st.info("No completed trade data available yet to render analytics.")
        else:
            # Clean net_pnl data type
            df["net_pnl"] = pd.to_numeric(df["net_pnl"], errors="coerce").fillna(0.0)
            df["total_charges"] = pd.to_numeric(df["total_charges"], errors="coerce").fillna(0.0)

            total_trades = len(df)
            winning_trades = len(df[df["net_pnl"] > 0])
            win_rate = (winning_trades / total_trades) * 100 if total_trades > 0 else 0
            total_net_pnl = df["net_pnl"].sum()
            total_charges_paid = df["total_charges"].sum()

            # KPI Metrics Display
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Total Trades", total_trades)
            m2.metric("Win Rate", f"{win_rate:.1f}%")
            m3.metric("Total Net P&L", f"RS {total_net_pnl:,.2f}")
            m4.metric("Total Brokerage Paid", f"RS {total_charges_paid:,.2f}")

            st.markdown("---")
            st.subheader("Cumulative Net P&L Trajectory")
            
            # Cumulative P&L Chart
            df["Cumulative Net P&L"] = df["net_pnl"].cumsum()
            st.line_chart(df["Cumulative Net P&L"])

    except Exception as e:
        st.error(f"Analytics Error: {e}")

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from risk_engine import calculate_position_risk
from review import submit_session_review 
app = FastAPI(title="TradeMindset API", version="1.0.0")

class RiskRequest(BaseModel):
    account_capital: float
    base_risk_pct: float
    win_probability: float
    payoff_ratio: float
    mental_state_modifier: float = 1.0

class ReviewRequest(BaseModel):
    date: str
    execution_score: int
    mental_state: str
    rules_followed: bool

@app.get("/")
def read_root():
    return {"system": "TradeMindset API", "status": "ONLINE"}

@app.post("/api/risk/calculate")
def api_calculate_risk(data: RiskRequest):
    try:
        result = calculate_position_risk(
            account_capital=data.account_capital,
            base_risk_pct=data.base_risk_pct,
            win_probability=data.win_probability,
            payoff_ratio=data.payoff_ratio,
            mental_state_modifier=data.mental_state_modifier
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/review/submit")
def api_submit_review(data: ReviewRequest):
    try:
        result = submit_session_review(
            date=data.date,
            execution_score=data.execution_score,
            mental_state=data.mental_state,
            rules_followed=data.rules_followed
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)