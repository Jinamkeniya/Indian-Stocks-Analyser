"""Aggregate daily OHLCV into ISO weekly candles (Monday week start).

Earnings week includes only sessions on or after earnings_date (post-earnings
slice). Detect red candles (close < open). Identify first red after earnings.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Optional


def _parse_d(s: str) -> date:
    return datetime.strptime(str(s)[:10], "%Y-%m-%d").date()


def monday_of_iso_week(d: date) -> date:
    """Week starts Monday (aligned with ISO week grouping)."""
    return d - timedelta(days=d.weekday())


def iso_week_key(d: date) -> tuple[int, int]:
    y, w, _ = d.isocalendar()
    return (y, w)


@dataclass
class WeeklyBar:
    week_start: date
    iso_year: int
    iso_week: int
    open: float
    high: float
    low: float
    close: float
    volume: int
    is_earnings_week: bool
    post_earnings_only: bool
    days_included: int
    first_date: str
    last_date: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "week_start": self.week_start.isoformat(),
            "iso_year": self.iso_year,
            "iso_week": self.iso_week,
            "open": round(self.open, 4),
            "high": round(self.high, 4),
            "low": round(self.low, 4),
            "close": round(self.close, 4),
            "volume": self.volume,
            "is_earnings_week": self.is_earnings_week,
            "post_earnings_only": self.post_earnings_only,
            "days_included": self.days_included,
            "first_date": self.first_date,
            "last_date": self.last_date,
            "is_red": self.close < self.open,
            "body_pct": self.body_pct(),
            "range_pct": self._range_pct(),
        }

    def body_pct(self) -> float:
        rng = self.high - self.low
        if rng <= 0:
            return 0.0
        return round(abs(self.close - self.open) / rng * 100.0, 2)

    def _range_pct(self) -> float:
        if self.close <= 0:
            return 0.0
        return round((self.high - self.low) / self.close * 100.0, 2)


def aggregate_weekly(
    daily_asc: list[dict],
    earnings_date: str,
) -> tuple[list[dict], dict[str, Any], Optional[WeeklyBar]]:
    """
    daily_asc: bars sorted oldest -> newest, keys date, open, high, low, close, volume.
    Returns (weekly dicts oldest->newest, meta, first_red WeeklyBar or None).
    """
    if not daily_asc:
        return [], {"error": "no_daily_bars"}, None

    ed = _parse_d(earnings_date)
    ed_mon = monday_of_iso_week(ed)

    by_week: dict[tuple[int, int], list[dict]] = {}
    for bar in daily_asc:
        d = _parse_d(str(bar["date"]))
        key = iso_week_key(d)
        by_week.setdefault(key, []).append(bar)

    meta: dict[str, Any] = {"earnings_date": earnings_date[:10], "earnings_week_start": ed_mon.isoformat()}

    weekly_objs: list[WeeklyBar] = []
    for key in sorted(by_week.keys()):
        y, w = key
        week_start = date.fromisocalendar(y, w, 1)
        bars = sorted(by_week[key], key=lambda b: str(b["date"]))
        is_ew = week_start == ed_mon
        if is_ew:
            bars = [b for b in bars if _parse_d(str(b["date"])) >= ed]
            post_only = True
        else:
            post_only = False

        if not bars:
            continue

        o = float(bars[0]["open"])
        h = max(float(b["high"]) for b in bars)
        l = min(float(b["low"]) for b in bars)
        c = float(bars[-1]["close"])
        v = sum(int(b.get("volume", 0)) for b in bars)

        weekly_objs.append(
            WeeklyBar(
                week_start=week_start,
                iso_year=y,
                iso_week=w,
                open=o,
                high=h,
                low=l,
                close=c,
                volume=v,
                is_earnings_week=is_ew,
                post_earnings_only=post_only,
                days_included=len(bars),
                first_date=str(bars[0]["date"])[:10],
                last_date=str(bars[-1]["date"])[:10],
            )
        )

    out = [w.to_dict() for w in weekly_objs]
    first_red_wb = find_first_red_week_after_earnings(weekly_objs, ed_mon)
    meta["first_red_week_start"] = (
        first_red_wb.week_start.isoformat() if first_red_wb else None
    )
    meta["weekly_count"] = len(out)
    return out, meta, first_red_wb


def find_first_red_week_after_earnings(
    weekly_objs: list[WeeklyBar],
    earnings_week_monday: date,
) -> Optional[WeeklyBar]:
    """First bearish weekly candle in post-earnings sequence (earnings week onward)."""
    for wb in weekly_objs:
        if wb.week_start < earnings_week_monday:
            continue
        if wb.close < wb.open:
            return wb
    return None


def weeks_since_earnings(earnings_date: str, as_of: date) -> int:
    """Whole weeks between earnings Monday and as_of Monday (0 = same week)."""
    ed = _parse_d(earnings_date)
    e_mon = monday_of_iso_week(ed)
    a_mon = monday_of_iso_week(as_of)
    return max(0, (a_mon - e_mon).days // 7)


def compute_setup_quality(
    stage: str,
    weeks_elapsed: int,
    first_red: Optional[WeeklyBar],
) -> tuple[int, dict[str, Any]]:
    """
    0-100: pattern clarity, stage, time decay (expiry pressure).
    """
    detail: dict[str, Any] = {"stage": stage, "weeks_since_earnings": weeks_elapsed}
    if stage == "EXPIRED":
        return 0, detail
    if first_red is None:
        base = 55
        detail["note"] = "awaiting_red_week"
        if weeks_elapsed >= 4:
            base -= 15
        return max(15, min(100, base)), detail

    body_pct = first_red.body_pct()
    red_quality = min(100, 40 + int(body_pct))
    detail["first_red_body_pct"] = body_pct

    if stage == "BREAKOUT":
        score = min(100, 85 + min(15, red_quality // 10))
        detail["note"] = "breakout_confirmed"
        return score, detail
    if stage == "SIGNAL_READY":
        score = min(100, 70 + min(20, red_quality // 5))
        if weeks_elapsed >= 4:
            score -= 10
        detail["note"] = "red_pullback_defined"
        return max(40, score), detail
    # MONITORING with red should not happen if logic consistent; if first_red exists we're SIGNAL or BREAKOUT
    return 50, detail
