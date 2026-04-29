"""Breadth divergence: index vs optional % above 200-DMA breadth."""

from __future__ import annotations


def analyze_breadth_divergence(
    nifty_close: float | None,
    period_high: float | None,
    breadth_200dma_pct: float | None,
) -> dict:
    """
    Score 0–100: high when index is near its range high but optional breadth is weak.
    If breadth_200dma_pct is omitted, uses only distance-from-high (weaker signal).
    """
    score = 0.0
    dist_pct: float | None = None
    if nifty_close and period_high and period_high > 0:
        dist_pct = (period_high - nifty_close) / period_high * 100.0

    # Near highs: within 3% of period high
    near_high = dist_pct is not None and dist_pct <= 3.0
    moderate_high = dist_pct is not None and dist_pct <= 8.0

    if breadth_200dma_pct is not None:
        weak_breadth = breadth_200dma_pct < 45.0
        very_weak = breadth_200dma_pct < 35.0
        if near_high and very_weak:
            score = 90.0
        elif near_high and weak_breadth:
            score = 75.0
        elif moderate_high and very_weak:
            score = 60.0
        elif moderate_high and weak_breadth:
            score = 45.0
        elif weak_breadth:
            score = 30.0
        elif very_weak:
            score = 25.0
        else:
            score = 10.0
    else:
        if near_high:
            score = 40.0
        elif moderate_high:
            score = 25.0
        elif dist_pct is not None and dist_pct <= 15.0:
            score = 15.0
        else:
            score = 5.0

    return {
        "nifty_distance_from_period_high_pct": round(dist_pct, 2) if dist_pct is not None else None,
        "breadth_200dma_pct": breadth_200dma_pct,
        "breadth_input_used": breadth_200dma_pct is not None,
        "score": round(min(100.0, score), 1),
    }
