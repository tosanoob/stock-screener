"""
vnstock wrapper — abstracts the vnstock library for clean data retrieval.
Uses vnstock 0.3.x API.
"""
import pandas as pd
from loguru import logger
from app.core.config import get_settings

settings = get_settings()


def get_stock_list(exchanges: list[str] | None = None) -> pd.DataFrame:
    """Return all listed stocks. Columns: ticker, company_name, exchange, industry, sector."""
    from vnstock import Vnstock
    stock = Vnstock().stock(symbol="VNM", source=settings.vnstock_source)
    try:
        df = stock.listing.all_symbols()
        if exchanges:
            df = df[df["exchange"].isin(exchanges)]
        return df
    except Exception as e:
        logger.error(f"Error fetching stock list: {e}")
        return pd.DataFrame()


def get_price_history(ticker: str, start: str, end: str) -> pd.DataFrame:
    """
    Fetch OHLCV price history for a ticker.
    Returns DataFrame with columns: date, open, high, low, close, volume.
    """
    from vnstock import Vnstock
    try:
        stock = Vnstock().stock(symbol=ticker, source=settings.vnstock_source)
        df = stock.quote.history(start=start, end=end, interval="1D")
        df = df.rename(columns={"time": "date"})
        df["ticker"] = ticker
        return df[["ticker", "date", "open", "high", "low", "close", "volume"]]
    except Exception as e:
        logger.error(f"Error fetching price for {ticker}: {e}")
        return pd.DataFrame()


def get_financial_ratios(ticker: str) -> pd.DataFrame:
    """
    Fetch fundamental ratios (P/E, P/B, ROE, ROA, EPS, etc.) per quarter.
    Returns DataFrame indexed by period.
    """
    from vnstock import Vnstock
    try:
        stock = Vnstock().stock(symbol=ticker, source=settings.vnstock_source)
        df = stock.finance.ratio(period="quarter", lang="en")
        df["ticker"] = ticker
        return df
    except Exception as e:
        logger.error(f"Error fetching ratios for {ticker}: {e}")
        return pd.DataFrame()


def get_income_statement(ticker: str, periods: int = 8) -> pd.DataFrame:
    from vnstock import Vnstock
    try:
        stock = Vnstock().stock(symbol=ticker, source=settings.vnstock_source)
        return stock.finance.income_statement(period="quarter", lang="en").head(periods)
    except Exception as e:
        logger.error(f"Error fetching IS for {ticker}: {e}")
        return pd.DataFrame()


def get_balance_sheet(ticker: str, periods: int = 8) -> pd.DataFrame:
    from vnstock import Vnstock
    try:
        stock = Vnstock().stock(symbol=ticker, source=settings.vnstock_source)
        return stock.finance.balance_sheet(period="quarter", lang="en").head(periods)
    except Exception as e:
        logger.error(f"Error fetching BS for {ticker}: {e}")
        return pd.DataFrame()


def get_cash_flow(ticker: str, periods: int = 8) -> pd.DataFrame:
    from vnstock import Vnstock
    try:
        stock = Vnstock().stock(symbol=ticker, source=settings.vnstock_source)
        return stock.finance.cash_flow(period="quarter", lang="en").head(periods)
    except Exception as e:
        logger.error(f"Error fetching CF for {ticker}: {e}")
        return pd.DataFrame()


def get_company_overview(ticker: str) -> dict:
    from vnstock import Vnstock
    try:
        stock = Vnstock().stock(symbol=ticker, source=settings.vnstock_source)
        return stock.company.overview().to_dict(orient="records")[0]
    except Exception as e:
        logger.error(f"Error fetching overview for {ticker}: {e}")
        return {}
