from fastapi import FastAPI

app = FastAPI(title="TradeMindset API")

@app.get("/")
def read_root():
    return {"message": "Welcome to TradeMindset API"}
