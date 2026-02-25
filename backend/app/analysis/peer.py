"""
Peer comparison — fetch all stocks in the same sector and compute rankings.
"""
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def get_peer_comparison(ticker: str, db: AsyncSession) -> dict:
    """
    Find peers in same sector, return comparison table + percentile rankings.
    """
    # Get current stock's sector
    sector_row = await db.execute(
        text("SELECT sector FROM stocks WHERE ticker = :t"),
        {"t": ticker},
    )
    sector = (sector_row.scalar() or "").strip()

    sql = text("""
        SELECT
            s.ticker, s.company_name, s.market_cap,
            f.pe_ratio, f.pb_ratio, f.roe, f.roa,
            f.revenue_growth, f.debt_equity,
            t.potential_score,
            p.close AS last_price
        FROM stocks s
        LEFT JOIN LATERAL (
            SELECT * FROM fundamentals WHERE ticker = s.ticker ORDER BY period DESC LIMIT 1
        ) f ON true
        LEFT JOIN ta_snapshots t ON t.ticker = s.ticker
        LEFT JOIN LATERAL (
            SELECT close FROM prices WHERE ticker = s.ticker ORDER BY date DESC LIMIT 1
        ) p ON true
        WHERE s.sector = :sector
        ORDER BY t.potential_score DESC NULLS LAST
        LIMIT 30
    """)
    result = await db.execute(sql, {"sector": sector})
    peers = [dict(r) for r in result.mappings().all()]

    if not peers:
        return {"sector": sector, "peers": [], "target_percentiles": {}}

    # Compute sector averages
    def avg(key):
        vals = [p[key] for p in peers if p.get(key) is not None]
        return round(sum(vals) / len(vals), 2) if vals else None

    sector_avg = {
        "pe_ratio": avg("pe_ratio"),
        "pb_ratio": avg("pb_ratio"),
        "roe": avg("roe"),
        "roa": avg("roa"),
        "revenue_growth": avg("revenue_growth"),
    }

    # Compute percentile ranks for the target ticker
    target = next((p for p in peers if p["ticker"] == ticker), None)
    percentiles = {}
    if target:
        for key in ["pe_ratio", "pb_ratio", "roe", "roa", "potential_score"]:
            vals = sorted(
                [p[key] for p in peers if p.get(key) is not None],
                reverse=(key != "pe_ratio"),  # lower PE = better
            )
            target_val = target.get(key)
            if target_val is not None and vals:
                rank = next((i for i, v in enumerate(vals) if v == target_val), None)
                percentiles[key] = round((1 - rank / len(vals)) * 100, 1) if rank is not None else None

    return {
        "sector": sector,
        "peers": peers,
        "sector_averages": sector_avg,
        "target_percentiles": percentiles,
    }
