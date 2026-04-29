"""Minervini 7-point Trend Template (Stage 2) — pass/fail and 0–100 score."""

from __future__ import annotations


def _sma(values: list[float], period: int) -> list[float | None]:
    n = len(values)
    out: list[float | None] = [None] * n
    if period <= 0 or n < period:
        return out
    s = sum(values[:period])
    out[period - 1] = s / period
    for i in range(period, n):
        s += values[i] - values[i - period]
        out[i] = s / period
    return out


def evaluate(closes: list[float]) -> dict:
    """
    closes: chronological, oldest → newest.

    Returns dict with pass (all seven), score 0–100, per-condition flags, detail.
    """
    n = len(closes)
    need = 200 + 21  # 200 SMA + 21-day lookback for SMA200 slope
    if n < need:
        return {
            "pass": False,
            "score": 0.0,
            "conditions": {},
            "reason": f"need_at_least_{need}_bars",
        }

    last = -1
    c = closes[last]

    sma50 = _sma(closes, 50)
    sma150 = _sma(closes, 150)
    sma200 = _sma(closes, 200)

    s50 = sma50[last]
    s150 = sma150[last]
    s200 = sma200[last]
    if s50 is None or s150 is None or s200 is None:
        return {"pass": False, "score": 0.0, "conditions": {}, "reason": "sma_nan"}

    # 52w approx: last 252 sessions on available history
    look = min(252, n)
    window = closes[-look:]
    w52_high = max(window)
    w52_low = min(window)

    # 1–2: price above 150 / 200
    c1 = c > s150
    c2 = c > s200
    # 3: 150 > 200
    c3 = s150 > s200
    # 4: 200 SMA rising for 1+ month (~21 trading days)
    i_slope = n - 22
    s200_then = sma200[i_slope]
    c4 = s200_then is not None and s200 > s200_then
    # 5: 50 > 150 and 50 > 200
    c5 = s50 > s150 and s50 > s200
    # 6: price > 50 SMA
    c6 = c > s50
    # 7: within 25% of 52w high; at least 30% above 52w low
    dist_high_pct = (w52_high - c) / w52_high if w52_high else 1.0
    c7a = dist_high_pct <= 0.25
    if w52_low <= 0:
        c7b = False
    else:
        c7b = (c - w52_low) / w52_low >= 0.30
    c7 = c7a and c7b

    flags = {
        "price_above_150_sma": c1,
        "price_above_200_sma": c2,
        "sma150_above_sma200": c3,
        "sma200_rising_21d": c4,
        "sma50_above_150_and_200": c5,
        "price_above_50_sma": c6,
        "near_52w_high_and_above_52w_low": c7,
    }
    passed = all(flags.values())
    score = sum(100.0 / 7.0 for v in flags.values() if v)

    return {
        "pass": passed,
        "score": round(score, 2),
        "conditions": flags,
        "detail": {
            "close": c,
            "sma50": s50,
            "sma150": s150,
            "sma200": s200,
            "approx_52w_high": w52_high,
            "approx_52w_low": w52_low,
            "pct_below_52w_high": round(dist_high_pct * 100, 2),
            "pct_above_52w_low": round(
                ((c - w52_low) / w52_low * 100) if w52_low > 0 else 0.0, 2
            ),
        },
    }
