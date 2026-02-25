from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.core.database import get_db
from app.analysis.scorer import compute_potential_score
from app.analysis.dcf import dcf_valuation, compute_upside
from app.analysis.peer import get_peer_comparison

router = APIRouter()


@router.get("/{ticker}")
async def get_analysis(ticker: str, db: AsyncSession = Depends(get_db)):
    """
    Full potential analysis for a ticker:
      - Latest fundamentals snapshot
      - TA snapshot
      - Potential score (breakdown by group)
      - DCF valuation
      - Peer comparison
    """
    t = ticker.upper()

    # Fetch latest fundamentals
    fund_row = await db.execute(
        text("SELECT * FROM fundamentals WHERE ticker = :t ORDER BY period DESC LIMIT 1"),
        {"t": t},
    )
    fund = dict(fund_row.mappings().first() or {})

    # Fetch TA snapshot
    ta_row = await db.execute(
        text("SELECT * FROM ta_snapshots WHERE ticker = :t"),
        {"t": t},
    )
    ta = dict(ta_row.mappings().first() or {})

    # Latest price
    price_row = await db.execute(
        text("SELECT close FROM prices WHERE ticker = :t ORDER BY date DESC LIMIT 1"),
        {"t": t},
    )
    last_price = price_row.scalar()

    # Sector avg PE
    sector_row = await db.execute(
        text("""
            SELECT AVG(f.pe_ratio) FROM stocks s
            LEFT JOIN LATERAL (
                SELECT pe_ratio FROM fundamentals WHERE ticker = s.ticker ORDER BY period DESC LIMIT 1
            ) f ON true
            WHERE s.sector = (SELECT sector FROM stocks WHERE ticker = :t)
              AND f.pe_ratio IS NOT NULL AND f.pe_ratio > 0
        """),
        {"t": t},
    )
    sector_pe_avg = sector_row.scalar()

    if not fund and not ta:
        raise HTTPException(404, f"No data found for {ticker}")

    # Compute score
    score = compute_potential_score(fund, ta, float(sector_pe_avg) if sector_pe_avg else None)

    # DCF valuation
    dcf = None
    shares_row = await db.execute(
        text("SELECT market_cap FROM stocks WHERE ticker = :t"),
        {"t": t},
    )
    market_cap = shares_row.scalar()
    net_income = fund.get("net_income")

    if net_income and last_price and market_cap and market_cap > 0:
        # Approximate shares from market_cap / last_price
        approx_shares = int(market_cap / float(last_price)) if last_price else 1
        growth = float(fund.get("revenue_growth") or 0.10)
        dcf = dcf_valuation(
            last_fcf=float(net_income),
            growth_rate=growth,
            shares_outstanding=approx_shares,
        )
        dcf["market_price"] = float(last_price)
        dcf["upside_pct"] = compute_upside(dcf["intrinsic_value_per_share"], float(last_price))

    # Peer comparison
    peers = await get_peer_comparison(t, db)

    return {
        "ticker": t,
        "potential_score": score,
        "fundamentals": fund,
        "technical": ta,
        "last_price": float(last_price) if last_price else None,
        "dcf": dcf,
        "peers": peers,
    }
