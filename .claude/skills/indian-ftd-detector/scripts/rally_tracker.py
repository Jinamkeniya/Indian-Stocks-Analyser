#!/usr/bin/env python3
"""O'Neil Follow-Through Day state machine for Indian indices (Nifty 50, Bank Nifty).

History bars must be chronological: oldest first. Each bar: date, open, high, low, close, volume.
"""

from __future__ import annotations

from typing import Any, Optional

# Thresholds (decimals)
MIN_CORRECTION_PCT = 0.03
MIN_DOWN_DAYS = 3
FTD_MIN_PCT = 0.0125  # 1.25%
FTD_STRONG_PCT = 0.015  # 1.5%
FTD_EXCELLENT_PCT = 0.02  # 2%
RALLY_ATTEMPT_DAYS = (1, 2, 3)
FTD_WINDOW_START_OFFSET = 4  # day 4 after swing low (same bar index math)
FTD_WINDOW_END_OFFSET = 10

STATES = (
    "NO_SIGNAL",
    "CORRECTION",
    "RALLY_ATTEMPT",
    "FTD_WINDOW",
    "FTD_CONFIRMED",
    "RALLY_FAILED",
    "FTD_INVALIDATED",
)


def _to_chrono(history: list[dict]) -> list[dict]:
    """NSE client returns newest-first; analysis uses oldest-first."""
    if not history:
        return []
    return sorted(history, key=lambda b: b["date"])


def _count_down_days(chrono: list[dict], start_i: int, end_i: int) -> int:
    """Count sessions where close < prior close, in (start_i, end_i] inclusive end."""
    n = 0
    for i in range(max(1, start_i + 1), end_i + 1):
        if chrono[i]["close"] < chrono[i - 1]["close"]:
            n += 1
    return n


def _ftd_tier(pct: float) -> str:
    if pct >= FTD_EXCELLENT_PCT:
        return "excellent"
    if pct >= FTD_STRONG_PCT:
        return "strong"
    if pct >= FTD_MIN_PCT:
        return "qualifying"
    return "none"


def _find_ftd_in_window(
    chrono: list[dict], low_idx: int, upto_idx: int
) -> Optional[dict[str, Any]]:
    """First qualifying FTD from day low+4 through low+10, not after upto_idx."""
    start = low_idx + FTD_WINDOW_START_OFFSET
    end = min(low_idx + FTD_WINDOW_END_OFFSET, upto_idx)
    for j in range(start, end + 1):
        if j < 1 or j >= len(chrono):
            continue
        prev_c = chrono[j - 1]["close"]
        if prev_c <= 0:
            continue
        pct = (chrono[j]["close"] - prev_c) / prev_c
        vol = chrono[j]["volume"]
        prev_vol = chrono[j - 1]["volume"]
        if pct >= FTD_MIN_PCT and vol > prev_vol:
            return {
                "bar_index": j,
                "date": chrono[j]["date"],
                "close": chrono[j]["close"],
                "low": chrono[j]["low"],
                "high": chrono[j]["high"],
                "volume": vol,
                "pct_change": round(pct * 100, 4),
                "tier": _ftd_tier(pct),
            }
    return None


def _check_invalidation(chrono: list[dict], ftd: dict[str, Any]) -> bool:
    """True if any session after FTD closes below FTD day's low."""
    j = ftd["bar_index"]
    ftd_low = ftd["low"]
    for k in range(j + 1, len(chrono)):
        if chrono[k]["close"] < ftd_low:
            return True
    return False


def analyze_single_index(
    history: list[dict],
    symbol: str = "INDEX",
) -> dict[str, Any]:
    """Return state dict for one index from OHLCV history (any sort order)."""
    chrono = _to_chrono(history)
    n = len(chrono)
    out: dict[str, Any] = {
        "symbol": symbol,
        "state": "NO_SIGNAL",
        "swing_high_date": None,
        "swing_high_close": None,
        "swing_low_date": None,
        "swing_low_close": None,
        "decline_pct": None,
        "down_days_in_decline": None,
        "days_since_swing_low": None,
        "ftd": None,
        "notes": [],
    }

    if n < 25:
        out["notes"].append("Insufficient history for FTD cycle detection.")
        return out

    recent_start = max(0, n - 45)
    recent_low_idx = min(range(recent_start, n), key=lambda i: chrono[i]["low"])

    if recent_low_idx == 0:
        out["notes"].append("Swing low at series start; no prior high.")
        return out

    high_idx = max(range(0, recent_low_idx), key=lambda i: chrono[i]["close"])
    high_close = chrono[high_idx]["close"]
    low_close = chrono[recent_low_idx]["close"]
    low_bar_low = chrono[recent_low_idx]["low"]

    if high_close <= 0:
        return out

    decline_pct = (high_close - min(low_close, low_bar_low)) / high_close
    down_days = _count_down_days(chrono, high_idx, recent_low_idx)

    out["swing_high_date"] = chrono[high_idx]["date"]
    out["swing_high_close"] = round(high_close, 2)
    out["swing_low_date"] = chrono[recent_low_idx]["date"]
    out["swing_low_close"] = round(low_close, 2)
    out["decline_pct"] = round(decline_pct * 100, 4)
    out["down_days_in_decline"] = down_days

    last_close = chrono[-1]["close"]
    days_since_low = (n - 1) - recent_low_idx
    out["days_since_swing_low"] = days_since_low

    correction_ok = decline_pct >= MIN_CORRECTION_PCT and down_days >= MIN_DOWN_DAYS

    if not correction_ok:
        out["state"] = "NO_SIGNAL"
        out["notes"].append(
            "No qualifying correction (need >=3% drawdown and 3+ down days from swing high to low)."
        )
        return out

    ftd = _find_ftd_in_window(chrono, recent_low_idx, n - 1)
    out["ftd"] = ftd

    if ftd is not None:
        if _check_invalidation(chrono, ftd):
            out["state"] = "FTD_INVALIDATED"
            out["notes"].append("Close fell below FTD session low after the FTD.")
            return out
        out["state"] = "FTD_CONFIRMED"
        out["notes"].append(
            f"FTD on {ftd['date']}: +{ftd['pct_change']}% with rising volume ({ftd['tier']} tier)."
        )
        return out

    if days_since_low in RALLY_ATTEMPT_DAYS:
        out["state"] = "RALLY_ATTEMPT"
        out["notes"].append(
            f"Rally attempt: day {days_since_low} from swing low (days 1–3)."
        )
        return out

    if FTD_WINDOW_START_OFFSET <= days_since_low <= FTD_WINDOW_END_OFFSET:
        out["state"] = "FTD_WINDOW"
        out["notes"].append(
            f"FTD window active: day {days_since_low} from swing low (days 4–10); no qualifying FTD yet."
        )
        return out

    if days_since_low == 0:
        out["state"] = "CORRECTION"
        out["notes"].append("Session coincides with swing low; correction may be completing.")
        return out

    if days_since_low > FTD_WINDOW_END_OFFSET:
        out["state"] = "RALLY_FAILED"
        out["notes"].append(
            "More than 10 sessions past swing low without a qualifying FTD in the window."
        )
        return out

    out["state"] = "CORRECTION"
    out["notes"].append("Decline qualified; positioning before rally attempt window.")
    return out


def get_market_state(
    nifty_history: list[dict],
    banknifty_history: list[dict],
    nifty_symbol: str = "NIFTY 50",
    bank_symbol: str = "NIFTY BANK",
) -> dict[str, Any]:
    """Merge Nifty 50 and Bank Nifty single-index analyses; set dual_confirmation."""
    nifty = analyze_single_index(nifty_history, nifty_symbol)
    bank = analyze_single_index(banknifty_history, bank_symbol)

    dual = (
        nifty["state"] == "FTD_CONFIRMED"
        and bank["state"] == "FTD_CONFIRMED"
    )

    headline = "mixed"
    if dual:
        headline = "dual_ftd_confirmed"
    elif nifty["state"] == "FTD_CONFIRMED" or bank["state"] == "FTD_CONFIRMED":
        headline = "single_index_ftd"
    elif nifty["state"] == "FTD_INVALIDATED" or bank["state"] == "FTD_INVALIDATED":
        headline = "ftd_invalidated"
    elif nifty["state"] == "RALLY_FAILED" and bank["state"] == "RALLY_FAILED":
        headline = "both_rally_failed"
    elif nifty["state"] in ("FTD_WINDOW", "RALLY_ATTEMPT") or bank["state"] in (
        "FTD_WINDOW",
        "RALLY_ATTEMPT",
    ):
        headline = "rally_or_ftd_window_active"

    return {
        "nifty": nifty,
        "bank_nifty": bank,
        "dual_confirmation": dual,
        "headline_regime": headline,
    }
