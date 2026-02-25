from app.core.database import Base
from sqlalchemy import Column, String, Date, Numeric, BigInteger, UniqueConstraint
from sqlalchemy.sql import func
from sqlalchemy import DateTime


class Price(Base):
    __tablename__ = "prices"

    ticker = Column(String(10), primary_key=True)
    date = Column(Date, primary_key=True)
    open = Column(Numeric(12, 2), nullable=True)
    high = Column(Numeric(12, 2), nullable=True)
    low = Column(Numeric(12, 2), nullable=True)
    close = Column(Numeric(12, 2), nullable=True)
    volume = Column(BigInteger, nullable=True)
