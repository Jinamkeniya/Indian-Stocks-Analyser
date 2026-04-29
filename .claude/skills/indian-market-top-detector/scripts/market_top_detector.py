#!/usr/bin/env python3
"""CLI: fetch NSE data, run market-top calculators, score, write JSON + Markdown reports."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILLS_ROOT = SCRIPT_DIR.parent.parent
SHARED_DIR = SKILLS_ROOT / "_shared"
sys.path.insert(0, str(SHARED_DIR))
sys.path.insert(0, str(SCRIPT_DIR))

from nse_data_client import NSEDataClient  # noqa: E402

from calculators.breadth_calculator import analyze_breadth_divergence  # noqa: E402
from calculators.defensive_rotation_calculator import analyze_defensive_rotation  # noqa: E402
from calculators.distribution_day_calculator import analyze_distribution_days  # noqa: E402
from calculators.index_technical_calculator import analyze_index_technicals  # noqa: E402
from calculators.leading_stock_calculator import analyze_leading_sectors  # noqa: E402
from calculators.sentiment_calculator import analyze_sentiment  # noqa: E402
from report_generator import write_reports  # noqa: E402
from scorer import build_scorer_output  # noqa: E402

NIFTY_50 = "NIFTY 50"
NIFTY_BANK = "NIFTY BANK"
SECTOR_SYMBOLS = (
    "NIFTY FMCG",
    "NIFTY PHARMA",
    "NIFTY HEALTHCARE",
    "NIFTY BANK",
    "NIFTY IT",
    "NIFTY AUTO",
)


def _period_high_low(records: list[dict] | None) -> tuple[float | None, float | None]:
    if not records:
        return None, None
    highs = [float(d["high"]) for d in records]
    lows = [float(d["low"]) for d in records]
    return max(highs), min(lows)


def _latest_close(records: list[dict] | None) -> float | None:
    if not records:
        return None
    latest = max(records, key=lambda r: r["date"])
    return float(latest["close"])


def run_detection(
    client: NSEDataClient,
    history_days: int,
    breadth_200dma_pct: float | None,
) -> dict:
    nifty = client.get_historical_prices(NIFTY_50, days=history_days)
    bank = client.get_historical_prices(NIFTY_BANK, days=history_days)

    sector_hist: dict[str, list[dict]] = {}
    for sym in SECTOR_SYMBOLS:
        sector_hist[sym] = client.get_historical_prices(sym, days=history_days) or []

    ph, _ = _period_high_low(nifty)
    nifty_close = _latest_close(nifty)

    distribution = analyze_distribution_days(nifty, bank)
    breadth = analyze_breadth_divergence(nifty_close, ph, breadth_200dma_pct)
    defensive = analyze_defensive_rotation(sector_hist)
    technicals = analyze_index_technicals(nifty, bank)
    leaders = analyze_leading_sectors(sector_hist)

    vix = client.get_india_vix()
    pcr = client.get_nse_put_call_ratio()
    fii = client.get_fii_dii_data()
    sentiment = analyze_sentiment(vix, pcr, fii)

    components = {
        "distribution_days": distribution,
        "leading_stocks": leaders,
        "defensive_rotation": defensive,
        "breadth": breadth,
        "index_technical": technicals,
        "sentiment": sentiment,
    }
    scorer = build_scorer_output(components)

    return {
        "meta": {
            "nifty_50_history_sessions": len(nifty or []),
            "bank_nifty_history_sessions": len(bank or []),
            "history_days_requested": history_days,
            "currency": "INR",
            "timezone": "Asia/Kolkata",
            "api_stats": client.get_api_stats(),
        },
        "inputs": {
            "india_vix": vix,
            "nse_put_call_ratio": pcr,
            "breadth_200dma_pct_override": breadth_200dma_pct,
        },
        "components": components,
        "scorer": scorer,
    }


def _default_output_dir() -> Path:
    p = Path(__file__).resolve()
    for d in [p.parent, *p.parents]:
        if (d / "CLAUDE.md").exists():
            return d / "reports"
    return Path.cwd() / "reports"


def main() -> int:
    default_out = _default_output_dir()

    p = argparse.ArgumentParser(description="Indian market top-risk detector (Nifty 50 / Bank Nifty).")
    p.add_argument(
        "--output-dir",
        type=Path,
        default=default_out,
        help="Directory for JSON and Markdown output (default: <repo>/reports/)",
    )
    p.add_argument(
        "--history-days",
        type=int,
        default=80,
        help="Trading days of OHLCV to fetch per symbol (default: 80). Use 220+ for 200-SMA fidelity.",
    )
    p.add_argument(
        "--breadth-200dma-pct",
        type=float,
        default=None,
        help="Optional Nifty 200-DMA breadth %% (e.g. from external breadth data). Improves divergence score.",
    )
    args = p.parse_args()

    client = NSEDataClient()
    payload = run_detection(client, args.history_days, args.breadth_200dma_pct)
    if payload["meta"]["nifty_50_history_sessions"] == 0:
        print(
            "WARNING: No Nifty 50 OHLCV returned; install/configure openchart or yfinance.",
            file=sys.stderr,
        )
    if payload["meta"]["bank_nifty_history_sessions"] == 0:
        print(
            "WARNING: No Bank Nifty OHLCV returned; install/configure openchart or yfinance.",
            file=sys.stderr,
        )
    json_path, md_path = write_reports(args.output_dir, payload)
    print(f"Wrote {json_path}", file=sys.stderr)
    print(f"Wrote {md_path}", file=sys.stderr)
    print(f"Composite: {payload['scorer']['composite_score']} ({payload['scorer']['risk_zone']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
