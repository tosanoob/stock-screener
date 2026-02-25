from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import uuid

from app.core.database import get_db

router = APIRouter()


class BacktestRequest(BaseModel):
    tickers: list[str]
    strategy: str = "ma_crossover"              # ma_crossover|rsi_reversion|momentum
    params: dict = {}
    start_date: str = "2020-01-01"
    end_date: str = "2024-12-31"
    initial_capital: float = 100_000_000        # VND
    commission: float = 0.0015                  # 0.15%


@router.post("")
async def submit_backtest(req: BacktestRequest, db: AsyncSession = Depends(get_db)):
    """Submit a backtest job. Returns job_id for polling."""
    import json
    job_id = str(uuid.uuid4())

    await db.execute(
        text("""
            INSERT INTO backtest_jobs (id, strategy, params, tickers, start_date, end_date,
                initial_capital, commission, status, created_at, updated_at)
            VALUES (:id, :strategy, :params, :tickers, :start_date, :end_date,
                :initial_capital, :commission, 'pending', NOW(), NOW())
        """),
        {
            "id": job_id,
            "strategy": req.strategy,
            "params": json.dumps(req.params),
            "tickers": json.dumps(req.tickers),
            "start_date": req.start_date,
            "end_date": req.end_date,
            "initial_capital": str(req.initial_capital),
            "commission": str(req.commission),
        },
    )
    await db.commit()

    # Enqueue Celery task
    from celery_worker import task_run_backtest
    task_run_backtest.apply_async(
        kwargs={
            "job_id": job_id,
            "params": {
                "tickers": req.tickers,
                "strategy": req.strategy,
                "params": req.params,
                "start_date": req.start_date,
                "end_date": req.end_date,
                "initial_capital": req.initial_capital,
                "commission": req.commission,
            },
        },
        queue="backtest",
    )
    return {"job_id": job_id, "status": "pending"}


@router.get("/{job_id}")
async def get_backtest_result(job_id: str, db: AsyncSession = Depends(get_db)):
    """Poll backtest job status and result."""
    result = await db.execute(
        text("SELECT id, strategy, status, result, error, created_at, updated_at FROM backtest_jobs WHERE id = :id"),
        {"id": job_id},
    )
    row = result.mappings().first()
    if not row:
        raise HTTPException(404, f"Job {job_id} not found")

    data = dict(row)
    if data.get("result") and isinstance(data["result"], str):
        import json
        data["result"] = json.loads(data["result"])
    return data


@router.get("")
async def list_backtest_jobs(limit: int = 20, db: AsyncSession = Depends(get_db)):
    """List recent backtest jobs."""
    result = await db.execute(
        text("SELECT id, strategy, status, created_at FROM backtest_jobs ORDER BY created_at DESC LIMIT :lim"),
        {"lim": limit},
    )
    return [dict(r) for r in result.mappings().all()]
