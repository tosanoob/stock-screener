"""
Celery app + tasks for:
  1. Daily EOD data update (price + TA)
  2. Weekly stock list sync
  3. Quarterly fundamentals update
  4. Async backtest jobs
"""
from celery import Celery
from celery.schedules import crontab
from loguru import logger

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "stock_screener",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["celery_worker"],
)

celery_app.conf.update(
    timezone="Asia/Ho_Chi_Minh",
    enable_utc=True,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    beat_schedule={
        # Update prices + TA every weekday at 16:30 ICT
        "daily-eod-update": {
            "task": "celery_worker.task_daily_eod",
            "schedule": crontab(hour=9, minute=30, day_of_week="1-5"),  # 16:30 ICT = 9:30 UTC
        },
        # Sync stock list every Monday
        "weekly-stock-list": {
            "task": "celery_worker.task_sync_stock_list",
            "schedule": crontab(hour=2, minute=0, day_of_week="1"),
        },
    },
)


# ─── Data pipeline tasks ───────────────────────────────────────────────────

@celery_app.task(name="celery_worker.task_sync_stock_list", queue="default")
def task_sync_stock_list():
    from app.data.pipeline import upsert_stock_list
    logger.info("Running: sync stock list")
    upsert_stock_list()


@celery_app.task(name="celery_worker.task_daily_eod", queue="default")
def task_daily_eod():
    """Fetch EOD prices and recalculate TA for all stocks."""
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker
    from app.data.pipeline import upsert_prices, calculate_and_upsert_ta, _refresh_potential_scores

    engine = create_engine(settings.database_url_sync)
    Session = sessionmaker(bind=engine)
    with Session() as session:
        tickers = [row[0] for row in session.execute(text("SELECT ticker FROM stocks")).fetchall()]

    logger.info(f"Daily EOD update for {len(tickers)} tickers...")
    for ticker in tickers:
        try:
            upsert_prices(ticker, days_back=5)        # only last 5 days
            calculate_and_upsert_ta(ticker)
        except Exception as e:
            logger.error(f"Error updating {ticker}: {e}")

    _refresh_potential_scores()
    logger.info("Daily EOD update complete.")


@celery_app.task(name="celery_worker.task_full_history", queue="default")
def task_full_history(ticker: str, days_back: int = 1825):
    """Initial full history load for a ticker (5 years)."""
    from app.data.pipeline import upsert_prices, calculate_and_upsert_ta
    upsert_prices(ticker, days_back=days_back)
    calculate_and_upsert_ta(ticker)


# ─── Backtest task ─────────────────────────────────────────────────────────

@celery_app.task(name="celery_worker.task_run_backtest", queue="backtest", bind=True)
def task_run_backtest(self, job_id: str, params: dict):
    """Run a backtest job and store results in DB."""
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker
    from app.backtest.engine import run_backtest

    engine = create_engine(settings.database_url_sync)
    Session = sessionmaker(bind=engine)

    def update_status(status: str, result=None, error=None):
        import json
        with Session() as session:
            session.execute(
                text("""
                    UPDATE backtest_jobs
                    SET status=:s, result=:r, error=:e, updated_at=NOW()
                    WHERE id=:id
                """),
                {"s": status, "r": json.dumps(result) if result else None,
                 "e": error, "id": job_id},
            )
            session.commit()

    update_status("running")
    try:
        result = run_backtest(**params)
        update_status("done", result=result)
    except Exception as e:
        logger.error(f"Backtest {job_id} failed: {e}")
        update_status("failed", error=str(e))
