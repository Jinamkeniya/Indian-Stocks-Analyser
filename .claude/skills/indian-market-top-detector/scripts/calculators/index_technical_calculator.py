"""Index technical structure: MA stack, failed rally, lower highs (Nifty 50 + Bank Nifty)."""

from __future__ import annotations

from calculators.math_utils import calc_sma


def _chrono(records: list[dict]) -> list[dict]:
    return sorted(records or [], key=lambda r: r["date"])


def _analyze_single(name: str, records: list[dict]) -> dict:
    ch = _chrono(records)
    closes = [float(d["close"]) for d in ch]
    highs = [float(d["high"]) for d in ch]
    lows = [float(d["low"]) for d in ch]
    score = 0.0
    detail: dict = {"name": name}

    if len(closes) < 50:
        detail["note"] = "insufficient_data"
        return {"detail": detail, "score": 10.0}

    sma20 = calc_sma(closes, 20)
    sma50 = calc_sma(closes, 50)
    sma200_list = calc_sma(closes, 200) if len(closes) >= 200 else []

    last = closes[-1]
    s20 = sma20[-1] if sma20 else None
    s50 = sma50[-1] if sma50 else None
    s200 = sma200_list[-1] if sma200_list else None

    detail["last_close"] = round(last, 2)
    detail["sma20"] = round(s20, 2) if s20 else None
    detail["sma50"] = round(s50, 2) if s50 else None
    detail["sma200"] = round(s200, 2) if s200 else None

    # Bearish MA stack: price below shorter MAs and 20 < 50 < 200
    bear_stack = 0
    if s20 and last < s20:
        bear_stack += 15
    if s50 and last < s50:
        bear_stack += 15
    if s200 and last < s200:
        bear_stack += 20
    if s20 and s50 and s200 and s20 < s50 < s200:
        bear_stack += 25
    score += min(40.0, bear_stack)

    # Lower highs: last 3 swing highs declining (local maxima)
    swing_highs: list[float] = []
    for i in range(2, len(highs) - 2):
        if highs[i] > highs[i - 1] and highs[i] > highs[i - 2] and highs[i] > highs[i + 1] and highs[i] > highs[i + 2]:
            swing_highs.append(highs[i])
    swing_highs = swing_highs[-5:]
    lower_highs = len(swing_highs) >= 3 and swing_highs[-1] < swing_highs[-2] < swing_highs[-3]
    detail["lower_highs_pattern"] = lower_highs
    if lower_highs:
        score += 25.0
    elif len(swing_highs) >= 2 and swing_highs[-1] < swing_highs[-2]:
        score += 12.0

    # Failed rally: rebound toward SMA20 then close back below it within last 5 bars
    failed_rally = False
    if s20 and len(closes) >= 6:
        recent = closes[-6:]
        recent_high = max(recent[:-1])
        if recent_high >= s20 * 0.998 and last < s20:
            failed_rally = True
    detail["failed_rally_near_sma20"] = failed_rally
    if failed_rally:
        score += 20.0

    return {"detail": detail, "score": min(100.0, score)}


def analyze_index_technicals(
    nifty_records: list[dict] | None,
    bank_records: list[dict] | None,
) -> dict:
    n = _analyze_single("NIFTY 50", nifty_records or [])
    b = _analyze_single("NIFTY BANK", bank_records or [])
    combined = min(100.0, (n["score"] + b["score"]) / 2.0)
    return {
        "nifty": n["detail"],
        "bank_nifty": b["detail"],
        "nifty_score": round(n["score"], 1),
        "bank_nifty_score": round(b["score"], 1),
        "score": round(combined, 1),
    }
