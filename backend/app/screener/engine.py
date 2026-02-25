"""
Screener engine — builds dynamic SQL from filter criteria and returns matching stocks.
"""
from typing import Any
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


PRESET_FILTERS = {
    "value": {
        "pe_max": 12, "pb_max": 1.5, "roe_min": 12, "debt_equity_max": 1.0,
    },
    "growth": {
        "revenue_growth_min": 20, "earnings_growth_min": 15, "roe_min": 18,
    },
    "momentum": {
        "rsi_min": 50, "rsi_max": 70, "ma_cross": "golden_cross", "vol_spike": True,
    },
    "turnaround": {
        "rsi_max": 45,
    },
    "high_quality": {
        "roe_min": 20, "roa_min": 10, "debt_equity_max": 0.5,
        "current_ratio_min": 2.0, "pe_max": 20,
    },
}


async def run_screener(filters: dict[str, Any], db: AsyncSession) -> list[dict]:
    """
    Apply filters to stocks and return ranked results.
    filters keys: exchange, sector, industry, pe_min, pe_max, pb_min, pb_max,
                  roe_min, roa_min, debt_equity_max, current_ratio_min,
                  revenue_growth_min, earnings_growth_min,
                  rsi_min, rsi_max, ma_cross, vol_spike, vol_ratio_min,
                  macd_trend, bb_position, preset, sort_by, page, limit
    """
    # Expand preset
    preset = filters.pop("preset", None)
    if preset and preset in PRESET_FILTERS:
        for k, v in PRESET_FILTERS[preset].items():
            filters.setdefault(k, v)

    conditions = ["1=1"]
    params: dict[str, Any] = {}

    # Exchange / sector / industry
    if filters.get("exchange"):
        conditions.append("s.exchange = ANY(:exchange)")
        params["exchange"] = filters["exchange"]
    if filters.get("sector"):
        conditions.append("s.sector = ANY(:sector)")
        params["sector"] = filters["sector"]
    if filters.get("industry"):
        conditions.append("s.industry = ANY(:industry)")
        params["industry"] = filters["industry"]

    # Fundamental filters (from latest fundamentals)
    fund_map = {
        "pe_min": ("f.pe_ratio", ">="),
        "pe_max": ("f.pe_ratio", "<="),
        "pb_min": ("f.pb_ratio", ">="),
        "pb_max": ("f.pb_ratio", "<="),
        "roe_min": ("f.roe * 100", ">="),
        "roa_min": ("f.roa * 100", ">="),
        "debt_equity_max": ("f.debt_equity", "<="),
        "current_ratio_min": ("f.current_ratio", ">="),
        "revenue_growth_min": ("f.revenue_growth * 100", ">="),
        "earnings_growth_min": ("f.earnings_growth * 100", ">="),
    }
    for key, (col, op) in fund_map.items():
        if filters.get(key) is not None:
            conditions.append(f"{col} {op} :{key}")
            params[key] = filters[key]

    # TA filters
    ta_map = {
        "rsi_min": ("t.rsi_14", ">="),
        "rsi_max": ("t.rsi_14", "<="),
        "vol_ratio_min": ("t.vol_ratio", ">="),
    }
    for key, (col, op) in ta_map.items():
        if filters.get(key) is not None:
            conditions.append(f"{col} {op} :{key}")
            params[key] = filters[key]

    if filters.get("ma_cross"):
        conditions.append("t.ma_cross_signal = :ma_cross")
        params["ma_cross"] = filters["ma_cross"]

    if filters.get("macd_trend"):
        conditions.append("t.macd_trend = :macd_trend")
        params["macd_trend"] = filters["macd_trend"]

    if filters.get("bb_position"):
        conditions.append("t.bb_position = :bb_position")
        params["bb_position"] = filters["bb_position"]

    if filters.get("vol_spike"):
        conditions.append("t.vol_ratio >= 1.5")

    where = " AND ".join(conditions)

    sort_col = {
        "score": "t.potential_score DESC NULLS LAST",
        "pe": "f.pe_ratio ASC NULLS LAST",
        "roe": "f.roe DESC NULLS LAST",
        "market_cap": "s.market_cap DESC NULLS LAST",
    }.get(filters.get("sort_by", "score"), "t.potential_score DESC NULLS LAST")

    page = max(int(filters.get("page", 1)), 1)
    limit = min(int(filters.get("limit", 50)), 200)
    offset = (page - 1) * limit

    sql = text(f"""
        SELECT
            s.ticker, s.company_name, s.exchange, s.sector, s.industry,
            s.market_cap,
            f.pe_ratio, f.pb_ratio, f.roe, f.roa,
            f.revenue_growth, f.earnings_growth,
            f.debt_equity, f.current_ratio, f.eps,
            t.rsi_14, t.ma_cross_signal, t.macd_trend,
            t.bb_position, t.vol_ratio,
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
        WHERE {where}
        ORDER BY {sort_col}
        LIMIT :limit OFFSET :offset
    """)
    params["limit"] = limit
    params["offset"] = offset

    result = await db.execute(sql, params)
    rows = result.mappings().all()
    return [dict(r) for r in rows]
