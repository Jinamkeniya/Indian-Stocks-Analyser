"""Weighted composite score and letter grades."""

from __future__ import annotations

from typing import Any, Optional

WEIGHTS = {
    "gap_size": 25,
    "pre_earnings_trend": 30,
    "volume_trend": 20,
    "ma200": 15,
    "ma50": 10,
}

GRADE_ORDER = {"A": 4, "B": 3, "C": 2, "D": 1}


def composite_score(components: dict[str, int]) -> float:
    total = 0.0
    wsum = 0.0
    for key, w in WEIGHTS.items():
        s = components.get(key)
        if s is None:
            continue
        total += float(s) * w
        wsum += w
    if wsum <= 0:
        return 0.0
    return round(total / wsum, 2)


def grade_from_composite(score: float) -> str:
    if score >= 85:
        return "A"
    if score >= 70:
        return "B"
    if score >= 55:
        return "C"
    return "D"


def grade_meets_min(grade: str, min_grade: str) -> bool:
    return GRADE_ORDER.get(grade, 0) >= GRADE_ORDER.get(min_grade.upper(), 0)


def apply_entry_filter(
    last_close_inr: Optional[float], enabled: bool
) -> tuple[bool, Optional[str]]:
    """
    If enabled, exclude when last_close_inr < 100.
    Returns (passes, reason_if_fail).
    """
    if not enabled:
        return True, None
    if last_close_inr is None:
        return False, "missing_price"
    if last_close_inr < 100:
        return False, "below_inr_100"
    return True, None


def build_result(
    symbol: str,
    earnings_date: str,
    components: dict[str, int],
    details: dict[str, Any],
    *,
    last_close_inr: Optional[float] = None,
    market_cap: Optional[float] = None,
) -> dict[str, Any]:
    comp = composite_score(components)
    g = grade_from_composite(comp)
    return {
        "symbol": symbol,
        "earnings_date": earnings_date,
        "components": dict(components),
        "composite_score": comp,
        "grade": g,
        "last_close_inr": last_close_inr,
        "market_cap": market_cap,
        "details": details,
    }
