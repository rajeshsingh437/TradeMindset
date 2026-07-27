def evaluate_readiness(checklist_items, revenge_flag, notes=""):
    """
    Evaluates pre-trade readiness.
    Returns exactly 4 values: score (float), approved (bool), message (str), details (str)
    """
    total_items = len(checklist_items)
    checked_items = sum(1 for item in checklist_items if item)
    
    score = (checked_items / total_items * 100.0) if total_items > 0 else 0.0
    
    if revenge_flag:
        approved = False
        message = "REJECTED: Revenge trade guardrail triggered!"
    elif score >= 75.0:
        approved = True
        message = "APPROVED: Pre-trade readiness criteria met."
    else:
        approved = False
        message = "REJECTED: Readiness score below required 75% threshold."
        
    details = f"Passed {checked_items} out of {total_items} checklist items."
    
    return score, approved, message, details

