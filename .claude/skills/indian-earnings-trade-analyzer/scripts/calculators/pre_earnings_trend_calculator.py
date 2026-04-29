"""20-trading-day return into earnings close and score."""

from __future__ import annotations

from typing import Any, Optional


def _score_from_return(ret_pct: float) -> int:
    if ret_pct > 15:
        return 100
    if ret_pct > 10:
        return 85
    if ret_pct > 5:
        return 65
    if ret_pct >= 0:
        return 45
    return 20


def calculate(asc_bars: list[dict[str, Any]], earnings_date: str) -> Optional[dict[str, Any]]:
    """
    Return from close 20 trading days before announcement day to close on announcement day
    (last bar with date <= earnings_date).
    """
    if not asc_bars:
        return None

    def d(b: dict) -> str:
        return str(b["date"])[:10]

    idx_end = -1
    for i, bar in enumerate(asc_bars):
        if d(bar) <= earnings_date:
            idx_end = i

    if idx_end < 0:
        return None

    idx_start = idx_end - 20
    if idx_start < 0:
        return None

    c_end = float(asc_bars[idx_end]["close"])
    c_start = float(asc_bars[idx_start]["close"])
    if c_start <= 0:
        return None

    ret_pct = (c_end - c_start) / c_start * 100.0

    return {
        "score": _score_from_return(ret_pct),
        "return_pct_20d": round(ret_pct, 4),
        "start_date": d(asc_bars[idx_start]),
        "end_date": d(asc_bars[idx_end]),
    }
