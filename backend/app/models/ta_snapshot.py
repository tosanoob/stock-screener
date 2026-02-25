from app.core.database import Base
from sqlalchemy import Column, String, Date, Numeric, DateTime
from sqlalchemy.sql import func


class TASnapshot(Base):
    __tablename__ = "ta_snapshots"

    ticker = Column(String(10), primary_key=True)
    date = Column(Date, nullable=False)

    # Trend
    ma20 = Column(Numeric(12, 2), nullable=True)
    ma50 = Column(Numeric(12, 2), nullable=True)
    ma200 = Column(Numeric(12, 2), nullable=True)
    # golden_cross | death_cross | above_both | below_both | none
    ma_cross_signal = Column(String(20), nullable=True)

    # Momentum
    rsi_14 = Column(Numeric(6, 2), nullable=True)
    macd = Column(Numeric(10, 4), nullable=True)
    macd_signal = Column(Numeric(10, 4), nullable=True)
    macd_hist = Column(Numeric(10, 4), nullable=True)
    # bullish | bearish | neutral
    macd_trend = Column(String(10), nullable=True)

    # Volatility
    bb_upper = Column(Numeric(12, 2), nullable=True)
    bb_lower = Column(Numeric(12, 2), nullable=True)
    bb_mid = Column(Numeric(12, 2), nullable=True)
    # upper | lower | middle | squeeze
    bb_position = Column(String(10), nullable=True)
    atr_14 = Column(Numeric(10, 4), nullable=True)

    # Volume
    vol_ma20 = Column(Numeric(16, 2), nullable=True)
    vol_ratio = Column(Numeric(8, 2), nullable=True)  # current vol / MA20 vol

    # Composite potential score (0–100)
    potential_score = Column(Numeric(5, 2), nullable=True)

    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
