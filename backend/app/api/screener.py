from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.screener.engine import run_screener

router = APIRouter()


class ScreenerRequest(BaseModel):
    # Universe filters
    exchange: Optional[list[str]] = None        # ["HOSE", "HNX"]
    sector: Optional[list[str]] = None
    industry: Optional[list[str]] = None
    preset: Optional[str] = None               # value|growth|momentum|turnaround|high_quality

    # Fundamental
    pe_min: Optional[float] = None
    pe_max: Optional[float] = None
    pb_min: Optional[float] = None
    pb_max: Optional[float] = None
    roe_min: Optional[float] = None
    roa_min: Optional[float] = None
    debt_equity_max: Optional[float] = None
    current_ratio_min: Optional[float] = None
    revenue_growth_min: Optional[float] = None
    earnings_growth_min: Optional[float] = None

    # Technical
    rsi_min: Optional[float] = None
    rsi_max: Optional[float] = None
    ma_cross: Optional[str] = None             # golden_cross|death_cross|above_both|below_both
    macd_trend: Optional[str] = None           # bullish|bearish|neutral
    bb_position: Optional[str] = None          # upper|lower|middle|squeeze
    vol_spike: Optional[bool] = None
    vol_ratio_min: Optional[float] = None

    # Pagination & sort
    sort_by: str = "score"                     # score|pe|roe|market_cap
    page: int = 1
    limit: int = 50


@router.post("")
async def screen_stocks(req: ScreenerRequest, db: AsyncSession = Depends(get_db)):
    filters = req.model_dump(exclude_none=True)
    results = await run_screener(filters, db)
    return {"total": len(results), "page": req.page, "results": results}


@router.get("/presets")
async def list_presets():
    from app.screener.engine import PRESET_FILTERS
    return {"presets": list(PRESET_FILTERS.keys())}
