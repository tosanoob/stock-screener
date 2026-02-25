from app.core.database import Base
from sqlalchemy import Column, String, DateTime, JSON, Text
from sqlalchemy.sql import func
import uuid


class BacktestJob(Base):
    __tablename__ = "backtest_jobs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    strategy = Column(String(50), nullable=False)
    params = Column(JSON, nullable=True)
    tickers = Column(JSON, nullable=False)       # list of tickers
    start_date = Column(String(10), nullable=False)
    end_date = Column(String(10), nullable=False)
    initial_capital = Column(String(20), nullable=True)
    commission = Column(String(10), nullable=True)

    # pending | running | done | failed
    status = Column(String(10), default="pending", nullable=False)
    result = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
