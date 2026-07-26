import streamlit as st  # type: ignore
import json
from datetime import datetime
from database import init_db, create_draft_trade, get_connection
from readiness import update_trade_readiness
from lifecycle import transition_trade_status, VALID_STATES
from broker_ingest import ingest_execution_fills
from review import submit_trade_review

# Page Config
st.set_page_config(page_title="TradeMindset TLE v1.1", page_icon="📈", layout="wide")

# Ensure DB is initialized
init_db()

st.title("📈 TradeMindset — Execution & Discipline Engine")
st.caption("TLE v1.1 Specification Compliance Engine")

# Sidebar Navigation
st.sidebar.header("Navigation")
page = st.sidebar.radio("Select Module", [
    "1. Draft & Readiness",
    "2. Lifecycle Management",
    "3. Broker Execution Ingest",
    "4. Trade Review",
    "5. Trade Log View"
])

# -----------------------------------------------------------------------------
# PAGE 1: DRAFT & READINESS
# -----------------------------------------------------------------------------
if page == "1. Draft & Readiness":
    st.header("1. Draft Trade & Pre-Trade Readiness Check")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("New Trade Identity")
        trade_id = st.text_input("Trade ID", value=f"TOS-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
        trader_name = st.text_input("Trader Name", value="Trader")
        symbol = st.text_input("Symbol / Ticker", value="NIFTY")
        asset_class = st.selectbox("Instrument Type", ["INDEX", "EQUITY", "CRYPTO", "FOREX", "COMMODITY"])
        lot_size = st.number_input("Lot Size / Unit Size", min_value=1, value=25)

        if st.button("Create Draft Trade", type="primary"):
            try:
                create_draft_trade(trade_id, trader_name, symbol, asset_class, lot_size)
                st.success(f"Draft trade `{trade_id}` created successfully!")
            except Exception as e:
                st.error(f"Error creating draft: {e}")

    with col2:
        st.subheader("Pre-Trade Readiness Assessment")
        eval_trade_id = st.text_input("Target Trade ID for Readiness Check", value=trade_id)

        st.write("**Checklist Items**")
        c1 = st.checkbox("Market structure aligns with thesis")
        c2 = st.checkbox("Risk/Reward ratio is >= 1.5")
        c3 = st.checkbox("Position size fits risk parameters")
        c4 = st.checkbox("Stop-loss level clearly defined")

        st.write("**Psychological Guardrail**")
        revenge_flag = st.checkbox("⚠️ Are you trading to recover recent losses (Revenge Trade)?")
        mindset_note = st.text_area("Current Mindset / Notes", value="Calm and focused.")

        if st.button("Evaluate Readiness"):
            checklist = [
                {"item": "Market Structure", "passed": c1, "weight": 1.0},
                {"item": "Risk/Reward", "passed": c2, "weight": 1.0},
                {"item": "Position Sizing", "passed": c3, "weight": 1.0},
                {"item": "Defined Stop", "passed": c4, "weight": 1.0}
            ]
            try:
                score, verdict = update_trade_readiness(eval_trade_id, checklist, mindset_note, revenge_flag)

                if verdict == "GO":
                    st.success(f"Verdict: **{verdict}** | Score: {float(score):.1f}%")
                else:
                    st.error(f"Verdict: **{verdict}** | Score: {float(score):.1f}% - Trading halted by guardrails!")
            except Exception as e:
                st.error(f"Evaluation Error: {e}")
# -----------------------------------------------------------------------------
# PAGE 3: BROKER EXECUTION INGEST
# -----------------------------------------------------------------------------
elif page == "3. Broker Execution Ingest":
    st.header("3. Ingest Broker Fills")

    ingest_id = st.text_input("Trade ID for Fill Ingestion")
    broker_name = st.selectbox("Select Broker Source", ["InteractiveBrokers", "Zerodha", "GenericBroker"])

    col_a, col_b = st.columns(2)
    with col_a:
        fill_price1 = st.number_input("Fill Price", min_value=0.0, value=100.0, step=0.1)
        fill_volume1 = st.number_input("Fill Volume / Units", min_value=1, value=25)
    with col_b:
        charges = st.number_input("Brokerage Charges / Fees ($)", min_value=0.0, value=2.5)

    if st.button("Ingest Broker Fills"):
        if ingest_id:
            raw_fills = [
                {"price": fill_price1, "volume": fill_volume1}
            ]
            try:
                avg_entry = ingest_execution_fills(ingest_id, raw_fills, charges, broker_name)
                st.success(f"Ingestion successful! Calculated Weighted Avg Entry: **{avg_entry:.2f}**")
            except Exception as e:
                st.error(f"Ingestion Error: {e}")
        else:
            st.warning("Please enter a Trade ID.")

# -----------------------------------------------------------------------------
# PAGE 4: TRADE REVIEW
# -----------------------------------------------------------------------------
elif page == "4. Trade Review":
    st.header("4. Trade Review & Process Scoring")

    review_id = st.text_input("Trade ID to Review")

    st.write("**Rule Compliance Checklist**")
    r1 = st.checkbox("Followed entry rules?")
    r2 = st.checkbox("Followed exit/stop-loss rules?")
    r3 = st.checkbox("Respected original position sizing?")

    st.write("**Psychology & Reflection**")
    emotional_state = st.selectbox("Emotional State During Trade", ["Calm", "Anxious", "Greedy", "Fearful", "Revenge", "Frustrated"])
    post_notes = st.text_area("Post-Trade Reflection")

    if st.button("Submit Trade Review"):
        if review_id:
            rule_compliance = [
                {"rule": "Entry Rules", "followed": r1},
                {"rule": "Exit/Stop Rules", "followed": r2},
                {"rule": "Position Sizing", "followed": r3}
            ]
            try:
                score = submit_trade_review(review_id, rule_compliance, emotional_state, post_notes)
                st.success(f"Review submitted successfully! Process Score: **{score:.1f}%**")
            except Exception as e:
                st.error(f"Review Error: {e}")
        else:
            st.warning("Please enter a Trade ID.")

# -----------------------------------------------------------------------------
# -----------------------------------------------------------------------------
# PAGE 5: TRADE LOG VIEW
# -----------------------------------------------------------------------------
elif page == "5. Trade Log View":
    st.header("5. Trade Log Master Database View")

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM trades")
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]
    conn.close()

    if rows:
        import pandas as pd
        df = pd.DataFrame(rows, columns=columns)
        st.dataframe(df, use_container_width=True)
    else:
        st.info("No trade records found in the database. Create one in '1. Draft & Readiness'!")