"""ADV (INR), average volume, price vs Indian liquidity thresholds."""

from __future__ import annotations

from typing import Any

# Thresholds (INR / shares)
MIN_ADV_INR = 10_00_00_000  # ₹10 Cr
MIN_AVG_VOLUME = 200_000  # 2L shares
MIN_PRICE_INR = 100.0


def calculate(
    daily_asc: list[dict],
    current_price: float,
    *,
    lookback: int = 20,
) -> tuple[int, dict[str, Any], bool]:
    """
    Returns (score 0-100, details, passes_all_filters).
    ADV = average daily close * volume over lookback (or all if shorter).
    """
    if not daily_asc or current_price <= 0:
        return 0, {"error": "no_data"}, False

    tail = daily_asc[-lookback:] if len(daily_asc) >= lookback else daily_asc
    values: list[float] = []
    vols: list[int] = []
    for b in tail:
        c = float(b["close"])
        v = int(b.get("volume", 0))
        values.append(c * v)
        vols.append(v)

    adv = sum(values) / len(values) if values else 0.0
    avg_vol = sum(vols) / len(vols) if vols else 0.0

    passes_adv = adv >= MIN_ADV_INR
    passes_vol = avg_vol >= MIN_AVG_VOLUME
    passes_px = current_price >= MIN_PRICE_INR
    passes = passes_adv and passes_vol and passes_px

    # Component scores
    adv_ratio = adv / MIN_ADV_INR if MIN_ADV_INR > 0 else 0.0
    vol_ratio = avg_vol / MIN_AVG_VOLUME if MIN_AVG_VOLUME > 0 else 0.0
    px_ratio = current_price / MIN_PRICE_INR if MIN_PRICE_INR > 0 else 0.0

    adv_score = min(100, int(50 + min(50, (adv_ratio - 1.0) * 25)))
    if adv_ratio < 1.0:
        adv_score = int(max(0, min(49, adv_ratio * 49)))

    vol_score = min(100, int(50 + min(50, (vol_ratio - 1.0) * 20)))
    if vol_ratio < 1.0:
        vol_score = int(max(0, min(49, vol_ratio * 49)))

    px_score = min(100, int(40 + min(60, (px_ratio - 1.0) * 30)))
    if px_ratio < 1.0:
        px_score = int(max(0, min(39, px_ratio * 39)))

    composite = int(0.4 * adv_score + 0.35 * vol_score + 0.25 * px_score)

    details: dict[str, Any] = {
        "adv_inr": round(adv, 2),
        "avg_volume_shares": round(avg_vol, 2),
        "current_price_inr": round(current_price, 4),
        "thresholds": {
            "min_adv_inr": MIN_ADV_INR,
            "min_avg_volume": MIN_AVG_VOLUME,
            "min_price_inr": MIN_PRICE_INR,
        },
        "passes_adv": passes_adv,
        "passes_volume": passes_vol,
        "passes_price": passes_px,
        "passes_all": passes,
        "component_scores": {
            "adv": adv_score,
            "volume": vol_score,
            "price": px_score,
        },
        "lookback_days": len(tail),
    }
    return composite, details, passes
