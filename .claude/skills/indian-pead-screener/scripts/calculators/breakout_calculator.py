"""Stage detection and breakout strength (volume, spread proxy)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Optional


def _parse_d(s: str) -> date:
    return datetime.strptime(str(s)[:10], "%Y-%m-%d").date()


@dataclass
class StageResult:
    stage: str
    breakout_score: int
    details: dict[str, Any]


def detect_stage(
    current_price: float,
    first_red: Optional[dict[str, Any]],
    weeks_since_earnings: int,
) -> str:
    if weeks_since_earnings > 5:
        return "EXPIRED"
    if first_red is None:
        return "MONITORING"
    red_high = float(first_red["high"])
    if current_price > red_high:
        return "BREAKOUT"
    return "SIGNAL_READY"


def calculate_breakout_strength(
    stage: str,
    current_price: float,
    first_red: Optional[dict[str, Any]],
    daily_asc: list[dict],
    _weekly_dicts: list[dict],
) -> tuple[int, dict[str, Any]]:
    """
    0-100: volume participation vs recent average; spread proxy (TR%) on latest bar.
    Low scores when not yet broken out; partial credit near red high in SIGNAL_READY.
    """
    details: dict[str, Any] = {"stage": stage}
    if not daily_asc:
        return 0, details

    last = daily_asc[-1]
    close = float(last["close"])
    high = float(last["high"])
    low = float(last["low"])
    vol = int(last.get("volume", 0))
    spread_pct = (high - low) / close * 100.0 if close > 0 else 0.0
    details["latest_spread_pct"] = round(spread_pct, 3)

    recent = daily_asc[-20:] if len(daily_asc) >= 20 else daily_asc
    avg_vol = sum(int(b.get("volume", 0)) for b in recent) / max(1, len(recent))
    vol_ratio = (vol / avg_vol) if avg_vol > 0 else 1.0
    details["volume_vs_20d_avg"] = round(vol_ratio, 3)

    # Spread score: moderate intraday range ~1-4% often healthier than extreme chop
    if spread_pct <= 0.5:
        spread_score = 40
    elif spread_pct <= 3.0:
        spread_score = 70 + min(20, int((3.0 - spread_pct) * 5))
    elif spread_pct <= 8.0:
        spread_score = 55
    else:
        spread_score = 35

    vol_score = min(100, int(50 + min(50, (vol_ratio - 1.0) * 40)))

    if stage == "EXPIRED" or stage == "MONITORING":
        return min(35, int(vol_score * 0.4)), details

    if first_red is None:
        return int(vol_score * 0.35), details

    red_high = float(first_red["high"])
    proximity = current_price / red_high if red_high > 0 else 0.0
    details["proximity_to_red_high"] = round(proximity, 4)

    if stage == "SIGNAL_READY":
        near = max(0.0, min(1.0, (proximity - 0.92) / 0.08))
        proximity_score = int(25 + near * 35)
        raw = int(0.45 * vol_score + 0.35 * spread_score + 0.2 * proximity_score)
        return max(10, min(75, raw)), details

    # BREAKOUT
    raw = int(0.5 * vol_score + 0.5 * spread_score)
    if vol_ratio >= 1.2:
        raw = min(100, raw + 8)
    return max(45, min(100, raw)), details


def analyze(
    current_price: float,
    first_red: Optional[dict[str, Any]],
    weeks_since_earnings: int,
    daily_asc: list[dict],
    weekly_dicts: list[dict],
) -> StageResult:
    stage = detect_stage(current_price, first_red, weeks_since_earnings)
    score, det = calculate_breakout_strength(
        stage, current_price, first_red, daily_asc, weekly_dicts
    )
    det["weeks_since_earnings"] = weeks_since_earnings
    return StageResult(stage=stage, breakout_score=score, details=det)
