"""Weighted relative strength vs Nifty 50 (63/126/189/252 trading days)."""

from __future__ import annotations


def _total_return(closes: list[float], days: int) -> float | None:
    if len(closes) < days + 1:
        return None
    old = closes[-days - 1]
    new = closes[-1]
    if old <= 0:
        return None
    return (new - old) / old


def evaluate(stock_closes: list[float], nifty_closes: list[float]) -> dict:
    """
    closes: oldest → newest; align by taking the last min(len) bars of each
    (caller should pass same trading-day counts from shared history fetch).
    """
    m = min(len(stock_closes), len(nifty_closes))
    if m < 64:
        return {
            "score": 0.0,
            "detail": {"reason": "insufficient_overlap"},
            "rs_by_period": {},
        }

    sc = stock_closes[-m:]
    nc = nifty_closes[-m:]

    periods = [
        (63, 0.40),
        (126, 0.30),
        (189, 0.20),
        (252, 0.10),
    ]
    rs_parts: list[tuple[float, float]] = []
    rs_by_period: dict[str, dict[str, float | None]] = {}

    for d, w in periods:
        sr = _total_return(sc, d)
        nr = _total_return(nc, d)
        ratio: float | None = None
        if sr is not None and nr is not None:
            if abs(nr) < 1e-8:
                ratio = 1.0 if abs(sr) < 1e-8 else (10.0 if sr > 0 else 0.0)
            else:
                ratio = sr / nr
            rs_parts.append((ratio, w))
        rs_by_period[str(d)] = {
            "stock_return": round(sr * 100, 3) if sr is not None else None,
            "nifty_return": round(nr * 100, 3) if nr is not None else None,
            "rs_ratio": round(ratio, 4) if ratio is not None else None,
            "weight": w,
        }

    if not rs_parts:
        return {
            "score": 0.0,
            "detail": {"reason": "no_rs_legs"},
            "rs_by_period": rs_by_period,
        }

    wsum = sum(w for _, w in rs_parts)
    weighted = sum(r * w for r, w in rs_parts) / wsum if wsum else 0.0

    if weighted >= 1.4:
        score = 100.0
    elif weighted >= 1.15:
        score = 80.0 + (weighted - 1.15) / 0.25 * 20.0
    elif weighted >= 1.0:
        score = 60.0 + (weighted - 1.0) / 0.15 * 20.0
    elif weighted >= 0.85:
        score = 40.0 + (weighted - 0.85) / 0.15 * 20.0
    elif weighted >= 0.65:
        score = 20.0 + (weighted - 0.65) / 0.20 * 20.0
    else:
        score = max(0.0, weighted / 0.65 * 20.0)

    return {
        "score": round(min(100.0, max(0.0, score)), 2),
        "detail": {"weighted_rs_ratio": round(weighted, 4)},
        "rs_by_period": rs_by_period,
    }
