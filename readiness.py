import sqlite3
import json
from database import get_connection

# Standard 10-Item Weighted Decision Template (Total Weight = 100)
DEFAULT_CHECKLIST = [
    {"label": "Trend Alignment (Higher Timeframe)", "weight": 15, "passed": False},
    {"label": "Key Support/Resistance Level Verified", "weight": 15, "passed": False},
    {"label": "Clear Risk-to-Reward Ratio (Min 1:2)", "weight": 10, "passed": False},
    {"label": "No Major Impending News/Events", "weight": 10, "passed": False},
    {"label": "Position Sizing Within Risk Limit", "weight": 10, "passed": False},
    {"label": "Clear Invalidation Level Identified", "weight": 10, "passed": False},
    {"label": "Volume / Momentum Confirmation", "weight": 10, "passed": False},
    {"label": "Well-Rested & Emotionally Calm", "weight": 10, "passed": False},
    {"label": "No FOMO / Chasing Extended Move", "weight": 5, "passed": False},
    {"label": "Trading Plan Written Before Entry", "weight": 5, "passed": False}
]

def calculate_readiness(checklist: list, revenge_trading_flag: bool = False):
    """
    Computes Readiness Score and Verdict per TLE v1.1 Specification.
    - GO: Score >= 80
    - CAUTION: Score 50 - 79
    - STOP: Score < 50 or Revenge Trading Flag is TRUE
    """
    # Calculate score based on passed checklist items
    score = sum(item["weight"] for item in checklist if item.get("passed", False))
    
    # Circuit Breaker: Revenge trading forces STOP unconditionally
    if revenge_trading_flag:
        verdict = "STOP"
        reason = "🚨 REVENGE TRADING CIRCUIT BREAKER ACTIVATED! TRADING HALTED."
    elif score >= 80:
        verdict = "GO"
        reason = "✅ High probability setup. Proceed with discipline."
    elif score >= 50:
        verdict = "CAUTION"
        reason = "⚠️ Moderate setup score. Reduce position size or wait for clarity."
    else:
        verdict = "STOP"
        reason = "🛑 Low setup score. Do not execute this trade."
        
    return {
        "score": score,
        "verdict": verdict,
        "reason": reason,
        "revenge_flag": revenge_trading_flag
    }

def update_trade_readiness(trade_id: str, checklist: list, mindset: str, revenge_trading_flag: bool):
    """Calculates readiness and saves results to the SQLite database."""
    result = calculate_readiness(checklist, revenge_trading_flag)
    
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE trades 
        SET readiness_checklist = ?,
            todays_mindset = ?,
            revenge_trading_flag = ?,
            readiness_score = ?,
            readiness_verdict = ?
        WHERE trade_id = ?
    ''', (
        json.dumps(checklist),
        mindset,
        1 if revenge_trading_flag else 0,
        result["score"],
        result["verdict"],
        trade_id
    ))
    
    conn.commit()
    conn.close()
    
    print(f"\n--- Readiness Assessment for {trade_id} ---")
    print(f"Score: {result['score']}/100")
    print(f"Verdict: {result['verdict']}")
    print(f"Details: {result['reason']}\n")
    return result

if __name__ == "__main__":
    # Test Demonstration
    print("--- Testing Readiness & Guardrail Engine ---")
    
    # 1. Test standard passed checklist (Score 85 -> GO)
    test_checklist_good = [dict(item) for item in DEFAULT_CHECKLIST]
    for idx in range(7):  # Pass first 7 items (Total weight = 80+)
        test_checklist_good[idx]["passed"] = True
        
    eval_good = calculate_readiness(test_checklist_good, revenge_trading_flag=False)
    print(f"Test 1 (Normal Trade): Score = {eval_good['score']} | Verdict = {eval_good['verdict']}")
    
    # 2. Test revenge trading trigger override (Score 85 -> Forced STOP)
    eval_revenge = calculate_readiness(test_checklist_good, revenge_trading_flag=True)
    print(f"Test 2 (Revenge Flag Active): Score = {eval_revenge['score']} | Verdict = {eval_revenge['verdict']} ({eval_revenge['reason']})")