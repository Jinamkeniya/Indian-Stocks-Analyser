"""Indian Trader Memory — ingest adapters.

Converts Indian screener output JSON into thesis dicts and registers them
via thesis_store.register().

Supported sources:
  - indian-earnings-trade-analyzer
  - indian-pead-screener
  - indian-vcp-screener
  - indian-value-dividend-screener
  - indian-pair-trade-screener  (one thesis per signal, long leg only in Phase 1)
  - indian-scenario-analyzer    (top pick from positive watchlist)
  - manual                      (one thesis from CLI args)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

try:
    import thesis_store  # type: ignore
except ImportError as e:
    raise SystemExit(f"Cannot import thesis_store: {e}") from e


# ---------- Per-source adapters ----------

def _adapt_earnings_trade_analyzer(report: dict, min_grade: str) -> list[dict]:
    theses: list[dict] = []
    for item in report.get("candidates", []) + report.get("results", []):
        grade = (item.get("grade") or "").upper()
        if grade and min_grade and grade > min_grade:
            continue
        thesis = {
            "ticker": item["symbol"].upper(),
            "thesis_type": "earnings_drift",
            "thesis_statement": (f"Post-earnings momentum candidate for {item['symbol']}; "
                                 f"grade {grade}, composite score {item.get('score')}."),
            "setup_type": "post_earnings_momentum",
            "catalyst": f"Earnings {item.get('earnings_date', 'recent')}",
            "entry": {
                "target_price": item.get("current_price") or item.get("close"),
                "conditions": ["price above MA50", "volume above 20-day average"],
            },
            "exit": {
                "stop_loss": item.get("stop_loss"),
                "take_profit": item.get("take_profit"),
                "time_stop_days": 30,
            },
            "origin": {
                "skill": "indian-earnings-trade-analyzer",
                "output_file": report.get("_file_path", ""),
                "screening_grade": grade,
                "screening_score": item.get("score"),
                "raw_provenance": item,
            },
            "_source_date": report.get("as_of") or report.get("date"),
        }
        theses.append(thesis)
    return theses


def _adapt_pead(report: dict, min_grade: str) -> list[dict]:
    theses: list[dict] = []
    for item in report.get("signals", []) + report.get("candidates", []):
        grade = (item.get("grade") or "").upper()
        if grade and min_grade and grade > min_grade:
            continue
        entry = item.get("entry_price") or item.get("red_candle_high")
        stop = item.get("stop_loss") or item.get("red_candle_low")
        theses.append({
            "ticker": item["symbol"].upper(),
            "thesis_type": "earnings_drift",
            "setup_type": "pead_breakout",
            "catalyst": item.get("earnings_date") or "post-earnings drift",
            "thesis_statement": (f"PEAD setup on {item['symbol']}: weekly red candle formed, "
                                 f"entry on break of ₹{entry}."),
            "entry": {"target_price": entry, "conditions": [f"break above ₹{entry}"]},
            "exit": {"stop_loss": stop, "take_profit": item.get("target_2r"), "time_stop_days": 35},
            "origin": {
                "skill": "indian-pead-screener",
                "output_file": report.get("_file_path", ""),
                "screening_grade": grade,
                "raw_provenance": item,
            },
            "_source_date": report.get("as_of"),
        })
    return theses


def _adapt_vcp(report: dict, min_grade: str) -> list[dict]:
    theses: list[dict] = []
    for item in report.get("candidates", []) + report.get("results", []):
        grade = (item.get("grade") or "").upper()
        if grade and min_grade and grade > min_grade:
            continue
        theses.append({
            "ticker": item["symbol"].upper(),
            "thesis_type": "pivot_breakout",
            "setup_type": "vcp_contraction",
            "thesis_statement": (f"VCP setup forming for {item['symbol']}; pivot ₹{item.get('pivot_price')}, "
                                 f"contraction depth {item.get('contraction_pct')}%."),
            "entry": {
                "target_price": item.get("pivot_price"),
                "conditions": ["break above pivot with volume > 1.5× 50-day"],
            },
            "exit": {
                "stop_loss": item.get("stop_loss"),
                "stop_loss_pct": item.get("stop_loss_pct"),
                "take_profit": item.get("target_price"),
                "time_stop_days": 60,
            },
            "origin": {
                "skill": "indian-vcp-screener",
                "output_file": report.get("_file_path", ""),
                "screening_grade": grade,
                "screening_score": item.get("score"),
                "raw_provenance": item,
            },
            "_source_date": report.get("as_of"),
        })
    return theses


def _adapt_value_dividend(report: dict, min_grade: str) -> list[dict]:
    theses: list[dict] = []
    for item in report.get("passed", []) + report.get("candidates", []):
        grade = (item.get("grade") or "").upper()
        if grade and min_grade and grade > min_grade:
            continue
        theses.append({
            "ticker": item["symbol"].upper(),
            "thesis_type": "dividend_income",
            "setup_type": "value_dividend_compound",
            "thesis_statement": (f"{item['symbol']} — dividend yield {item.get('dividend_yield_pct')}%, "
                                 f"payout ratio {item.get('payout_ratio_pct')}%, RoE {item.get('roe_pct')}%. "
                                 "Long-term compound candidate."),
            "entry": {
                "target_price": item.get("current_price"),
                "conditions": ["RSI < 65 at entry"],
            },
            "exit": {
                "stop_loss": None,
                "time_stop_days": None,
            },
            "monitoring": {"review_interval_days": 90},
            "origin": {
                "skill": "indian-value-dividend-screener",
                "output_file": report.get("_file_path", ""),
                "screening_grade": grade,
                "screening_score": item.get("composite_score"),
                "raw_provenance": item,
            },
            "_source_date": report.get("as_of"),
        })
    return theses


def _adapt_pair_trade(report: dict, min_grade: str) -> list[dict]:
    # One thesis per tradable signal, for the LONG leg only.
    # The short leg is tracked separately via link_report or outside Phase 1.
    theses: list[dict] = []
    for item in report.get("pairs", []):
        signal = item.get("signal") or ""
        if signal == "LONG_A_SHORT_B":
            long_leg = item.get("a")
        elif signal == "SHORT_A_LONG_B":
            long_leg = item.get("b")
        else:
            continue
        theses.append({
            "ticker": long_leg.upper(),
            "thesis_type": "mean_reversion",
            "setup_type": "pair_trade_long_leg",
            "catalyst": f"Pair vs {item.get('b') if long_leg == item.get('a') else item.get('a')}",
            "thesis_statement": (f"Long leg of {item.get('a')}/{item.get('b')} pair-trade "
                                 f"(z={item.get('current_zscore')}, ρ={item.get('correlation')}). "
                                 "Short leg tracked separately in positions."),
            "entry": {"target_price": None, "conditions": [f"z crosses below {abs(item.get('current_zscore', 2))}"]},
            "exit": {
                "stop_loss": None,
                "time_stop_days": int((item.get("half_life_days") or 60) * 1.5),
            },
            "origin": {
                "skill": "indian-pair-trade-screener",
                "output_file": report.get("_file_path", ""),
                "raw_provenance": item,
            },
            "_source_date": report.get("as_of"),
        })
    return theses


def _adapt_scenario(report: dict, min_grade: str) -> list[dict]:
    # Take top 1-3 stocks from positive watchlist if present in JSON.
    theses: list[dict] = []
    for item in (report.get("positive_watchlist") or [])[:3]:
        theses.append({
            "ticker": item["symbol"].upper(),
            "thesis_type": "growth_momentum",
            "setup_type": "scenario_driven",
            "catalyst": report.get("event_category", "scenario"),
            "thesis_statement": f"{item['symbol']}: {item.get('rationale', 'top scenario pick')}",
            "entry": {"target_price": item.get("entry"), "conditions": []},
            "exit": {"stop_loss": item.get("invalidation")},
            "origin": {
                "skill": "indian-scenario-analyzer",
                "output_file": report.get("_file_path", ""),
                "raw_provenance": item,
            },
            "_source_date": report.get("as_of"),
        })
    return theses


ADAPTERS = {
    "indian-earnings-trade-analyzer": _adapt_earnings_trade_analyzer,
    "indian-pead-screener": _adapt_pead,
    "indian-vcp-screener": _adapt_vcp,
    "indian-value-dividend-screener": _adapt_value_dividend,
    "indian-pair-trade-screener": _adapt_pair_trade,
    "indian-scenario-analyzer": _adapt_scenario,
}


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Ingest Indian screener output as theses")
    ap.add_argument("--source", required=True, choices=list(ADAPTERS.keys()) + ["manual"])
    ap.add_argument("--input", help="Path to screener JSON (not required for manual)")
    ap.add_argument("--state-dir", default="state/theses")
    ap.add_argument("--min-grade", default="C",
                    help="Include candidates with grade <= (A=best). Default C.")
    # Manual-entry args
    ap.add_argument("--ticker")
    ap.add_argument("--thesis-type", choices=["dividend_income", "growth_momentum",
                                              "mean_reversion", "earnings_drift", "pivot_breakout"])
    ap.add_argument("--thesis-statement")
    ap.add_argument("--target-price", type=float)
    ap.add_argument("--stop-loss", type=float)
    ap.add_argument("--take-profit", type=float)
    ap.add_argument("--source-date")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    state_dir = Path(args.state_dir).expanduser().resolve()

    if args.source == "manual":
        if not args.ticker or not args.thesis_type or not args.thesis_statement:
            print("ERROR: manual requires --ticker --thesis-type --thesis-statement", file=sys.stderr)
            return 1
        thesis_data = {
            "ticker": args.ticker.upper(),
            "thesis_type": args.thesis_type,
            "thesis_statement": args.thesis_statement,
            "entry": {"target_price": args.target_price, "conditions": []},
            "exit": {"stop_loss": args.stop_loss, "take_profit": args.take_profit},
            "origin": {"skill": "manual", "output_file": "(manual entry)", "raw_provenance": {}},
            "_source_date": args.source_date,
        }
        try:
            tid = thesis_store.register(state_dir, thesis_data)
            print(f"Registered: {tid}")
            return 0
        except Exception as e:
            print(f"ERROR: {type(e).__name__}: {e}", file=sys.stderr)
            return 1

    if not args.input:
        print("ERROR: --input required for screener adapters", file=sys.stderr)
        return 1

    report_path = Path(args.input).expanduser().resolve()
    if not report_path.exists():
        print(f"ERROR: report not found: {report_path}", file=sys.stderr)
        return 1

    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["_file_path"] = str(report_path)

    adapter = ADAPTERS[args.source]
    theses = adapter(report, args.min_grade)
    if not theses:
        print("No matching candidates.")
        return 0

    created = []
    for t in theses:
        try:
            tid = thesis_store.register(state_dir, t)
            created.append(tid)
        except Exception as e:
            print(f"  skip {t.get('ticker')}: {type(e).__name__}: {e}", file=sys.stderr)
    print(f"Registered {len(created)} theses from {args.source}.")
    for tid in created:
        print(f"  {tid}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
