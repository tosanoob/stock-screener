"""
Admin / Setup API — dành cho việc khởi tạo dữ liệu ban đầu và trigger crawl thủ công.
"""
from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel
from typing import Optional
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/admin", tags=["admin"])

# ─── Schemas ────────────────────────────────────────────────────────────────

class SyncPricesRequest(BaseModel):
    tickers: list[str] = []   # Rỗng = đồng bộ tất cả cổ phiếu trong DB
    period: str = "5y"        # "1y" | "2y" | "5y" | "max"


class CrawlStatusResponse(BaseModel):
    step: str
    message: str
    success: bool


# ─── Background tasks ────────────────────────────────────────────────────────

def _run_sync_stocks():
    try:
        from app.data.pipeline import upsert_stock_list
        upsert_stock_list()
        logger.info("Stock list sync completed")
    except Exception as e:
        logger.error(f"Stock list sync failed: {e}")


def _run_sync_prices(tickers: list[str], period: str):
    try:
        from app.data.pipeline import upsert_prices, calculate_and_upsert_ta, _refresh_potential_scores
        from app.core.database import SyncSession
        from app.models.stock import Stock

        # Nếu không có ticker cụ thể, lấy toàn bộ từ DB
        if not tickers:
            with SyncSession() as session:
                rows = session.query(Stock.ticker).all()
                tickers = [r[0] for r in rows]

        logger.info(f"Syncing prices for {len(tickers)} tickers (period={period})")
        for ticker in tickers:
            try:
                upsert_prices(ticker, period=period)
                calculate_and_upsert_ta(ticker)
                logger.info(f"✓ {ticker}")
            except Exception as e:
                logger.warning(f"✗ {ticker}: {e}")

        _refresh_potential_scores()
        logger.info("Price sync + TA + Scores completed")
    except Exception as e:
        logger.error(f"Price sync failed: {e}")


def _run_sync_fundamentals(tickers: list[str]):
    try:
        from app.data.pipeline import upsert_fundamentals
        from app.core.database import SyncSession
        from app.models.stock import Stock

        if not tickers:
            with SyncSession() as session:
                rows = session.query(Stock.ticker).all()
                tickers = [r[0] for r in rows]

        logger.info(f"Syncing fundamentals for {len(tickers)} tickers")
        for ticker in tickers:
            try:
                upsert_fundamentals(ticker)
                logger.info(f"✓ {ticker} fundamentals")
            except Exception as e:
                logger.warning(f"✗ {ticker}: {e}")
    except Exception as e:
        logger.error(f"Fundamentals sync failed: {e}")


# ─── Endpoints ───────────────────────────────────────────────────────────────

@router.get("/db-status")
async def get_db_status():
    """Kiểm tra trạng thái database — số lượng records trong từng bảng."""
    try:
        from app.core.database import SyncSession
        from app.models.stock import Stock
        from app.models.price import Price
        from app.models.financials import Fundamental
        from app.models.ta_snapshot import TASnapshot

        with SyncSession() as session:
            stock_count = session.query(Stock).count()
            price_count = session.query(Price).count()
            fundamental_count = session.query(Fundamental).count()
            ta_count = session.query(TASnapshot).count()

        return {
            "stocks": stock_count,
            "prices": price_count,
            "fundamentals": fundamental_count,
            "ta_snapshots": ta_count,
            "is_empty": stock_count == 0,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sync-stocks")
async def sync_stocks(background_tasks: BackgroundTasks):
    """Đồng bộ danh sách cổ phiếu từ vnstock (HOSE/HNX/UPCOM)."""
    background_tasks.add_task(_run_sync_stocks)
    return {"message": "Đang đồng bộ danh sách cổ phiếu...", "status": "started"}


@router.post("/sync-prices")
async def sync_prices(req: SyncPricesRequest, background_tasks: BackgroundTasks):
    """Fetch lịch sử giá + tính TA indicators + refresh Potential Score."""
    background_tasks.add_task(_run_sync_prices, req.tickers, req.period)
    ticker_info = f"{len(req.tickers)} tickers" if req.tickers else "tất cả cổ phiếu"
    return {
        "message": f"Đang fetch giá cho {ticker_info} (period={req.period})...",
        "status": "started",
        "tickers": req.tickers,
    }


@router.post("/sync-fundamentals")
async def sync_fundamentals(
    tickers: Optional[list[str]] = None,
    background_tasks: BackgroundTasks = None,
):
    """Fetch BCTC (fundamentals) cho ticker hoặc tất cả."""
    background_tasks.add_task(_run_sync_fundamentals, tickers or [])
    ticker_info = f"{len(tickers)} tickers" if tickers else "tất cả cổ phiếu"
    return {
        "message": f"Đang fetch fundamentals cho {ticker_info}...",
        "status": "started",
    }


@router.get("/stock-list")
async def get_stock_list():
    """Lấy danh sách cổ phiếu đã có trong DB (để chọn khi sync giá)."""
    try:
        from app.core.database import SyncSession
        from app.models.stock import Stock

        with SyncSession() as session:
            rows = session.query(
                Stock.ticker, Stock.company_name, Stock.exchange, Stock.sector
            ).order_by(Stock.ticker).all()

        return [
            {"ticker": r[0], "company_name": r[1], "exchange": r[2], "sector": r[3]}
            for r in rows
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
