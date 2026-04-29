#!/usr/bin/env python3
"""CLI: Nifty 50 + Bank Nifty FTD detection via shared NSEDataClient."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
_SKILLS_DIR = _SCRIPTS_DIR.parent.parent
_SHARED_DIR = _SKILLS_DIR / "_shared"

sys.path.insert(0, str(_SHARED_DIR))
sys.path.insert(0, str(_SCRIPTS_DIR))

from nse_data_client import (  # noqa: E402
    NIFTY_BANK_SYMBOL,
    NIFTY_50_SYMBOL,
    NSEDataClient,
)

import post_ftd_monitor  # noqa: E402
import rally_tracker  # noqa: E402
import report_generator  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser(
        description="Detect Follow-Through Day (FTD) setup on Nifty 50 and Bank Nifty."
    )
    p.add_argument(
        "--output-dir",
        type=Path,
        default=Path("reports"),
        help="Directory for JSON and Markdown output (default: reports/)",
    )
    p.add_argument(
        "--days",
        type=int,
        default=80,
        help="Trading history length to request (default: 80)",
    )
    args = p.parse_args()

    client = NSEDataClient()
    nifty = client.get_historical_prices(NIFTY_50_SYMBOL, days=args.days)
    bank = client.get_historical_prices(NIFTY_BANK_SYMBOL, days=args.days)

    if not nifty or not bank:
        print(
            "ERROR: Failed to fetch history for Nifty 50 and/or Bank Nifty.",
            file=sys.stderr,
        )
        return 1

    market_state = rally_tracker.get_market_state(
        nifty,
        bank,
        nifty_symbol=NIFTY_50_SYMBOL,
        bank_symbol=NIFTY_BANK_SYMBOL,
    )
    post = post_ftd_monitor.assess_dual_post_ftd(
        nifty,
        bank,
        market_state["nifty"],
        market_state["bank_nifty"],
    )

    payload = report_generator.build_payload(
        market_state,
        post,
        bars_nifty=len(nifty),
        bars_bank=len(bank),
        api_stats=client.get_api_stats(),
    )
    json_path, md_path = report_generator.write_reports(payload, args.output_dir)

    print(f"Wrote {json_path}")
    print(f"Wrote {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
