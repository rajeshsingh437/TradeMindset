def evaluate_market_session(time_str: str, session_type: str, setup_grade: str, is_trading_range: bool) -> dict:
    """
    Evaluates the current trade session based on time window, 
    market state (Trend vs TR), and setup grade to enforce TOS rules.
    """
    result = {
        "status": "APPROVED",
        "warnings": [],
        "action": "PROCEED"
    }
    
    # 1. Open Window Check (9:20 - 10:20)
    if "09:20" <= time_str <= "10:20":
        if setup_grade != "A+":
            result["warnings"].append("Non-A+ setup during the Open Window defaults to LPT warning.")
            result["action"] = "SOH (Sitting on Hands)"
        return result

    # 2. Post-Open / Trading Range (TR) Enforcement
    if is_trading_range or session_type.upper() == "TR":
        result["warnings"].append("Market is in a Trading Range (TR). Overall probabilities drop significantly.")
        if setup_grade != "A+":
            result["status"] = "BLOCKED"
            result["action"] = "NTD / SOH - Only A+ setups allowed in a TR."
            
    return result

# Example test case for a post-open Trading Range session with a non-A+ setup:
if __name__ == "__main__":
    evaluation = evaluate_market_session(
        time_str="11:30", 
        session_type="TR", 
        setup_grade="B", 
        is_trading_range=True
    )
    print(evaluation)