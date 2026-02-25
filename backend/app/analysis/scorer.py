"""
Potential Score calculator (0–100) using 4 weighted groups:
  - Growth (30%): revenue growth, earnings growth, EPS growth
  - Quality (30%): ROE, ROA, current ratio, debt/equity
  - Valuation (25%): P/E vs sector, P/B vs sector, DCF upside
  - Technical (15%): RSI zone, MA trend, volume strength
"""
from typing import Optional


def _score_growth(f: dict) -> float:
    """Score 0–100 based on growth metrics."""
    score = 0.0
    count = 0

    if f.get("revenue_growth") is not None:
        g = float(f["revenue_growth"]) * 100
        score += min(max((g / 30) * 100, 0), 100)
        count += 1

    if f.get("earnings_growth") is not None:
        g = float(f["earnings_growth"]) * 100
        score += min(max((g / 25) * 100, 0), 100)
        count += 1

    if f.get("eps_growth") is not None:
        g = float(f["eps_growth"]) * 100
        score += min(max((g / 20) * 100, 0), 100)
        count += 1

    return round(score / count, 2) if count else 50.0


def _score_quality(f: dict) -> float:
    """Score 0–100 based on quality/health metrics."""
    score = 0.0
    count = 0

    if f.get("roe") is not None:
        roe = float(f["roe"]) * 100
        score += min(max((roe / 25) * 100, 0), 100)
        count += 1

    if f.get("roa") is not None:
        roa = float(f["roa"]) * 100
        score += min(max((roa / 15) * 100, 0), 100)
        count += 1

    if f.get("current_ratio") is not None:
        cr = float(f["current_ratio"])
        # Optimal around 1.5–3.0
        if cr >= 1.5:
            score += min((cr / 3.0) * 100, 100)
        else:
            score += (cr / 1.5) * 60
        count += 1

    if f.get("debt_equity") is not None:
        de = float(f["debt_equity"])
        # Lower is better; 0 → 100, 2+ → 0
        score += max(100 - (de / 2.0) * 100, 0)
        count += 1

    return round(score / count, 2) if count else 50.0


def _score_valuation(f: dict, sector_pe_avg: Optional[float] = None) -> float:
    """Score 0–100 based on valuation metrics."""
    score = 0.0
    count = 0

    if f.get("pe_ratio") is not None:
        pe = float(f["pe_ratio"])
        benchmark = sector_pe_avg or 15.0
        # Cheaper than benchmark = higher score
        ratio = benchmark / pe if pe > 0 else 0
        score += min(ratio * 70, 100)
        count += 1

    if f.get("pb_ratio") is not None:
        pb = float(f["pb_ratio"])
        # PB < 1 = great; PB > 5 = expensive
        score += max(100 - (pb / 5.0) * 100, 0)
        count += 1

    return round(score / count, 2) if count else 50.0


def _score_technical(t: dict) -> float:
    """Score 0–100 based on TA snapshot."""
    score = 0.0
    count = 0

    if t.get("rsi_14") is not None:
        rsi = float(t["rsi_14"])
        # Best zone: 40–65 (healthy uptrend without being overbought)
        if 40 <= rsi <= 65:
            score += 100
        elif rsi < 30:
            score += 70  # Oversold — potential reversal
        elif rsi > 75:
            score += 20  # Overbought
        else:
            score += 55
        count += 1

    ma_cross = t.get("ma_cross_signal", "none")
    if ma_cross == "golden_cross":
        score += 100
    elif ma_cross == "above_both":
        score += 75
    elif ma_cross == "below_both":
        score += 25
    elif ma_cross == "death_cross":
        score += 0
    else:
        score += 50
    count += 1

    if t.get("vol_ratio") is not None:
        vr = float(t["vol_ratio"])
        score += min(vr * 50, 100)  # 2x volume = max
        count += 1

    return round(score / count, 2) if count else 50.0


def compute_potential_score(
    fundamentals: dict,
    ta: dict,
    sector_pe_avg: Optional[float] = None,
) -> float:
    """Compute composite potential score (0–100)."""
    growth = _score_growth(fundamentals)
    quality = _score_quality(fundamentals)
    valuation = _score_valuation(fundamentals, sector_pe_avg)
    technical = _score_technical(ta)

    score = (
        growth * 0.30
        + quality * 0.30
        + valuation * 0.25
        + technical * 0.15
    )
    return round(score, 2)
