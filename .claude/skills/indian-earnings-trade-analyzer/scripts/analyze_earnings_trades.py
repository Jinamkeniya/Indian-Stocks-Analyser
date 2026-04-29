#!/usr/bin/env python3
"""
Post-earnings trade screener for NSE: five-factor composite + grades.

Examples:
  python analyze_earnings_trades.py --candidates-json earnings.json --output-dir reports/
  python analyze_earnings_trades.py --symbols RELIANCE,TCS --earnings-date 2026-03-15
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Shared NSE client: skills/_shared
_SKILLS_ROOT = Path(__file__).resolve().parent.parent.parent
_SHARED = _SKILLS_ROOT / "_shared"
if str(_SHARED) not in sys.path:
    sys.path.insert(0, str(_SHARED))

from nse_data_client import NSEDataClient  # noqa: E402

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from calculators import (  # noqa: E402
    gap_size_calculator,
    ma200_calculator,
    ma50_calculator,
    pre_earnings_trend_calculator,
    volume_trend_calculator,
)
import report_generator  # noqa: E402
import scorer  # noqa: E402


def _to_asc(bars: list[dict]) -> list[dict]:
    return sorted(bars, key=lambda x: str(x["date"])[:10])


def _earnings_date_from_row(row: dict) -> str | None:
    for key in ("earnings_date", "date"):
        v = row.get(key)
        if v:
            return str(v)[:10]
    return None


def _normalize_symbol(sym: str) -> str:
    return sym.replace(".NS", "").replace(".BO", "").strip().upper()


def load_candidates(args: argparse.Namespace) -> list[dict]:
    if args.candidates_json:
        p = Path(args.candidates_json)
        if not p.is_file():
            print(f"ERROR: JSON file not found: {p}", file=sys.stderr)
            sys.exit(1)
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            print("ERROR: candidates JSON must be a list of objects", file=sys.stderr)
            sys.exit(1)
        out = []
        for row in data:
            if not isinstance(row, dict):
                continue
            sym = row.get("symbol")
            ed = _earnings_date_from_row(row)
            if not sym or not ed:
                continue
            out.append(
                {
                    "symbol": _normalize_symbol(str(sym)),
                    "earnings_date": ed,
                    "marketCap": row.get("marketCap"),
                }
            )
        return out

    if args.symbols and args.earnings_date:
        syms = [_normalize_symbol(s) for s in args.symbols.split(",") if s.strip()]
        return [
            {"symbol": s, "earnings_date": args.earnings_date, "marketCap": None}
            for s in syms
        ]

    print(
        "ERROR: provide --candidates-json OR (--symbols and --earnings-date)",
        file=sys.stderr,
    )
    sys.exit(1)


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Score post-earnings NSE candidates (5-factor model)."
    )
    ap.add_argument("--candidates-json", help="Path to JSON list from fetch_earnings_india.py or manual")
    ap.add_argument("--symbols", help="Comma-separated NSE symbols")
    ap.add_argument("--earnings-date", help="YYYY-MM-DD (with --symbols)")
    ap.add_argument(
        "--output-dir",
        default="reports",
        help="Directory for JSON and markdown (default: reports/)",
    )
    ap.add_argument(
        "--min-market-cap",
        type=float,
        default=None,
        help="If set, drop candidates with marketCap below this (same units as input JSON)",
    )
    ap.add_argument(
        "--min-grade",
        default="C",
        choices=["A", "B", "C", "D"],
        help="Minimum grade to include in ranked output (default: C)",
    )
    ap.add_argument(
        "--apply-entry-filter",
        action="store_true",
        help="Exclude candidates whose latest close is below INR 100",
    )
    args = ap.parse_args()

    if args.symbols and not args.earnings_date:
        print("ERROR: --earnings-date required with --symbols", file=sys.stderr)
        sys.exit(1)
    if args.earnings_date and not args.symbols and not args.candidates_json:
        print("ERROR: --earnings-date requires --symbols", file=sys.stderr)
        sys.exit(1)

    candidates = load_candidates(args)
    if not candidates:
        print("ERROR: no valid candidates", file=sys.stderr)
        sys.exit(1)

    client = NSEDataClient()
    results: list[dict] = []
    filtered_out: list[dict] = []

    for cand in candidates:
        symbol = cand["symbol"]
        earnings_date = cand["earnings_date"]
        mc = cand.get("marketCap")

        if args.min_market_cap is not None:
            if mc is None:
                filtered_out.append(
                    {
                        "symbol": symbol,
                        "earnings_date": earnings_date,
                        "reason": "missing_market_cap_for_filter",
                    }
                )
                continue
            if float(mc) < args.min_market_cap:
                filtered_out.append(
                    {
                        "symbol": symbol,
                        "earnings_date": earnings_date,
                        "reason": "below_min_market_cap",
                    }
                )
                continue

        hist = client.get_historical_prices(symbol, days=250)
        if not hist:
            filtered_out.append(
                {
                    "symbol": symbol,
                    "earnings_date": earnings_date,
                    "reason": "no_ohlcv",
                }
            )
            continue

        asc = _to_asc(hist)
        last_close = float(asc[-1]["close"]) if asc else None

        ok_entry, entry_reason = scorer.apply_entry_filter(
            last_close, args.apply_entry_filter
        )
        if not ok_entry:
            filtered_out.append(
                {
                    "symbol": symbol,
                    "earnings_date": earnings_date,
                    "reason": f"entry_filter:{entry_reason}",
                }
            )
            continue

        g = gap_size_calculator.calculate(asc, earnings_date)
        pe = pre_earnings_trend_calculator.calculate(asc, earnings_date)
        vol = volume_trend_calculator.calculate(asc, earnings_date)
        m2 = ma200_calculator.calculate(asc, earnings_date)
        m5 = ma50_calculator.calculate(asc, earnings_date)

        if not all([g, pe, vol, m2, m5]):
            missing = [
                n
                for n, v in [
                    ("gap_size", g),
                    ("pre_earnings_trend", pe),
                    ("volume_trend", vol),
                    ("ma200", m2),
                    ("ma50", m5),
                ]
                if v is None
            ]
            filtered_out.append(
                {
                    "symbol": symbol,
                    "earnings_date": earnings_date,
                    "reason": f"insufficient_data:{','.join(missing)}",
                }
            )
            continue

        components = {
            "gap_size": int(g["score"]),
            "pre_earnings_trend": int(pe["score"]),
            "volume_trend": int(vol["score"]),
            "ma200": int(m2["score"]),
            "ma50": int(m5["score"]),
        }

        details = {
            "gap_size": g,
            "pre_earnings_trend": pe,
            "volume_trend": vol,
            "ma200": m2,
            "ma50": m5,
        }

        row = scorer.build_result(
            symbol,
            earnings_date,
            components,
            details,
            last_close_inr=last_close,
            market_cap=float(mc) if mc is not None else None,
        )

        if not scorer.grade_meets_min(row["grade"], args.min_grade):
            filtered_out.append(
                {
                    "symbol": symbol,
                    "earnings_date": earnings_date,
                    "reason": f"below_min_grade:{row['grade']}",
                }
            )
            continue

        results.append(row)

    out_dir = Path(args.output_dir)
    payload = report_generator.build_payload(
        results,
        filtered_out=filtered_out,
        options={
            "min_market_cap": args.min_market_cap,
            "min_grade": args.min_grade,
            "apply_entry_filter": args.apply_entry_filter,
        },
    )
    jp, mp = report_generator.write_reports(out_dir, payload)
    print(f"Wrote {jp}", file=sys.stderr)
    print(f"Wrote {mp}", file=sys.stderr)


if __name__ == "__main__":
    main()
