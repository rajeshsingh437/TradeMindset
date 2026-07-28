def calculate_position_risk(account_capital: float, base_risk_pct: float, win_probability: float, payoff_ratio: float, mental_state_modifier: float = 1.0) -> dict:
    """
    Calculates fractional Kelly position sizing and enforces risk limits.
    """
    # Fractional Kelly Formula: f* = (p * b - q) / b
    q = 1.0 - win_probability
    kelly_fraction = (win_probability * payoff_ratio - q) / payoff_ratio
    
    # Use a conservative half-Kelly or base risk cap
    adjusted_kelly = max(0.0, kelly_fraction * 0.5)
    final_risk_pct = min(base_risk_pct, adjusted_kelly * 100.0) * mental_state_modifier
    
    risk_amount = account_capital * (final_risk_pct / 100.0)
    
    result = {
        "status": "APPROVED",
        "final_risk_percentage": round(final_risk_pct, 2),
        "risk_amount_currency": round(risk_amount, 2),
        "warnings": [],
        "action": "PROCEED WITH CALCULATED RISK"
    }
    
    if final_risk_pct <= 0:
        result["status"] = "BLOCKED"
        result["warnings"].append("Kelly criteria indicates negative expectancy or poor setup quality.")
        result["action"] = "SOH / NO TRADE"
        
    return result

if __name__ == "__main__":
    assessment = calculate_position_risk(
        account_capital=100000.0,
        base_risk_pct=1.0,
        win_probability=0.55,
        payoff_ratio=1.5,
        mental_state_modifier=0.8
    )
    print(assessment)