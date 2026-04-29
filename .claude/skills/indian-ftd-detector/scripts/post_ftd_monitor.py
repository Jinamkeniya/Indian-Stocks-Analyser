#!/usr/bin/env python3
"""Post-FTD health: distribution days, invalidation, power trend, quality score."""

from __future__ import annotations

import math
from typing import Any, Optional


def _to_chrono(history: list[dict]) -> list[dict]:
    if not history:
        return []
    return sorted(history, key=lambda b: b["date"])


def _sma(values: list[float], period: int) -> list[float]:
    out: list[float] = []
    for i in range(len(values)):
        if i + 1 < period:
            out.append(float("nan"))
        else:
            window = values[i - period + 1 : i + 1]
            out.append(sum(window) / period)
    return out


def _ema(values: list[float], period: int) -> list[float]:
    if not values:
        return []
    k = 2.0 / (period + 1)
    out: list[float] = []
    ema_val: Optional[float] = None
    for i, v in enumerate(values):
        if i < period - 1:
            out.append(float("nan"))
        elif i == period - 1:
            ema_val = sum(values[:period]) / period
            out.append(ema_val)
        else:
            assert ema_val is not None
            ema_val = v * k + ema_val * (1 - k)
            out.append(ema_val)
    return out


def _is_distribution_day(chrono: list[dict], i: int) -> bool:
    """Down close vs prior day with higher volume (CAN SLIM-style)."""
    if i < 1:
        return False
    return chrono[i]["close"] < chrono[i - 1]["close"] and chrono[i]["volume"] > chrono[
        i - 1
    ]["volume"]


def _power_trend(chrono: list[dict]) -> dict[str, Any]:
    closes = [b["close"] for b in chrono]
    ema21 = _ema(closes, 21)
    sma50 = _sma(closes, 50)
    last = len(chrono) - 1
    if last < 0:
        return {"active": False, "reason": "no data"}

    e = ema21[last]
    s = sma50[last]
    if last >= 1:
        e_prev = ema21[last - 1]
        s_prev = sma50[last - 1]
    else:
        e_prev = float("nan")
        s_prev = float("nan")

    price = chrono[last]["close"]

    if any(math.isnan(x) for x in (e, s, e_prev, s_prev)):
        return {"active": False, "reason": "insufficient bars for 21 EMA / 50 SMA"}

    rising = e > e_prev and s > s_prev
    ema_above_sma = e > s
    price_above_ema = price > e
    active = bool(ema_above_sma and rising and price_above_ema)

    return {
        "active": active,
        "ema21": round(e, 2),
        "sma50": round(s, 2),
        "price": round(price, 2),
        "ema21_rising": e > e_prev,
        "sma50_rising": s > s_prev,
        "price_above_21ema": price > e,
        "ema21_above_sma50": e > s,
    }


def _exposure_from_score(score: int) -> str:
    if score >= 80:
        return "75–100% of strategic equity exposure"
    if score >= 60:
        return "50–75%"
    if score >= 40:
        return "25–50%"
    return "0–25% (capital preservation / wait)"


def assess_post_ftd_health(
    history: list[dict],
    index_analysis: dict[str, Any],
    max_distribution_days_fail: int = 5,
) -> dict[str, Any]:
    """
    index_analysis: output of analyze_single_index for one index (needs ftd, state).
    """
    chrono = _to_chrono(history)
    sym = index_analysis.get("symbol", "INDEX")
    state = index_analysis.get("state")
    ftd = index_analysis.get("ftd")

    base: dict[str, Any] = {
        "symbol": sym,
        "applicable": False,
        "distribution_days_after_ftd": 0,
        "distribution_fail": False,
        "invalidated_below_ftd_low": False,
        "power_trend": _power_trend(chrono),
        "quality_score": None,
        "exposure_guidance": None,
        "notes": [],
    }

    if state not in ("FTD_CONFIRMED", "FTD_INVALIDATED") or not ftd:
        base["notes"].append(
            "Post-FTD metrics apply once a FTD is identified; using power trend / score partials only."
        )
        pt = base["power_trend"]
        score = 40
        if pt.get("active"):
            score = 55
        base["quality_score"] = score
        base["exposure_guidance"] = _exposure_from_score(score)
        return base

    base["applicable"] = True
    ftd_idx = ftd["bar_index"]
    ftd_low = ftd["low"]

    dist = 0
    for i in range(ftd_idx + 1, len(chrono)):
        if _is_distribution_day(chrono, i):
            dist += 1

    base["distribution_days_after_ftd"] = dist
    base["distribution_fail"] = dist >= max_distribution_days_fail
    if base["distribution_fail"]:
        base["notes"].append(
            f"Distribution day count {dist} >= {max_distribution_days_fail} (historically fragile follow-through)."
        )

    invalidated = False
    for i in range(ftd_idx + 1, len(chrono)):
        if chrono[i]["close"] < ftd_low:
            invalidated = True
            break
    base["invalidated_below_ftd_low"] = invalidated
    if invalidated:
        base["notes"].append("Close below FTD session low — structural invalidation.")

    pt = _power_trend(chrono)
    base["power_trend"] = pt

    # Quality score 0–100
    score = 50
    if invalidated or state == "FTD_INVALIDATED":
        score = min(score, 25)
    if base["distribution_fail"]:
        score -= 35
    else:
        score -= min(30, dist * 8)

    if pt.get("active"):
        score += 25
    else:
        score -= 15

    tier = ftd.get("tier", "qualifying")
    if tier == "excellent":
        score += 15
    elif tier == "strong":
        score += 10
    elif tier == "qualifying":
        score += 5

    score = int(max(0, min(100, round(score))))
    base["quality_score"] = score
    base["exposure_guidance"] = _exposure_from_score(score)

    return base


def assess_dual_post_ftd(
    nifty_history: list[dict],
    bank_history: list[dict],
    nifty_analysis: dict[str, Any],
    bank_analysis: dict[str, Any],
) -> dict[str, Any]:
    """Run post-FTD assessment for both indices."""
    return {
        "nifty": assess_post_ftd_health(nifty_history, nifty_analysis),
        "bank_nifty": assess_post_ftd_health(bank_history, bank_analysis),
    }
