from app.core.database import Base
from sqlalchemy import Column, String, Date, Numeric, BigInteger, DateTime
from sqlalchemy.sql import func


class Fundamental(Base):
    __tablename__ = "fundamentals"

    ticker = Column(String(10), primary_key=True)
    period = Column(Date, primary_key=True)  # e.g. 2024-09-30 = Q3 2024

    # Valuation
    pe_ratio = Column(Numeric(10, 2), nullable=True)
    pb_ratio = Column(Numeric(10, 2), nullable=True)
    ps_ratio = Column(Numeric(10, 2), nullable=True)
    ev_ebitda = Column(Numeric(10, 2), nullable=True)

    # Profitability
    roe = Column(Numeric(10, 4), nullable=True)       # %
    roa = Column(Numeric(10, 4), nullable=True)       # %
    gross_margin = Column(Numeric(10, 4), nullable=True)
    net_margin = Column(Numeric(10, 4), nullable=True)

    # Growth YoY
    revenue_growth = Column(Numeric(10, 4), nullable=True)  # %
    earnings_growth = Column(Numeric(10, 4), nullable=True) # %
    eps_growth = Column(Numeric(10, 4), nullable=True)      # %

    # Financial health
    eps = Column(Numeric(12, 2), nullable=True)
    bvps = Column(Numeric(12, 2), nullable=True)       # Book value per share
    debt_equity = Column(Numeric(10, 4), nullable=True)
    current_ratio = Column(Numeric(10, 4), nullable=True)
    interest_coverage = Column(Numeric(10, 2), nullable=True)

    # Income statement (VND thousands)
    revenue = Column(BigInteger, nullable=True)
    gross_profit = Column(BigInteger, nullable=True)
    net_income = Column(BigInteger, nullable=True)
    ebitda = Column(BigInteger, nullable=True)

    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
