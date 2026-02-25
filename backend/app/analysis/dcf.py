"""
Basic DCF valuation using historical Free Cash Flow.
  FCF = Net Income (proxy, from vnstock data)
  Growth rate = average revenue_growth (capped at 30%)
  Discount rate = 12% (VN risk premium)
  Terminal growth = 3%
  Projection: 5 years
"""
from typing import Optional


def dcf_valuation(
    last_fcf: float,          # most recent annual FCF / net income (VND)
    growth_rate: float,       # expected growth rate (decimal, e.g. 0.15 for 15%)
    shares_outstanding: int,  # number of shares
    discount_rate: float = 0.12,
    terminal_growth: float = 0.03,
    years: int = 5,
) -> dict:
    """
    Returns: intrinsic_value_per_share, upside_pct (if market_price provided)
    """
    g = min(growth_rate, 0.30)   # cap growth at 30%
    fcf = last_fcf

    # Project FCF for each year
    pv_fcfs = []
    for yr in range(1, years + 1):
        fcf_year = fcf * ((1 + g) ** yr)
        pv = fcf_year / ((1 + discount_rate) ** yr)
        pv_fcfs.append(pv)

    # Terminal value
    terminal_fcf = fcf * ((1 + g) ** years) * (1 + terminal_growth)
    terminal_value = terminal_fcf / (discount_rate - terminal_growth)
    pv_terminal = terminal_value / ((1 + discount_rate) ** years)

    total_value = sum(pv_fcfs) + pv_terminal
    intrinsic_per_share = total_value / shares_outstanding if shares_outstanding > 0 else 0

    return {
        "intrinsic_value_per_share": round(intrinsic_per_share, 2),
        "total_equity_value": round(total_value, 0),
        "pv_fcfs": [round(x, 0) for x in pv_fcfs],
        "pv_terminal": round(pv_terminal, 0),
        "growth_rate_used": round(g * 100, 1),
        "discount_rate": round(discount_rate * 100, 1),
    }


def compute_upside(intrinsic: float, market_price: float) -> Optional[float]:
    if market_price and market_price > 0:
        return round((intrinsic - market_price) / market_price * 100, 1)
    return None
