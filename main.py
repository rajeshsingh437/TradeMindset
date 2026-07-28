from fastapi import FastAPI
from routers import trades

app = FastAPI(title="TradeMindset API")

app.include_router(trades.router)

@app.get("/")
def read_root():
    return {"message": "Welcome to TradeMindset API"}
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from routers import trades

app = FastAPI(title="TradeMindset API")

# Mount static folder
app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(trades.router)

@app.get("/")
def read_root():
    return {"message": "Welcome to TradeMindset API"}
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from routers import trades

app = FastAPI(title="TradeMindset API")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static folder
app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(trades.router)

@app.get("/")
def read_root():
    return {"message": "Welcome to TradeMindset API"}
