"""Composite PEAD score: setup_quality, breakout_strength, liquidity, risk_reward."""

from __future__ import annotations

from typing import Any

WEIGHTS = {
    "setup_quality": 30,
    "breakout_strength": 25,
    "liquidity": 25,
    "risk_reward": 20,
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


def grade_meets_min(grade: str, min_grade: str) -> bool:
    return GRADE_ORDER.get(grade.upper(), 0) >= GRADE_ORDER.get(min_grade.upper(), 0)


def build_result(
    symbol: str,
    earnings_date: str,
    *,
    stage: str,
    weeks_since_earnings: int,
    components: dict[str, int],
    details: dict[str, Any],
    weekly_candles: list[dict],
    first_red: dict[str, Any] | None,
    liquidity_details: dict[str, Any],
    risk_reward_details: dict[str, Any],
    source_grade: str | None = None,
) -> dict[str, Any]:
    return {
        "symbol": symbol,
        "earnings_date": earnings_date[:10],
        "stage": stage,
        "weeks_since_earnings": weeks_since_earnings,
        "source_grade": source_grade,
        "components": dict(components),
        "composite_score": composite_score(components),
        "first_red_weekly": first_red,
        "weekly_candles": weekly_candles,
        "liquidity": liquidity_details,
        "risk_reward": risk_reward_details,
        "details": details,
    }
