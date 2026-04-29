#!/usr/bin/env python3
"""
VCP screener for NSE: Trend Template + volatility contraction + volume + RS.

Examples:
  python3 screen_vcp.py --output-dir reports/
  python3 screen_vcp.py --index "NIFTY 500" --top-n 30 --output-dir reports/
  python3 screen_vcp.py --universe RELIANCE,TCS --output-dir reports/
"""

from __future__ import annotations

import argparse
import sys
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
    pivot_proximity_calculator,
    relative_strength_calculator,
    trend_template_calculator,
    vcp_pattern_calculator,
    volume_pattern_calculator,
)
import report_generator  # noqa: E402
import scorer  # noqa: E402

BENCHMARK = "NIFTY 50"
HIST_DAYS = 400
# Trend template needs 200 + 21 bars; RS uses up to 253 on aligned series.
MIN_BARS_STOCK = 221
MIN_BARS_BENCHMARK = 64


def _normalize_symbol(sym: str) -> str:
    return sym.replace(".NS", "").replace(".BO", "").strip().upper()


def _bars_asc(bars: list[dict]) -> list[dict]:
    return sorted(bars, key=lambda x: str(x["date"])[:10])


def _align_closes(
    stock_bars: list[dict], nifty_bars: list[dict]
) -> tuple[list[float], list[float]]:
    sd = {str(b["date"])[:10]: b for b in stock_bars}
    nd = {str(b["date"])[:10]: b for b in nifty_bars}
    dates = sorted(set(sd) & set(nd))
    sc = [float(sd[d]["close"]) for d in dates]
    nc = [float(nd[d]["close"]) for d in dates]
    return sc, nc


def _phase1_prefilter(bars: list[dict]) -> bool:
    """Price ≥ ₹50, 20d avg volume > 50k, close within 75% of ~52w high."""
    if not bars or len(bars) < 60:
        return False
    asc = _bars_asc(bars)
    close = float(asc[-1]["close"])
    if close < 50.0:
        return False
    tail = asc[-20:]
    avg_vol = sum(int(b["volume"]) for b in tail) / len(tail)
    if avg_vol <= 50_000:
        return False
    look = min(252, len(asc))
    win = asc[-look:]
    h52 = max(float(b["high"]) for b in win)
    if h52 <= 0 or close < 0.75 * h52:
        return False
    return True


def _analyze_symbol(
    symbol: str,
    bars: list[dict],
    nifty_bars: list[dict],
) -> dict | None:
    asc = _bars_asc(bars)
    if len(asc) < MIN_BARS_STOCK:
        return None

    highs = [float(b["high"]) for b in asc]
    lows = [float(b["low"]) for b in asc]
    closes = [float(b["close"]) for b in asc]
    vols = [float(b["volume"]) for b in asc]
    last_vol = vols[-1]
    last_px = closes[-1]

    trend = trend_template_calculator.evaluate(closes)
    vcp = vcp_pattern_calculator.evaluate(highs, lows, closes)
    volu = volume_pattern_calculator.evaluate(vols, vcp.get("contractions") or [], len(vols))
    piv = pivot_proximity_calculator.evaluate(
        last_px, vcp.get("pivot_price"), vcp.get("stop_price"), last_vol, vols
    )

    sc_al, nf_al = _align_closes(bars, nifty_bars)
    rs = relative_strength_calculator.evaluate(sc_al, nf_al)

    components = {
        "trend_template": float(trend["score"]),
        "vcp_pattern": float(vcp["score"]),
        "volume": float(volu["score"]),
        "pivot_proximity": float(piv["score"]),
        "relative_strength": float(rs["score"]),
    }
    bd = scorer.breakdown(components)

    row = {
        "symbol": symbol,
        "composite": bd["composite"],
        "components": {k: v["raw_score"] for k, v in bd["components"].items()},
        "weighted_breakdown": bd["components"],
        "trend_template": trend,
        "vcp_pattern": vcp,
        "volume": volu,
        "pivot_proximity": piv,
        "relative_strength": rs,
        "pivot_price": vcp.get("pivot_price"),
        "stop_price": vcp.get("stop_price"),
        "risk_pct": piv.get("risk_pct"),
        "contractions_count": len(vcp.get("contractions") or []),
        "relative_strength_score": rs["score"],
    }
    return row


def _assign_rs_ranks(rows: list[dict]) -> None:
    by_rs = sorted(rows, key=lambda r: float(r["relative_strength_score"]), reverse=True)
    rank_map: dict[str, int] = {}
    for i, r in enumerate(by_rs, start=1):
        rank_map[r["symbol"]] = i
    for r in rows:
        r["rs_rank"] = rank_map.get(r["symbol"])


def main() -> None:
    ap = argparse.ArgumentParser(description="Screen NSE stocks for VCP setups.")
    ap.add_argument(
        "--universe",
        type=str,
        default=None,
        help="Comma-separated symbols (overrides --index).",
    )
    ap.add_argument(
        "--index",
        type=str,
        default="NIFTY 200",
        help='Index name for NSE constituents (default: "NIFTY 200").',
    )
    ap.add_argument(
        "--output-dir",
        type=str,
        default="reports",
        help="Directory for JSON and Markdown output.",
    )
    ap.add_argument(
        "--top-n",
        type=int,
        default=20,
        help="Max rows in report table (default 20).",
    )
    ap.add_argument(
        "--full-universe",
        action="store_true",
        help="Do not cap report rows by --top-n.",
    )
    args = ap.parse_args()

    client = NSEDataClient()
    if args.universe:
        symbols = [
            _normalize_symbol(s)
            for s in args.universe.split(",")
            if s.strip()
        ]
        universe_note = f"custom universe ({len(symbols)} symbols)"
    else:
        raw = client.get_index_constituents(args.index.strip().upper())
        if not raw:
            print(
                f"ERROR: could not fetch constituents for {args.index}",
                file=sys.stderr,
            )
            sys.exit(1)
        symbols = [_normalize_symbol(s) for s in raw]
        universe_note = f"{args.index} ({len(symbols)} symbols)"

    print(f"Universe: {universe_note}", file=sys.stderr)
    print("Fetching Nifty 50 history for RS benchmark...", file=sys.stderr)
    nifty_bars = client.get_historical_prices(BENCHMARK, days=HIST_DAYS)
    if not nifty_bars or len(nifty_bars) < MIN_BARS_BENCHMARK:
        print(
            "ERROR: could not load NIFTY 50 history (check openchart/yfinance/network).",
            file=sys.stderr,
        )
        sys.exit(1)

    survivors: list[tuple[str, list[dict]]] = []
    for sym in symbols:
        bars = client.get_historical_prices(sym, days=HIST_DAYS)
        if not bars:
            continue
        if _phase1_prefilter(bars):
            survivors.append((sym, bars))

    print(
        f"Phase 1 pass: {len(survivors)} / {len(symbols)}",
        file=sys.stderr,
    )

    rows: list[dict] = []
    for sym, bars in survivors:
        try:
            row = _analyze_symbol(sym, bars, nifty_bars)
            if row:
                rows.append(row)
        except Exception as e:
            print(f"WARNING: {sym}: {e}", file=sys.stderr)

    rows.sort(key=lambda r: float(r["composite"]), reverse=True)
    _assign_rs_ranks(rows)

    out_dir = Path(args.output_dir).resolve()
    top_cap = None if args.full_universe else args.top_n

    stats = client.get_api_stats()
    payload = {
        "universe_note": universe_note,
        "benchmark": BENCHMARK,
        "phase1_symbols": len(symbols),
        "phase1_pass": len(survivors),
        "ranked": rows,
        "api_stats": stats,
    }

    jp, mp = report_generator.write_reports(out_dir, payload, top_cap)
    print(f"Wrote {jp}", file=sys.stderr)
    print(f"Wrote {mp}", file=sys.stderr)


if __name__ == "__main__":
    main()
