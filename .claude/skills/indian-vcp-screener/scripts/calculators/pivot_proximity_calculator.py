"""Proximity to pivot, breakout on volume, risk % from entry vs stop."""

from __future__ import annotations


def _sma_int(values: list[float], period: int) -> float | None:
    if len(values) < period:
        return None
    return sum(values[-period:]) / period


def evaluate(
    current_price: float,
    pivot_price: float | None,
    stop_price: float | None,
    last_volume: float,
    volumes: list[float],
) -> dict:
    """
    current_price: latest close.
    volumes: oldest → newest.
    """
    if pivot_price is None or pivot_price <= 0 or current_price <= 0:
        return {
            "score": 0.0,
            "risk_pct": None,
            "detail": {"reason": "no_pivot"},
        }

    dist_pct = abs(current_price - pivot_price) / pivot_price * 100.0
    if current_price >= pivot_price:
        prox = min(100.0, 40.0 + (100.0 - min(dist_pct, 20.0) * 5.0))
    else:
        if dist_pct <= 5.0:
            prox = 95.0
        elif dist_pct <= 10.0:
            prox = 75.0
        elif dist_pct <= 15.0:
            prox = 50.0
        else:
            prox = max(0.0, 40.0 - dist_pct * 2.0)

    vol50 = _sma_int([float(v) for v in volumes], 50)
    breakout_boost = 0.0
    if (
        vol50
        and vol50 > 0
        and current_price > pivot_price
        and last_volume >= 1.25 * vol50
    ):
        breakout_boost = 25.0

    score = min(100.0, prox + breakout_boost)
    if breakout_boost:
        score = min(100.0, max(score, 85.0))

    entry = current_price
    risk_pct = None
    if stop_price is not None and entry > 0 and entry > stop_price:
        risk_pct = round((entry - stop_price) / entry * 100.0, 3)

    return {
        "score": round(score, 2),
        "risk_pct": risk_pct,
        "detail": {
            "distance_to_pivot_pct": round(dist_pct, 3),
            "above_pivot": current_price >= pivot_price,
            "volume_breakout": bool(breakout_boost),
        },
    }
