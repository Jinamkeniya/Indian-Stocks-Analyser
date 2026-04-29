"""Price vs 50-day SMA after reaction; reward cross above on gap window."""

from __future__ import annotations

from typing import Any, Optional


def _sma(closes: list[float], length: int, end_idx: int) -> Optional[float]:
    if end_idx < length - 1:
        return None
    chunk = closes[end_idx - length + 1 : end_idx + 1]
    if len(chunk) != length:
        return None
    return sum(chunk) / length


def calculate(asc_bars: list[dict[str, Any]], earnings_date: str) -> Optional[dict[str, Any]]:
    """
    Crossed above on gap: close on T <= SMA50(T) and close on reaction day > SMA50(reaction).
    Else above = 80, below = 20.
    """
    if len(asc_bars) < 51:
        return None

    def d(b: dict) -> str:
        return str(b["date"])[:10]

    idx_t = -1
    for i, bar in enumerate(asc_bars):
        if d(bar) <= earnings_date:
            idx_t = i

    if idx_t < 0 or idx_t < 49:
        return None

    t_date = d(asc_bars[idx_t])
    idx_rx = None
    for j in range(idx_t + 1, len(asc_bars)):
        if d(asc_bars[j]) > t_date:
            idx_rx = j
            break

    if idx_rx is None or idx_rx < 49:
        return None

    closes = [float(b["close"]) for b in asc_bars]
    sma_t = _sma(closes, 50, idx_t)
    sma_rx = _sma(closes, 50, idx_rx)
    if sma_t is None or sma_rx is None:
        return None

    c_t = closes[idx_t]
    c_rx = closes[idx_rx]

    crossed = c_t <= sma_t and c_rx > sma_rx
    if crossed:
        score = 100
        regime = "crossed_above_on_gap"
    elif c_rx > sma_rx:
        score = 80
        regime = "above"
    else:
        score = 20
        regime = "below"

    return {
        "score": score,
        "regime": regime,
        "close_announcement": c_t,
        "close_reaction": c_rx,
        "sma50_announcement": round(sma_t, 4),
        "sma50_reaction": round(sma_rx, 4),
        "reaction_date": d(asc_bars[idx_rx]),
    }
