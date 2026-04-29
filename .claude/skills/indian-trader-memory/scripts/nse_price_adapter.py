"""NSE price adapter for MAE/MFE computation.

Uses NSEDataClient (openchart primary, yfinance fallback).
"""
from __future__ import annotations

import sys
from datetime import date, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT / ".claude" / "skills" / "_shared"))

try:
    from nse_data_client import NSEDataClient
except Exception as e:
    NSEDataClient = None  # type: ignore
    _IMPORT_ERR = e
else:
    _IMPORT_ERR = None


def _to_date(iso_or_date: str) -> date:
    if "T" in iso_or_date:
        return datetime.fromisoformat(iso_or_date.replace("Z", "+00:00")).date()
    return date.fromisoformat(iso_or_date)


def compute_mae_mfe(symbol: str, entry_price: float, entry_date: str,
                    exit_date: str) -> dict:
    """Return dict with mae_pct, mfe_pct, source. None on failure."""
    if NSEDataClient is None:
        return {"mae_pct": None, "mfe_pct": None, "source": f"import_error: {_IMPORT_ERR}"}
    try:
        start = _to_date(entry_date)
        end = _to_date(exit_date)
        days = max(1, (end - start).days) + 10
    except (ValueError, TypeError) as e:
        return {"mae_pct": None, "mfe_pct": None, "source": f"bad_dates: {e}"}

    client = NSEDataClient()
    rows = client.get_historical_prices(symbol, days=max(days, 30))
    if not rows:
        return {"mae_pct": None, "mfe_pct": None, "source": "no_data"}

    filtered = []
    for r in rows:
        try:
            d = _to_date(r["date"]) if isinstance(r["date"], str) else r["date"]
        except (ValueError, KeyError):
            continue
        if start <= d <= end:
            filtered.append(r)
    if not filtered:
        return {"mae_pct": None, "mfe_pct": None, "source": "no_bars_in_range"}

    lows = [float(r.get("low", r.get("close", 0))) for r in filtered]
    highs = [float(r.get("high", r.get("close", 0))) for r in filtered]
    lowest = min(lows) if lows else None
    highest = max(highs) if highs else None
    if not lowest or not highest or entry_price <= 0:
        return {"mae_pct": None, "mfe_pct": None, "source": "invalid_values"}

    mae_pct = (lowest - entry_price) / entry_price * 100
    mfe_pct = (highest - entry_price) / entry_price * 100
    return {
        "mae_pct": round(mae_pct, 2),
        "mfe_pct": round(mfe_pct, 2),
        "source": "NSEDataClient",
    }
