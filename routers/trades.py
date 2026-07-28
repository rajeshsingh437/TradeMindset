from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/trades", tags=["Trades"])

class Trade(BaseModel):
    symbol: str
    entry_price: float
    exit_price: float
    quantity: int
    strategy: str

@router.post("/")
def log_trade(trade: Trade):
    # Here you would typically save the trade to a database
    return {
        "status": "success",
        "message": f"Trade logged for {trade.symbol}",
        "data": trade
    }
