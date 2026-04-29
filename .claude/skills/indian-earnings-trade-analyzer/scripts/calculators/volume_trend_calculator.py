"""Earnings-day + day-after volume vs 60-day pre-event average."""

from __future__ import annotations

from typing import Any, Optional


def _score_from_ratio(ratio: float) -> int:
    if ratio > 3:
        return 100
    if ratio >= 2:
        return 80
    if ratio >= 1.5:
        return 60
    if ratio >= 1:
        return 40
    return 15


def calculate(asc_bars: list[dict[str, Any]], earnings_date: str) -> Optional[dict[str, Any]]:
    """
    Ratio = avg(volume on T, volume on T_next) / mean(volume over 60 trading days strictly before T).
    T = last bar with date <= earnings_date.
    """
    if not asc_bars:
        return None

    def d(b: dict) -> str:
        return str(b["date"])[:10]

    idx_t = -1
    for i, bar in enumerate(asc_bars):
        if d(bar) <= earnings_date:
            idx_t = i

    if idx_t < 0:
        return None

    t_date = d(asc_bars[idx_t])
    idx_t_next = None
    for j in range(idx_t + 1, len(asc_bars)):
        if d(asc_bars[j]) > t_date:
            idx_t_next = j
            break

    if idx_t_next is None:
        return None

    if idx_t < 60:
        return None

    window = asc_bars[idx_t - 60 : idx_t]
    vols_pre = [float(b["volume"]) for b in window]
    mean_pre = sum(vols_pre) / len(vols_pre) if vols_pre else 0.0
    if mean_pre <= 0:
        return None

    v_t = float(asc_bars[idx_t]["volume"])
    v_next = float(asc_bars[idx_t_next]["volume"])
    avg_event = (v_t + v_next) / 2.0
    ratio = avg_event / mean_pre

    return {
        "score": _score_from_ratio(ratio),
        "volume_ratio": round(ratio, 4),
        "avg_volume_event_2d": round(avg_event, 2),
        "avg_volume_60d_pre": round(mean_pre, 2),
        "earnings_day": t_date,
        "day_after": d(asc_bars[idx_t_next]),
    }
