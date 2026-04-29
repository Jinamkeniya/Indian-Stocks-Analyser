#!/usr/bin/env python3
"""Seed `portfolios/buy_dates.json` from existing CSV holdings.

Kite Connect's `holdings()` API does NOT return purchase dates — only the
weighted-average price. To preserve STCG/LTCG accuracy after migrating to
Kite-as-source-of-truth, the kite_client merges live holdings with a small
overlay file:

    portfolios/buy_dates.json    {"SYMBOL": "YYYY-MM-DD", ...}

This script bootstraps that overlay from the buy_date column in either
`portfolios/my_holdings.csv` (preferred — has all rows) or
`portfolios/my_holdings_pm.csv`.

Re-run this script whenever you add a new position whose first buy date
matters for tax classification.

Usage:
    python3 scripts/seed_buy_dates_from_csv.py
    python3 scripts/seed_buy_dates_from_csv.py --csv portfolios/my_holdings.csv
    python3 scripts/seed_buy_dates_from_csv.py --merge   # keep existing entries
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV_CANDIDATES = [
    REPO_ROOT / "portfolios" / "my_holdings.csv",
    REPO_ROOT / "portfolios" / "my_holdings_pm.csv",
]
OVERLAY_PATH = REPO_ROOT / "portfolios" / "buy_dates.json"


def find_default_csv() -> Path | None:
    for c in DEFAULT_CSV_CANDIDATES:
        if c.is_file():
            return c
    return None


def load_buy_dates(csv_path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    skipped = 0
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            sym = (r.get("symbol") or r.get("Symbol") or "").strip().upper()
            if not sym:
                continue
            buy = (r.get("buy_date") or r.get("BuyDate") or "").strip()
            if not buy:
                skipped += 1
                continue
            out[sym] = buy
    if skipped:
        print(f"  Note: skipped {skipped} rows without buy_date", file=sys.stderr)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Seed portfolios/buy_dates.json from a holdings CSV."
    )
    parser.add_argument(
        "--csv",
        default=None,
        help="CSV path. Defaults to my_holdings.csv (full schema) "
             "or my_holdings_pm.csv at the repo root.",
    )
    parser.add_argument(
        "--out",
        default=str(OVERLAY_PATH),
        help=f"Output overlay JSON path (default: {OVERLAY_PATH}).",
    )
    parser.add_argument(
        "--merge",
        action="store_true",
        help="Merge with existing overlay file (CSV values overwrite same-symbol).",
    )
    args = parser.parse_args()

    csv_path = Path(args.csv).expanduser().resolve() if args.csv else find_default_csv()
    if csv_path is None:
        print(
            f"ERROR: no CSV found. Tried: {[str(p) for p in DEFAULT_CSV_CANDIDATES]}",
            file=sys.stderr,
        )
        return 1
    if not csv_path.is_file():
        print(f"ERROR: CSV not found at {csv_path}", file=sys.stderr)
        return 1

    out_path = Path(args.out).expanduser().resolve()

    print(f"Reading buy dates from: {csv_path}")
    new_entries = load_buy_dates(csv_path)

    if args.merge and out_path.is_file():
        try:
            existing = json.loads(out_path.read_text(encoding="utf-8"))
            if isinstance(existing, dict):
                merged = {**existing, **new_entries}
                added = len(merged) - len(existing)
                print(f"Merged with existing overlay: {len(existing)} -> {len(merged)} (+{added})")
                new_entries = merged
        except Exception as e:
            print(f"  Warning: could not read existing overlay ({e}); overwriting.", file=sys.stderr)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(new_entries, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {out_path}: {len(new_entries)} symbol -> buy_date entries")
    return 0


if __name__ == "__main__":
    sys.exit(main())
