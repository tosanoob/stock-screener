from app.core.database import Base
from sqlalchemy import Column, String, BigInteger, DateTime, Text
from sqlalchemy.sql import func


class Stock(Base):
    __tablename__ = "stocks"

    ticker = Column(String(10), primary_key=True, index=True)
    company_name = Column(String(200))
    exchange = Column(String(10), index=True)   # HOSE, HNX, UPCOM
    industry = Column(String(100), index=True)
    sector = Column(String(100), index=True)
    market_cap = Column(BigInteger, nullable=True)
    description = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
