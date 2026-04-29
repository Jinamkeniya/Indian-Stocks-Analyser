"""Leading sectoral indices: deterioration from 52-week (period) high."""

from __future__ import annotations

LEADERS = ("NIFTY IT", "NIFTY BANK", "NIFTY AUTO", "NIFTY PHARMA", "NIFTY FMCG")
DETERIORATION_THRESHOLD_PCT = 10.0  # "off highs" definition
BOOST_PCT = 60.0  # share of indices deteriorating to max out boost


def _chrono(records: list[dict]) -> list[dict]:
    return sorted(records or [], key=lambda r: r["date"])


def _deterioration_pct(records: list[dict]) -> float | None:
    ch = _chrono(records)
    if not ch:
        return None
    closes = [d["close"] for d in ch]
    highs = [d["high"] for d in ch]
    period_high = max(highs)
    last = closes[-1]
    if period_high <= 0:
        return None
    return (period_high - last) / period_high * 100.0


def analyze_leading_sectors(client_histories: dict[str, list[dict]]) -> dict:
    """
    Score 0–100: higher when most tracked leaders are materially off period highs.
    Spec: if >60% show deterioration, boost score (captured via aggregate scoring).
    """
    per: list[dict] = []
    deteriorating = 0
    for sym in LEADERS:
        hist = client_histories.get(sym) or []
        dp = _deterioration_pct(hist)
        is_det = dp is not None and dp >= DETERIORATION_THRESHOLD_PCT
        if is_det:
            deteriorating += 1
        per.append({
            "symbol": sym,
            "distance_from_period_high_pct": round(dp, 2) if dp is not None else None,
            "deteriorating": is_det,
        })

    n = len(LEADERS)
    share = (deteriorating / n * 100.0) if n else 0.0
    # Map share to 0–100: 0% deteriorating -> low score; 100% -> high
    base = share * 0.85
    boost = 15.0 if share >= BOOST_PCT else 0.0
    score = min(100.0, base + boost)

    return {
        "symbols": list(LEADERS),
        "deterioration_threshold_pct": DETERIORATION_THRESHOLD_PCT,
        "deteriorating_count": deteriorating,
        "deteriorating_share_pct": round(share, 1),
        "per_index": per,
        "score": round(score, 1),
    }
