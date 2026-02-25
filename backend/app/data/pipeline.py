"""
Data pipeline: fetches data from vnstock and upserts into PostgreSQL.
Uses synchronous SQLAlchemy (from Celery tasks).
"""
# noqa: F401 – imported for side-effects in celery_worker
import pandas as pd
import pandas_ta as ta
from datetime import date, timedelta
from loguru import logger
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.data.vnstock_client import (
    get_stock_list,
    get_price_history,
    get_financial_ratios,
)

settings = get_settings()
engine_sync = create_engine(settings.database_url_sync, pool_pre_ping=True)
SessionSync = sessionmaker(bind=engine_sync)


def upsert_stock_list():
    """Fetch all listed stocks from vnstock and upsert into stocks table."""
    logger.info("Fetching stock list...")
    df = get_stock_list()
    if df.empty:
        logger.warning("Stock list is empty.")
        return

    with SessionSync() as session:
        for _, row in df.iterrows():
            session.execute(
                text("""
                    INSERT INTO stocks (ticker, company_name, exchange, industry, sector, updated_at)
                    VALUES (:ticker, :company_name, :exchange, :industry, :sector, NOW())
                    ON CONFLICT (ticker) DO UPDATE SET
                        company_name = EXCLUDED.company_name,
                        exchange = EXCLUDED.exchange,
                        industry = EXCLUDED.industry,
                        sector = EXCLUDED.sector,
                        updated_at = NOW()
                """),
                {
                    "ticker": row.get("ticker", row.get("symbol", "")),
                    "company_name": row.get("organ_name", row.get("company_name", "")),
                    "exchange": row.get("exchange", ""),
                    "industry": row.get("industry", ""),
                    "sector": row.get("sector", ""),
                },
            )
        session.commit()
    logger.info(f"Upserted {len(df)} stocks.")


_PERIOD_DAYS = {"1y": 365, "2y": 730, "3y": 1095, "5y": 1825, "max": 365 * 20}


def upsert_prices(ticker: str, days_back: int = 365, period: str | None = None):
    """Fetch and upsert price history for a single ticker.

    Args:
        ticker: Stock ticker symbol.
        days_back: Number of days of history to fetch (default 365).
        period: Alternative to days_back — "1y" | "2y" | "5y" | "max".
                If provided, overrides days_back.
    """
    if period is not None:
        days_back = _PERIOD_DAYS.get(period, 365)
    end = date.today().isoformat()
    start = (date.today() - timedelta(days=days_back)).isoformat()
    df = get_price_history(ticker, start, end)
    if df.empty:
        return

    with SessionSync() as session:
        for _, row in df.iterrows():
            session.execute(
                text("""
                    INSERT INTO prices (ticker, date, open, high, low, close, volume)
                    VALUES (:ticker, :date, :open, :high, :low, :close, :volume)
                    ON CONFLICT (ticker, date) DO UPDATE SET
                        open = EXCLUDED.open,
                        high = EXCLUDED.high,
                        low = EXCLUDED.low,
                        close = EXCLUDED.close,
                        volume = EXCLUDED.volume
                """),
                {
                    "ticker": ticker,
                    "date": str(row["date"])[:10],
                    "open": row.get("open"),
                    "high": row.get("high"),
                    "low": row.get("low"),
                    "close": row.get("close"),
                    "volume": row.get("volume"),
                },
            )
        session.commit()


def calculate_and_upsert_ta(ticker: str):
    """
    Load price history from DB, calculate TA indicators with pandas-ta,
    and upsert into ta_snapshots.
    """
    with SessionSync() as session:
        rows = session.execute(
            text("SELECT date, open, high, low, close, volume FROM prices WHERE ticker = :t ORDER BY date"),
            {"t": ticker},
        ).fetchall()

    if len(rows) < 50:
        logger.warning(f"{ticker}: not enough price data for TA ({len(rows)} rows).")
        return

    df = pd.DataFrame(rows, columns=["date", "open", "high", "low", "close", "volume"])
    df = df.astype({"open": float, "high": float, "low": float, "close": float, "volume": float})

    # Calculate indicators
    df.ta.rsi(length=14, append=True)
    df.ta.macd(append=True)
    df.ta.bbands(length=20, std=2, append=True)
    df.ta.ema(length=20, append=True)
    df.ta.ema(length=50, append=True)
    df.ta.ema(length=200, append=True)
    df.ta.atr(length=14, append=True)

    last = df.iloc[-1]
    today = str(last["date"])[:10]

    # MA cross signal
    ma50 = last.get("EMA_50")
    ma200 = last.get("EMA_200")
    prev_ma50 = df.iloc[-2].get("EMA_50") if len(df) > 1 else None
    prev_ma200 = df.iloc[-2].get("EMA_200") if len(df) > 1 else None

    ma_cross_signal = "none"
    if ma50 and ma200 and prev_ma50 and prev_ma200:
        if prev_ma50 < prev_ma200 and ma50 > ma200:
            ma_cross_signal = "golden_cross"
        elif prev_ma50 > prev_ma200 and ma50 < ma200:
            ma_cross_signal = "death_cross"
        elif ma50 > ma200:
            ma_cross_signal = "above_both"
        else:
            ma_cross_signal = "below_both"

    # MACD trend
    macd_hist = last.get("MACDh_12_26_9")
    prev_hist = df.iloc[-2].get("MACDh_12_26_9") if len(df) > 1 else 0
    if macd_hist is not None and prev_hist is not None:
        if macd_hist > 0 and macd_hist > prev_hist:
            macd_trend = "bullish"
        elif macd_hist < 0 and macd_hist < prev_hist:
            macd_trend = "bearish"
        else:
            macd_trend = "neutral"
    else:
        macd_trend = "neutral"

    # BB position
    close = last["close"]
    bb_upper = last.get("BBU_20_2.0")
    bb_lower = last.get("BBL_20_2.0")
    bb_mid = last.get("BBM_20_2.0")
    bb_bw = last.get("BBB_20_2.0", 100)

    if bb_upper and bb_lower:
        if bb_bw < 5:
            bb_position = "squeeze"
        elif close >= bb_upper:
            bb_position = "upper"
        elif close <= bb_lower:
            bb_position = "lower"
        else:
            bb_position = "middle"
    else:
        bb_position = "middle"

    # Volume ratio
    vol_ma20 = float(df["volume"].tail(20).mean())
    vol_ratio = round(float(last["volume"]) / vol_ma20, 2) if vol_ma20 > 0 else 1.0

    rsi_14 = last.get("RSI_14")

    with SessionSync() as session:
        session.execute(
            text("""
                INSERT INTO ta_snapshots (
                    ticker, date,
                    ma20, ma50, ma200, ma_cross_signal,
                    rsi_14,
                    macd, macd_signal, macd_hist, macd_trend,
                    bb_upper, bb_lower, bb_mid, bb_position, atr_14,
                    vol_ma20, vol_ratio,
                    updated_at
                ) VALUES (
                    :ticker, :date,
                    :ma20, :ma50, :ma200, :ma_cross_signal,
                    :rsi_14,
                    :macd, :macd_signal, :macd_hist, :macd_trend,
                    :bb_upper, :bb_lower, :bb_mid, :bb_position, :atr_14,
                    :vol_ma20, :vol_ratio,
                    NOW()
                )
                ON CONFLICT (ticker) DO UPDATE SET
                    date = EXCLUDED.date,
                    ma20 = EXCLUDED.ma20, ma50 = EXCLUDED.ma50, ma200 = EXCLUDED.ma200,
                    ma_cross_signal = EXCLUDED.ma_cross_signal,
                    rsi_14 = EXCLUDED.rsi_14,
                    macd = EXCLUDED.macd, macd_signal = EXCLUDED.macd_signal,
                    macd_hist = EXCLUDED.macd_hist, macd_trend = EXCLUDED.macd_trend,
                    bb_upper = EXCLUDED.bb_upper, bb_lower = EXCLUDED.bb_lower,
                    bb_mid = EXCLUDED.bb_mid, bb_position = EXCLUDED.bb_position,
                    atr_14 = EXCLUDED.atr_14,
                    vol_ma20 = EXCLUDED.vol_ma20, vol_ratio = EXCLUDED.vol_ratio,
                    updated_at = NOW()
            """),
            {
                "ticker": ticker, "date": today,
                "ma20": _safe(last.get("EMA_20")),
                "ma50": _safe(ma50), "ma200": _safe(ma200),
                "ma_cross_signal": ma_cross_signal,
                "rsi_14": _safe(rsi_14),
                "macd": _safe(last.get("MACD_12_26_9")),
                "macd_signal": _safe(last.get("MACDs_12_26_9")),
                "macd_hist": _safe(macd_hist),
                "macd_trend": macd_trend,
                "bb_upper": _safe(bb_upper), "bb_lower": _safe(bb_lower),
                "bb_mid": _safe(bb_mid), "bb_position": bb_position,
                "atr_14": _safe(last.get("ATRr_14")),
                "vol_ma20": round(vol_ma20, 2), "vol_ratio": vol_ratio,
            },
        )
        session.commit()


def _safe(val):
    """Return None if value is NaN, else round to 4dp."""
    if val is None:
        return None
    try:
        import math
        if math.isnan(float(val)):
            return None
        return round(float(val), 4)
    except (TypeError, ValueError):
        return None


def _refresh_potential_scores():
    """
    Recompute potential score for all tickers using latest fundamentals + TA
    and persist into ta_snapshots.potential_score.
    """
    from app.analysis.scorer import compute_potential_score

    with SessionSync() as session:
        rows = session.execute(
            text("""
                SELECT
                    t.ticker,
                    f.pe_ratio, f.pb_ratio, f.roe, f.roa,
                    f.revenue_growth, f.earnings_growth, f.eps_growth,
                    f.debt_equity, f.current_ratio,
                    t.rsi_14, t.ma_cross_signal, t.vol_ratio,
                    avg_pe.sector_pe
                FROM ta_snapshots t
                LEFT JOIN LATERAL (
                    SELECT * FROM fundamentals WHERE ticker = t.ticker ORDER BY period DESC LIMIT 1
                ) f ON true
                LEFT JOIN LATERAL (
                    SELECT AVG(f2.pe_ratio) AS sector_pe
                    FROM stocks s2
                    LEFT JOIN LATERAL (
                        SELECT pe_ratio FROM fundamentals WHERE ticker = s2.ticker ORDER BY period DESC LIMIT 1
                    ) f2 ON true
                    WHERE s2.sector = (SELECT sector FROM stocks WHERE ticker = t.ticker)
                      AND f2.pe_ratio > 0
                ) avg_pe ON true
            """)
        ).fetchall()

    for row in rows:
        r = dict(row._mapping)
        fund = {
            "pe_ratio": r.get("pe_ratio"), "pb_ratio": r.get("pb_ratio"),
            "roe": r.get("roe"), "roa": r.get("roa"),
            "revenue_growth": r.get("revenue_growth"),
            "earnings_growth": r.get("earnings_growth"),
            "eps_growth": r.get("eps_growth"),
            "debt_equity": r.get("debt_equity"),
            "current_ratio": r.get("current_ratio"),
        }
        ta = {
            "rsi_14": r.get("rsi_14"),
            "ma_cross_signal": r.get("ma_cross_signal"),
            "vol_ratio": r.get("vol_ratio"),
        }
        ticker = r["ticker"]
        sector_pe = float(r["sector_pe"]) if r.get("sector_pe") else None
        score = compute_potential_score(fund, ta, sector_pe)

        with SessionSync() as session:
            session.execute(
                text("UPDATE ta_snapshots SET potential_score = :score WHERE ticker = :t"),
                {"score": score, "t": ticker},
            )
            session.commit()

    logger.info(f"Refreshed potential scores for {len(rows)} tickers.")


def upsert_fundamentals(ticker: str):
    """Fetch financial ratios from vnstock and upsert into fundamentals table.

    vnstock 3.x returns columns with Vietnamese category prefixes, e.g.:
      meta_yearreport, meta_lengthreport,
      chỉ_tiêu_định_giá_p/e, chỉ_tiêu_khả_năng_sinh_lợi_roe_(%), ...
    """
    df = get_financial_ratios(ticker)
    if df is None or df.empty:
        logger.warning(f"{ticker}: no fundamental data returned.")
        return

    # Flatten MultiIndex columns if present
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = ["_".join(str(c) for c in col).strip("_") for col in df.columns]

    df.columns = [str(c).lower().replace(" ", "_") for c in df.columns]

    # Quarter end-dates map: lengthreport → (month, day)
    _Q_END = {1: ("03", "31"), 2: ("06", "30"), 3: ("09", "30"), 4: ("12", "31")}

    def quarter_to_date(row) -> str | None:
        try:
            year = int(row.get("meta_yearreport", 0))
            quarter = int(row.get("meta_lengthreport", 4))
            month, day = _Q_END.get(quarter, ("12", "31"))
            return f"{year}-{month}-{day}"
        except (TypeError, ValueError):
            return None

    def g(row, *candidates):
        """Get first existing column value from candidates, passing through _safe()."""
        for c in candidates:
            if c in df.columns:
                return _safe(row.get(c))
        return None

    with SessionSync() as session:
        inserted = 0
        for _, row in df.iterrows():
            period = quarter_to_date(row)
            if not period:
                logger.warning(f"{ticker}: skipping row — cannot determine period from {dict(row)}")
                continue

            session.execute(
                text("""
                    INSERT INTO fundamentals (
                        ticker, period,
                        pe_ratio, pb_ratio, ps_ratio,
                        roe, roa,
                        gross_margin, net_margin,
                        eps, bvps,
                        debt_equity,
                        updated_at
                    ) VALUES (
                        :ticker, :period,
                        :pe, :pb, :ps,
                        :roe, :roa,
                        :gross_margin, :net_margin,
                        :eps, :bvps,
                        :debt_eq,
                        NOW()
                    )
                    ON CONFLICT (ticker, period) DO UPDATE SET
                        pe_ratio        = EXCLUDED.pe_ratio,
                        pb_ratio        = EXCLUDED.pb_ratio,
                        ps_ratio        = EXCLUDED.ps_ratio,
                        roe             = EXCLUDED.roe,
                        roa             = EXCLUDED.roa,
                        gross_margin    = EXCLUDED.gross_margin,
                        net_margin      = EXCLUDED.net_margin,
                        eps             = EXCLUDED.eps,
                        bvps            = EXCLUDED.bvps,
                        debt_equity     = EXCLUDED.debt_equity,
                        updated_at      = NOW()
                """),
                {
                    "ticker": ticker,
                    "period": period,
                    # vnstock 3.x exact column names (after lowercasing)
                    "pe":          g(row, "chỉ_tiêu_định_giá_p/e"),
                    "pb":          g(row, "chỉ_tiêu_định_giá_p/b"),
                    "ps":          g(row, "chỉ_tiêu_định_giá_p/s"),
                    "roe":         g(row, "chỉ_tiêu_khả_năng_sinh_lợi_roe_(%)"),
                    "roa":         g(row, "chỉ_tiêu_khả_năng_sinh_lợi_roa_(%)"),
                    "gross_margin":g(row, "chỉ_tiêu_khả_năng_sinh_lợi_gross_profit_margin_(%)",
                                        "chỉ_tiêu_khả_năng_sinh_lợi_gross_margin_(%)"),
                    "net_margin":  g(row, "chỉ_tiêu_khả_năng_sinh_lợi_net_profit_margin_(%)"),
                    "eps":         g(row, "chỉ_tiêu_định_giá_eps_(vnd)"),
                    "bvps":        g(row, "chỉ_tiêu_định_giá_bvps_(vnd)"),
                    "debt_eq":     g(row, "chỉ_tiêu_cơ_cấu_nguồn_vốn_debt/equity"),
                },
            )
            inserted += 1
        session.commit()

    logger.info(f"{ticker}: upserted {inserted} fundamental periods.")


