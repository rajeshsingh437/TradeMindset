from fastapi import FastAPI
from routers import trades

app = FastAPI(title="TradeMindset API")

app.include_router(trades.router)

@app.get("/")
def read_root():
    return {"message": "Welcome to TradeMindset API"}
