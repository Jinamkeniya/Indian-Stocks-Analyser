"""Price vs 200-day SMA after first reaction day; rising vs flat SMA."""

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
    After earnings: use close on first trading day after announcement day (same as gap reaction day).
    Above and rising: close > SMA200 and SMA200(reaction) > SMA200(prior bar).
    Above flat: close > SMA200 else not rising.
    Below: close < SMA200.
    """
    if len(asc_bars) < 201:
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
    idx_rx = None
    for j in range(idx_t + 1, len(asc_bars)):
        if d(asc_bars[j]) > t_date:
            idx_rx = j
            break

    if idx_rx is None or idx_rx < 199:
        return None

    closes = [float(b["close"]) for b in asc_bars]
    sma_now = _sma(closes, 200, idx_rx)
    sma_prev = _sma(closes, 200, idx_rx - 1)
    if sma_now is None or sma_prev is None:
        return None

    c_rx = closes[idx_rx]
    above = c_rx > sma_now
    rising = sma_now > sma_prev

    if above and rising:
        score = 100
        regime = "above_rising"
    elif above:
        score = 70
        regime = "above_flat"
    else:
        score = 30
        regime = "below"

    return {
        "score": score,
        "regime": regime,
        "close_reaction": c_rx,
        "sma200": round(sma_now, 4),
        "sma200_prior": round(sma_prev, 4),
        "reaction_date": d(asc_bars[idx_rx]),
    }
