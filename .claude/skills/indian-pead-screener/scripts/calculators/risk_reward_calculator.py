"""Entry = red high, stop = red low, target = entry + 2R. Score R:R setup quality."""

from __future__ import annotations

from typing import Any, Optional


def calculate(
    first_red: Optional[dict[str, Any]],
    current_price: float,
) -> tuple[int, dict[str, Any]]:
    """
    Reward/Risk = 2.0 by construction (target = entry + 2R).
    Score emphasizes stop tightness as % of entry (practical for NSE cash).
    """
    if first_red is None:
        return 0, {"error": "no_first_red", "reward_risk_ratio": None}

    entry = float(first_red["high"])
    stop = float(first_red["low"])
    risk = entry - stop
    if risk <= 0 or entry <= 0:
        return 0, {"error": "invalid_red_range", "entry": entry, "stop": stop}

    target = entry + 2.0 * risk
    risk_pct = risk / entry * 100.0
    reward_risk = 2.0

    # Sweet spot ~3%–10% risk to entry; penalize very wide or micro stops
    if risk_pct < 1.5:
        tight_score = 35
    elif risk_pct < 3.0:
        tight_score = 55
    elif risk_pct <= 8.0:
        tight_score = 90
    elif risk_pct <= 14.0:
        tight_score = 70
    else:
        tight_score = 45

    rr_score = 85  # fixed 2R target is standard; small bonus if structure clean
    composite = int(0.65 * tight_score + 0.35 * rr_score)

    details: dict[str, Any] = {
        "entry_inr": round(entry, 4),
        "stop_inr": round(stop, 4),
        "target_inr": round(target, 4),
        "risk_per_share_inr": round(risk, 4),
        "reward_per_share_inr": round(2.0 * risk, 4),
        "reward_risk_ratio": reward_risk,
        "risk_pct_of_entry": round(risk_pct, 3),
        "current_price_inr": round(current_price, 4),
    }
    return max(0, min(100, composite)), details
