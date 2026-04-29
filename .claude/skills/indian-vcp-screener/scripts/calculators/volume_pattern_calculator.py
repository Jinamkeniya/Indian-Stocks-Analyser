"""Volume dry-up in base vs 50-day average; 0–100 score."""

from __future__ import annotations


def _sma_int(values: list[float], period: int) -> float | None:
    if len(values) < period:
        return None
    return sum(values[-period:]) / period


def evaluate(
    volumes: list[float],
    contractions: list[dict],
    n_bars: int,
) -> dict:
    """
    volumes: oldest → newest (same length as price series).
    contractions: from vcp_pattern_calculator (trough_index, peak_index in bar indices).
    """
    if not volumes or n_bars != len(volumes):
        return {"score": 0.0, "pass": False, "detail": {}}

    vol50 = _sma_int([float(v) for v in volumes], 50)
    if vol50 is None or vol50 <= 0:
        return {"score": 0.0, "pass": False, "detail": {"reason": "no_vol50"}}

    if not contractions:
        return {"score": 0.0, "pass": False, "detail": {}}

    last = contractions[-1]
    tix = int(last["trough_index"])
    pix = int(last["peak_index"])
    lo = max(0, min(tix, pix))
    hi = min(n_bars - 1, max(tix, pix))
    seg = [float(volumes[i]) for i in range(lo, hi + 1)]
    if not seg:
        return {"score": 0.0, "pass": False, "detail": {}}

    last_con_avg = sum(seg) / len(seg)
    ratio_last = last_con_avg / vol50

    # Earlier contractions average (if any)
    prior_ratios: list[float] = []
    for c in contractions[:-1]:
        a = int(c["trough_index"])
        b = int(c["peak_index"])
        p0 = max(0, min(a, b))
        p1 = min(n_bars - 1, max(a, b))
        chunk = [float(volumes[i]) for i in range(p0, p1 + 1)]
        if chunk:
            prior_ratios.append((sum(chunk) / len(chunk)) / vol50)

    trend_score = 50.0
    if len(prior_ratios) >= 1 and ratio_last < min(prior_ratios):
        trend_score = 90.0
    elif len(prior_ratios) >= 1 and ratio_last <= sum(prior_ratios) / len(prior_ratios):
        trend_score = 70.0

    # Tighter dry-up vs 50d = better
    if ratio_last <= 0.65:
        dry = 100.0
    elif ratio_last <= 0.85:
        dry = 80.0
    elif ratio_last <= 1.0:
        dry = 55.0
    elif ratio_last <= 1.2:
        dry = 35.0
    else:
        dry = 15.0

    score = round(0.5 * dry + 0.5 * trend_score, 2)
    return {
        "score": score,
        "pass": ratio_last <= 1.05,
        "detail": {
            "avg_volume_last_contraction": round(last_con_avg, 2),
            "volume_sma50": round(vol50, 2),
            "ratio_last_contraction_to_sma50": round(ratio_last, 4),
            "prior_contraction_ratios_to_sma50": [round(x, 4) for x in prior_ratios],
        },
    }
