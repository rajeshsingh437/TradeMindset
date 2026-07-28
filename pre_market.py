from datetime import datetime

def evaluate_pre_market_plan(bias: str, key_levels_identified: bool, narrative_clarity: int) -> dict:
    """
    Evaluates pre-market preparation quality. 
    narrative_clarity should be scored from 1 to 5.
    """
    result = {
        "status": "APPROVED",
        "warnings": [],
        "action": "PROCEED TO EXECUTION PREP"
    }
    
    if not key_levels_identified:
        result["status"] = "BLOCKED"
        result["warnings"].append("Key support/resistance levels not identified.")
        result["action"] = "SOH - Complete pre-market prep before trading."
        return result
        
    if narrative_clarity < 3:
        result["warnings"].append("Low narrative clarity. Risk of chopping in a confusing market.")
        result["action"] = "REDUCE SIZE / SOH"
        
    return result

if __name__ == "__main__":
    plan = evaluate_pre_market_plan(
        bias="Bullish Trend", 
        key_levels_identified=True, 
        narrative_clarity=4
    )
    print(plan)