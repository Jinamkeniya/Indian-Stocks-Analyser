"""VCP base: ATR-based zigzag, successive contractions, pivot and stop."""

from __future__ import annotations

import math


def _true_range(
    high: float, low: float, prev_close: float | None
) -> float:
    if prev_close is None:
        return high - low
    return max(high - low, abs(high - prev_close), abs(low - prev_close))


def _wilder_atr(
    highs: list[float], lows: list[float], closes: list[float], period: int = 14
) -> list[float | None]:
    n = len(closes)
    tr: list[float] = []
    for i in range(n):
        pc = closes[i - 1] if i > 0 else None
        tr.append(_true_range(highs[i], lows[i], pc))
    atr: list[float | None] = [None] * n
    if n < period + 1:
        return atr
    first = sum(tr[1 : period + 1]) / period
    atr[period] = first
    for i in range(period + 1, n):
        prev = atr[i - 1]
        if prev is None:
            break
        atr[i] = (prev * (period - 1) + tr[i]) / period
    return atr


def _atr_zigzag(
    highs: list[float],
    lows: list[float],
    closes: list[float],
    atr_period: int = 14,
    mult: float = 1.75,
) -> list[tuple[int, str, float]]:
    """Return pivot list (index, 'H'|'L', price) chronological."""
    n = len(closes)
    atr = _wilder_atr(highs, lows, closes, atr_period)
    pivots: list[tuple[int, str, float]] = []
    if n < atr_period + 5:
        return pivots

    start = atr_period + 1
    trend = 1  # +1 seek swing high, -1 seek swing low
    extreme_idx = start
    extreme_val = highs[start]
    if trend != 1:
        extreme_val = lows[start]

    i = start + 1
    while i < n:
        a = atr[i]
        if a is None or a <= 0:
            i += 1
            continue
        thresh = mult * a

        if trend == 1:
            if highs[i] > extreme_val:
                extreme_val = highs[i]
                extreme_idx = i
            if lows[i] < extreme_val - thresh:
                pivots.append((extreme_idx, "H", extreme_val))
                trend = -1
                extreme_val = lows[i]
                extreme_idx = i
        else:
            if lows[i] < extreme_val:
                extreme_val = lows[i]
                extreme_idx = i
            if highs[i] > extreme_val + thresh:
                pivots.append((extreme_idx, "L", extreme_val))
                trend = 1
                extreme_val = highs[i]
                extreme_idx = i
        i += 1

    return pivots


def _lh_legs(pivots: list[tuple[int, str, float]]) -> list[dict]:
    """Chronological trough→peak legs from zigzag pivots."""
    legs: list[dict] = []
    i = 0
    while i < len(pivots) - 1:
        _, t0, _ = pivots[i]
        _, t1, _ = pivots[i + 1]
        if t0 == "L" and t1 == "H":
            lo_idx, _, lo_p = pivots[i]
            hi_idx, _, hi_p = pivots[i + 1]
            if lo_p > 0:
                range_pct = (hi_p - lo_p) / lo_p * 100.0
                legs.append(
                    {
                        "trough_index": lo_idx,
                        "peak_index": hi_idx,
                        "trough_price": lo_p,
                        "peak_price": hi_p,
                        "range_pct": round(range_pct, 4),
                    }
                )
            i += 2
        else:
            i += 1
    return legs


def _longest_decreasing_suffix(
    legs: list[dict], min_pairs: int = 2, max_pairs: int = 5
) -> list[dict]:
    """Longest contiguous suffix with strictly decreasing range_pct; cap max_pairs."""
    if len(legs) < min_pairs:
        return []
    run: list[dict] = [legs[-1]]
    for j in range(len(legs) - 2, -1, -1):
        if legs[j]["range_pct"] > run[0]["range_pct"] + 1e-9:
            run.insert(0, legs[j])
        else:
            break
    if len(run) < min_pairs:
        return []
    if len(run) > max_pairs:
        run = run[-max_pairs:]
    ok = all(
        run[k]["range_pct"] > run[k + 1]["range_pct"] + 1e-9
        for k in range(len(run) - 1)
    )
    return run if ok else []


def _extract_contractions(
    pivots: list[tuple[int, str, float]],
    min_pairs: int = 2,
    max_pairs: int = 5,
) -> tuple[list[dict], float | None, float | None]:
    legs = _lh_legs(pivots)
    chain = _longest_decreasing_suffix(legs, min_pairs, max_pairs)
    if not chain:
        return [], None, None
    pivot = chain[-1]["peak_price"]
    stop = chain[-1]["trough_price"]
    return chain, pivot, stop


def _score_contractions(contractions: list[dict]) -> float:
    if not contractions:
        return 0.0
    n = len(contractions)
    count_score = min(100.0, (n / 5.0) * 100.0)
    first = contractions[0]["range_pct"]
    last = contractions[-1]["range_pct"]
    if first <= 0:
        tight_score = 0.0
    else:
        ratio = last / first
        tight_score = max(0.0, min(100.0, (1.0 - ratio) * 100.0))
    span = contractions[-1]["peak_index"] - contractions[0]["trough_index"]
    dur_score = max(0.0, min(100.0, span / 60.0 * 100.0))
    return round(0.35 * count_score + 0.45 * tight_score + 0.20 * dur_score, 2)


def evaluate(
    highs: list[float],
    lows: list[float],
    closes: list[float],
    atr_mult: float = 1.75,
) -> dict:
    """
    highs, lows, closes: oldest → newest.
    """
    n = len(closes)
    if n < 120:
        return {
            "pass": False,
            "score": 0.0,
            "pivot_price": None,
            "stop_price": None,
            "contractions": [],
            "pivots": [],
            "reason": "insufficient_bars",
        }

    pivots = _atr_zigzag(highs, lows, closes, 14, atr_mult)
    contractions, pivot_price, stop_price = _extract_contractions(pivots)

    passed = len(contractions) >= 2 and pivot_price is not None and stop_price is not None
    score = _score_contractions(contractions) if passed else 0.0

    return {
        "pass": passed,
        "score": score,
        "pivot_price": pivot_price,
        "stop_price": stop_price,
        "contractions": contractions,
        "pivots": [
            {"index": i, "type": t, "price": round(p, 4)} for i, t, p in pivots[-24:]
        ],
    }
