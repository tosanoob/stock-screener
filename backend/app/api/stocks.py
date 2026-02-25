from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.core.database import get_db
from app.data.vnstock_client import (
    get_price_history, get_income_statement,
    get_balance_sheet, get_cash_flow, get_company_overview,
)
from datetime import date, timedelta

router = APIRouter()


@router.get("")
async def list_stocks(
    exchange: str | None = None,
    sector: str | None = None,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    """List all stocks with optional exchange/sector filter."""
    where = "1=1"
    params = {}
    if exchange:
        where += " AND exchange = :exchange"
        params["exchange"] = exchange
    if sector:
        where += " AND sector = :sector"
        params["sector"] = sector
    result = await db.execute(
        text(f"SELECT ticker, company_name, exchange, sector, industry, market_cap FROM stocks WHERE {where} ORDER BY ticker LIMIT :lim"),
        {**params, "lim": limit},
    )
    return [dict(r) for r in result.mappings().all()]


@router.get("/{ticker}/price")
async def get_price(
    ticker: str,
    period: str = Query("1y", description="1m|3m|6m|1y|3y|5y"),
    db: AsyncSession = Depends(get_db),
):
    """Return OHLCV price history from DB."""
    days = {"1m": 30, "3m": 90, "6m": 180, "1y": 365, "3y": 1095, "5y": 1825}.get(period, 365)
    start = (date.today() - timedelta(days=days)).isoformat()
    result = await db.execute(
        text("SELECT date, open, high, low, close, volume FROM prices WHERE ticker = :t AND date >= :s ORDER BY date"),
        {"t": ticker.upper(), "s": start},
    )
    rows = [dict(r) for r in result.mappings().all()]
    if not rows:
        raise HTTPException(404, f"No price data found for {ticker}")
    return {"ticker": ticker.upper(), "period": period, "data": rows}


@router.get("/{ticker}/indicators")
async def get_indicators(ticker: str, db: AsyncSession = Depends(get_db)):
    """Return latest TA snapshot."""
    result = await db.execute(
        text("SELECT * FROM ta_snapshots WHERE ticker = :t"),
        {"t": ticker.upper()},
    )
    row = result.mappings().first()
    if not row:
        raise HTTPException(404, f"No TA data found for {ticker}")
    return dict(row)


@router.get("/{ticker}/financials")
async def get_financials(
    ticker: str,
    statement: str = Query("IS", description="IS|BS|CF"),
    periods: int = 8,
):
    """Fetch financial statements directly from vnstock."""
    t = ticker.upper()
    if statement == "IS":
        df = get_income_statement(t, periods)
    elif statement == "BS":
        df = get_balance_sheet(t, periods)
    elif statement == "CF":
        df = get_cash_flow(t, periods)
    else:
        raise HTTPException(400, "statement must be IS, BS, or CF")

    if df.empty:
        raise HTTPException(404, f"No financial data for {ticker}")
    return {"ticker": t, "statement": statement, "data": df.to_dict(orient="records")}


@router.get("/{ticker}/overview")
async def get_overview(ticker: str):
    """Company overview — name, description, industry, website, founders."""
    info = get_company_overview(ticker.upper())
    if not info:
        raise HTTPException(404, f"No overview for {ticker}")
    return info
