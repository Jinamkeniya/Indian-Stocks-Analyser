"""India VIX, NSE put/call ratio, FII net flow — additive 0–100 topping-risk tilt."""

from __future__ import annotations


def _fii_latest_net(fii_payload: dict | None) -> float | None:
    if not fii_payload:
        return None
    rows = fii_payload.get("data") or fii_payload
    if not isinstance(rows, list) or not rows:
        return None
    # NSE often returns list of categories per date; find FII/FPI net
    for row in rows:
        if not isinstance(row, dict):
            continue
        cat = str(row.get("category", "")).upper()
        if "FII" in cat or "FPI" in cat:
            for key in ("netValue", "fiiNet", "net", "fii_net"):
                if key in row and row[key] is not None:
                    try:
                        return float(row[key])
                    except (TypeError, ValueError):
                        pass
            # buy/sell in crores
            try:
                buy = float(row.get("buyValue") or row.get("buy") or 0)
                sell = float(row.get("sellValue") or row.get("sell") or 0)
                if buy or sell:
                    return buy - sell
            except (TypeError, ValueError):
                pass
    return None


def analyze_sentiment(
    india_vix: float | None,
    put_call_ratio: float | None,
    fii_dii_json: dict | None,
) -> dict:
    """
    Additive sub-scores (capped total 0–100). Higher = more risk-off / late-cycle fear
    or complacency extremes that often precede volatility.
    """
    parts: dict[str, float] = {}
    total = 0.0

    if india_vix is not None:
        if india_vix >= 25:
            parts["vix"] = 35.0
        elif india_vix >= 20:
            parts["vix"] = 20.0
        elif india_vix >= 16:
            parts["vix"] = 8.0
        else:
            parts["vix"] = 0.0
        total += parts["vix"]

    if put_call_ratio is not None:
        if put_call_ratio < 0.7:
            parts["put_call"] = 25.0
        elif put_call_ratio > 1.2:
            parts["put_call"] = 20.0
        else:
            parts["put_call"] = 5.0
        total += parts["put_call"]

    fii_net = _fii_latest_net(fii_dii_json)
    if fii_net is not None:
        if fii_net < -500.0:
            parts["fii_selling"] = 30.0
        elif fii_net < 0:
            parts["fii_selling"] = 15.0
        else:
            parts["fii_selling"] = 0.0
        total += parts["fii_selling"]

    if not parts:
        total = 20.0

    return {
        "india_vix": india_vix,
        "nse_put_call_ratio": put_call_ratio,
        "fii_net_estimate": fii_net,
        "components": {k: round(v, 1) for k, v in parts.items()},
        "score": round(min(100.0, total), 1),
    }
