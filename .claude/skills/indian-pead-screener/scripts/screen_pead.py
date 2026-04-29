#!/usr/bin/env python3
"""
PEAD weekly screener for NSE: stages, liquidity, composite score.

Examples:
  python screen_pead.py --candidates-json reports/earnings_trade_analysis_*.json --output-dir reports/
  python screen_pead.py --symbols RELIANCE,TCS --earnings-date 2026-03-15 --output-dir reports/
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

_SKILLS_ROOT = Path(__file__).resolve().parent.parent.parent
_SHARED = _SKILLS_ROOT / "_shared"
if str(_SHARED) not in sys.path:
    sys.path.insert(0, str(_SHARED))

from nse_data_client import NSEDataClient  # noqa: E402

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from calculators import (  # noqa: E402
    breakout_calculator,
    liquidity_calculator,
    risk_reward_calculator,
    weekly_candle_calculator,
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


def _parse_json_list(data: object) -> list:
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        if "candidates_ranked" in data:
            return data["candidates_ranked"]
        if "candidates" in data:
            return data["candidates"]
    return []


def load_candidates(args: argparse.Namespace) -> list[dict]:
    if args.candidates_json:
        p = Path(args.candidates_json)
        if not p.is_file():
            print(f"ERROR: JSON file not found: {p}", file=sys.stderr)
            sys.exit(1)
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        raw = _parse_json_list(data)
        if not isinstance(raw, list):
            print("ERROR: candidates JSON must be a list or analyzer envelope", file=sys.stderr)
            sys.exit(1)
        out = []
        for row in raw:
            if not isinstance(row, dict):
                continue
            sym = row.get("symbol")
            ed = _earnings_date_from_row(row)
            if not sym or not ed:
                continue
            gr = row.get("grade")
            if gr is not None:
                gr = str(gr).strip().upper()
            out.append(
                {
                    "symbol": _normalize_symbol(str(sym)),
                    "earnings_date": ed,
                    "grade": gr,
                }
            )
        return out

    if args.symbols and args.earnings_date:
        syms = [_normalize_symbol(s) for s in args.symbols.split(",") if s.strip()]
        return [
            {
                "symbol": s,
                "earnings_date": args.earnings_date[:10],
                "grade": None,
            }
            for s in syms
        ]

    print(
        "ERROR: provide --candidates-json OR (--symbols and --earnings-date)",
        file=sys.stderr,
    )
    sys.exit(1)


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Screen NSE names for weekly PEAD (post-earnings drift) setups."
    )
    ap.add_argument(
        "--candidates-json",
        help="JSON list or indian-earnings-trade-analyzer output",
    )
    ap.add_argument("--symbols", help="Comma-separated NSE symbols")
    ap.add_argument("--earnings-date", help="YYYY-MM-DD (with --symbols)")
    ap.add_argument(
        "--output-dir",
        default="reports",
        help="Directory for JSON and markdown (default: reports/)",
    )
    ap.add_argument(
        "--min-grade",
        default="B",
        choices=["A", "B", "C", "D"],
        help="Minimum analyzer grade when grade is present (default: B)",
    )
    ap.add_argument(
        "--days",
        type=int,
        default=90,
        help="Lookback days for OHLCV (default: 90)",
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
        grade = cand.get("grade")

        if grade and not scorer.grade_meets_min(grade, args.min_grade):
            filtered_out.append(
                {
                    "symbol": symbol,
                    "earnings_date": earnings_date,
                    "reason": f"below_min_grade:{grade}",
                }
            )
            continue

        hist = client.get_historical_prices(symbol, days=args.days)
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
        last = asc[-1]
        current_price = float(last["close"])
        as_of = datetime.strptime(str(last["date"])[:10], "%Y-%m-%d").date()

        weeks_elapsed = weekly_candle_calculator.weeks_since_earnings(
            earnings_date, as_of
        )

        weekly_dicts, wmeta, first_red_wb = weekly_candle_calculator.aggregate_weekly(
            asc, earnings_date
        )
        if wmeta.get("error"):
            filtered_out.append(
                {
                    "symbol": symbol,
                    "earnings_date": earnings_date,
                    "reason": wmeta.get("error", "weekly_agg_failed"),
                }
            )
            continue

        first_red_dict = first_red_wb.to_dict() if first_red_wb else None

        stage_res = breakout_calculator.analyze(
            current_price,
            first_red_dict,
            weeks_elapsed,
            asc,
            weekly_dicts,
        )
        stage = stage_res.stage

        setup_score, setup_detail = weekly_candle_calculator.compute_setup_quality(
            stage, weeks_elapsed, first_red_wb
        )

        liq_score, liq_detail, liq_ok = liquidity_calculator.calculate(
            asc, current_price
        )
        if not liq_ok:
            filtered_out.append(
                {
                    "symbol": symbol,
                    "earnings_date": earnings_date,
                    "reason": "liquidity_filter_failed",
                    "liquidity": liq_detail,
                }
            )
            continue

        rr_score, rr_detail = risk_reward_calculator.calculate(
            first_red_dict, current_price
        )

        components = {
            "setup_quality": int(setup_score),
            "breakout_strength": int(stage_res.breakout_score),
            "liquidity": int(liq_score),
            "risk_reward": int(rr_score),
        }

        merged_details = {
            "weekly_meta": wmeta,
            "setup": setup_detail,
            "breakout": stage_res.details,
        }

        row = scorer.build_result(
            symbol,
            earnings_date,
            stage=stage,
            weeks_since_earnings=weeks_elapsed,
            components=components,
            details=merged_details,
            weekly_candles=weekly_dicts,
            first_red=first_red_dict,
            liquidity_details=liq_detail,
            risk_reward_details=rr_detail,
            source_grade=grade,
        )
        results.append(row)

    out_dir = Path(args.output_dir)
    payload = report_generator.build_payload(
        results,
        filtered_out=filtered_out,
        options={
            "min_grade": args.min_grade,
            "days": args.days,
        },
    )
    jp, mp = report_generator.write_reports(out_dir, payload)
    print(f"Wrote {jp}", file=sys.stderr)
    print(f"Wrote {mp}", file=sys.stderr)


if __name__ == "__main__":
    main()
