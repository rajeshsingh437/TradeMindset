import sqlite3
import json
from datetime import datetime, timezone
from database import get_connection

def submit_trade_review(
    trade_id: str,
    plan_followed: bool,
    discipline_maintained: bool,
    sizing_correct: bool,
    did_interfere: bool,
    exit_was_emotional: bool,
    stop_respected: bool,
    would_take_again: bool,
    psychology_scores: dict,
    learning_notes: dict
):
    """
    Submits post-trade review metrics, computes the Process Score, 
    and updates Section 8, 9, and 10 in the database.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT status FROM trades WHERE trade_id = ?", (trade_id,))
    row = cursor.fetchone()

    if not row:
        conn.close()
        raise ValueError(f"Trade ID '{trade_id}' not found.")

    # Calculate Process Score (Weighted Rule Compliance)
    positive_checks = [
        plan_followed,
        discipline_maintained,
        sizing_correct,
        not did_interfere,
        not exit_was_emotional,
        stop_respected
    ]
    process_score = (sum(1 for check in positive_checks if check) / len(positive_checks)) * 100.0

    cursor.execute('''
        UPDATE trades
        SET plan_followed = ?,
            discipline_maintained = ?,
            sizing_correct = ?,
            did_interfere = ?,
            exit_was_emotional = ?,
            stop_respected = ?,
            would_take_again = ?,
            process_score = ?,
            
            emotion_before = ?,
            emotion_during = ?,
            emotion_after = ?,
            psych_confidence = ?,
            psych_stress = ?,
            
            biggest_mistake = ?,
            biggest_success = ?,
            lesson_learned = ?,
            rule_created = ?,
            rule_broken = ?
        WHERE trade_id = ?
    ''', (
        plan_followed, discipline_maintained, sizing_correct, did_interfere, 
        exit_was_emotional, stop_respected, would_take_again, process_score,
        
        psychology_scores.get("emotion_before", ""),
        psychology_scores.get("emotion_during", ""),
        psychology_scores.get("emotion_after", ""),
        psychology_scores.get("psych_confidence", 5),
        psychology_scores.get("psych_stress", 1),
        
        learning_notes.get("biggest_mistake", ""),
        learning_notes.get("biggest_success", ""),
        learning_notes.get("lesson_learned", ""),
        learning_notes.get("rule_created", ""),
        learning_notes.get("rule_broken", ""),
        
        trade_id
    ))

    conn.commit()
    conn.close()

    print(f"✅ [Trade Review Logged]: Review for {trade_id} submitted.")
    print(f"   🎯 Process Score: {process_score:.1f}%")
    return process_score

if __name__ == "__main__":
    from database import init_db, create_draft_trade
    from lifecycle import transition_trade_status
    
    print("--- Testing Review Engine ---")
    init_db()

    test_id = f"TOS-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    create_draft_trade(test_id, "Tester", "NIFTY", "INDEX", 25, 1.0)

    # Transition up to Active/Completed
    transition_trade_status(test_id, "Planned")
    transition_trade_status(test_id, "Ready")
    transition_trade_status(test_id, "Triggered")
    transition_trade_status(test_id, "Active")
    
    # Mock adding exit record manually for status change rule
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE trades SET exit_legs = ? WHERE trade_id = ?", ('[{"price": 24500}]', test_id))
    conn.commit()
    conn.close()

    transition_trade_status(test_id, "Completed")
    transition_trade_status(test_id, "AwaitingReview")

    # Submit Review
    psych = {
        "emotion_before": "Calm",
        "emotion_during": "Focused",
        "emotion_after": "Satisfied",
        "psych_confidence": 8,
        "psych_stress": 2
    }
    
    notes = {
        "biggest_mistake": "Entered 30 seconds before optimal trigger",
        "biggest_success": "Respected target without greed interference",
        "lesson_learned": "Patience on 5-min candle close pays off",
        "rule_created": "Wait for candle close before market order",
        "rule_broken": "None"
    }

    submit_trade_review(
        trade_id=test_id,
        plan_followed=True,
        discipline_maintained=True,
        sizing_correct=True,
        did_interfere=False,
        exit_was_emotional=False,
        stop_respected=True,
        would_take_again=True,
        psychology_scores=psych,
        learning_notes=notes
    )
    transition_trade_status(test_id, "Reviewed")

from datetime import datetime

def submit_session_review(date: str, execution_score: int, mental_state: str, rules_followed: bool) -> dict:    
    """
    Evaluates end-of-session discipline and performance metrics.
    execution_score should be graded from 1 to 5.
    """
    review = {
        "date": date,
        "status": "LOGGED",
        "warnings": [],
        "action": "REVIEW COMPLETE - GOOD DISCIPLINE"
    }
    
    if not rules_followed:
        review["warnings"].append("Rules were breached during the session.")
        review["action"] = "MANDATORY REST / JOURNAL REVIEW REQUIRED"
        
    if execution_score < 3:
        review["warnings"].append("Low execution quality score.")
        review["action"] = "REDUCE SIZE TOMORROW / FOCUS ON PROCESS"
        
    return review

if __name__ == "__main__":
    summary = submit_session_review(
        date=datetime.now().strftime("%Y-%m-%d"),
        execution_score=4,
        mental_state="Calm and Focused",
        rules_followed=True
    )
    print(summary)