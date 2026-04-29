"""Earnings gap % and score from session timing (post-MH results → next open vs prior close)."""

from __future__ import annotations

from typing import Any, Optional


def _score_from_gap_pct(gap_pct: float) -> int:
    """Map signed gap % to score (long-biased: large upside gaps score highest)."""
    if gap_pct >= 10:
        return 100
    if gap_pct >= 7:
        return 85
    if gap_pct >= 5:
        return 70
    if gap_pct >= 3:
        return 55
    if gap_pct >= 1:
        return 35
    if gap_pct > 0:
        return 15
    # Flat to down
    return 15


def calculate(asc_bars: list[dict[str, Any]], earnings_date: str) -> Optional[dict[str, Any]]:
    """
    Gap = (next_trading_day_open - prior_day_close) / prior_day_close * 100.
    prior_day = last bar with date <= earnings_date; next = first bar with date > prior_day.
    """
    if not asc_bars:
        return None

    def d(b: dict) -> str:
        return str(b["date"])[:10]

    # Last trading day on or before earnings_date (bars are chronological ascending)
    prior = None
    for bar in asc_bars:
        if d(bar) <= earnings_date:
            prior = bar

    if prior is None:
        return None

    prior_date = d(prior)
    next_bar = None
    for bar in asc_bars:
        if d(bar) > prior_date:
            next_bar = bar
            break

    if next_bar is None:
        return None

    prev_close = float(prior["close"])
    if prev_close <= 0:
        return None

    nxt_open = float(next_bar["open"])
    gap_pct = (nxt_open - prev_close) / prev_close * 100.0

    return {
        "score": _score_from_gap_pct(gap_pct),
        "gap_pct": round(gap_pct, 4),
        "prior_date": prior_date,
        "reaction_date": d(next_bar),
        "prior_close": prev_close,
        "reaction_open": nxt_open,
    }
