from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from loguru import logger

from app.core.database import init_db
from app.api import screener, stocks, analysis, backtest, admin

from dotenv import load_dotenv

load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up – initializing database...")
    await init_db()
    yield
    logger.info("Shutting down.")


app = FastAPI(
    title="Vietnam Stock Screener API",
    description="Stock screening and potential analysis for Vietnamese market (HOSE/HNX/UPCOM)",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(screener.router, prefix="/api/screener", tags=["Screener"])
app.include_router(stocks.router,   prefix="/api/stocks",   tags=["Stocks"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["Analysis"])
app.include_router(backtest.router, prefix="/api/backtest", tags=["Backtest"])
app.include_router(admin.router,    tags=["Admin"])


@app.get("/health", tags=["System"])
async def health():
    return {"status": "ok"}
