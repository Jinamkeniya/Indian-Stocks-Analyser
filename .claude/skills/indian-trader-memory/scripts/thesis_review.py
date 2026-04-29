"""Indian Trader Memory — review, postmortem, summary CLI."""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

try:
    import thesis_store  # type: ignore
    import nse_price_adapter  # type: ignore
except ImportError as e:
    raise SystemExit(f"import error: {e}") from e

IST = timezone(timedelta(hours=5, minutes=30))


def review_due(state_dir: Path, as_of: str) -> None:
    rows = thesis_store.list_review_due(state_dir, as_of)
    if not rows:
        print(f"No theses due for review as of {as_of}.")
        return
    print(f"{len(rows)} theses due for review as of {as_of}:")
    print()
    print(f"{'ID':<50} {'Ticker':<12} {'Status':<12} {'Type':<18} {'Next':<12}")
    for r in rows:
        print(f"{r['thesis_id']:<50} {r['ticker']:<12} {r['status']:<12} "
              f"{r.get('thesis_type', ''):<18} {r.get('next_review_date', ''):<12}")


def _write_postmortem(state_dir: Path, thesis: dict, mae_mfe: dict, journal_dir: Path) -> Path:
    journal_dir.mkdir(parents=True, exist_ok=True)
    path = journal_dir / f"pm_{thesis['thesis_id']}.md"

    tax = thesis.get("outcome", {}).get("tax_classification") or (
        "LTCG" if (thesis.get("outcome", {}).get("holding_days") or 0) >= 365 else "STCG"
    )

    pnl_inr = thesis.get("outcome", {}).get("pnl_dollars")
    pnl_pct = thesis.get("outcome", {}).get("pnl_pct")
    holding = thesis.get("outcome", {}).get("holding_days")
    shares = (thesis.get("position") or {}).get("shares")
    entry_price = thesis.get("entry", {}).get("actual_price")
    exit_price = thesis.get("exit", {}).get("actual_price")
    mae = mae_mfe.get("mae_pct")
    mfe = mae_mfe.get("mfe_pct")

    lines = [
        f"# Postmortem — {thesis['ticker']} ({thesis['thesis_type']})",
        "",
        f"**Thesis ID:** `{thesis['thesis_id']}`",
        f"**Status:** {thesis['status']}",
        f"**Origin skill:** {thesis.get('origin', {}).get('skill', '—')}",
        "",
        "## Thesis (as originally recorded)",
        "",
        f"> {thesis.get('thesis_statement', '—')}",
        "",
        "## Entry / Exit summary",
        "",
        f"- **Entry:** ₹{entry_price:,.2f} on {thesis.get('entry', {}).get('actual_date', '—')}"
        if entry_price else "- **Entry:** —",
        f"- **Exit:** ₹{exit_price:,.2f} on {thesis.get('exit', {}).get('actual_date', '—')} "
        f"({thesis.get('exit', {}).get('exit_reason', '—')})"
        if exit_price else "- **Exit:** —",
        f"- **Shares:** {shares}" if shares else "- **Shares:** —",
        f"- **P&L:** ₹{pnl_inr:,.2f} ({pnl_pct:+.2f}%)" if pnl_inr is not None else "- **P&L:** —",
        f"- **Holding:** {holding} days ({tax})" if holding is not None else "- **Holding:** —",
        "",
        "## Excursion metrics",
        "",
        f"- **MAE (max drawdown):** {mae:+.2f}%" if mae is not None else "- **MAE:** n/a",
        f"- **MFE (max run-up):** {mfe:+.2f}%" if mfe is not None else "- **MFE:** n/a",
        f"- **MAE/MFE source:** {mae_mfe.get('source', 'unknown')}",
        "",
        "## Indian tax classification",
        "",
        f"- **Category:** {tax}",
        "- **Current tax rules (FY 2026):**",
        "  - STCG (< 12 months): 20% on gain (from Budget 2024)",
        "  - LTCG (>= 12 months): 12.5% on gain above ₹1,25,000 annual exemption (from Budget 2024)",
        "  - Calculate your own tax taking into account STT-paid status.",
        "",
        "## Lessons learned (fill in manually)",
        "",
        "### What went right",
        "",
        "- ",
        "",
        "### What went wrong",
        "",
        "- ",
        "",
        "### What I'd do differently",
        "",
        "- ",
        "",
        "### Process improvements",
        "",
        "- ",
        "",
        "---",
        "",
        "## Raw data",
        "",
        "```json",
        json.dumps({
            "thesis_id": thesis["thesis_id"],
            "origin": thesis.get("origin"),
            "entry": thesis.get("entry"),
            "exit": thesis.get("exit"),
            "outcome": thesis.get("outcome"),
            "position": thesis.get("position"),
        }, indent=2, default=str),
        "```",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def postmortem(state_dir: Path, thesis_id: str, journal_dir: Path) -> None:
    thesis = thesis_store.get(state_dir, thesis_id)
    if thesis["status"] != "CLOSED":
        print(f"Warning: thesis status is {thesis['status']}, not CLOSED. Proceeding anyway.")

    entry_price = thesis.get("entry", {}).get("actual_price")
    entry_date = thesis.get("entry", {}).get("actual_date")
    exit_date = thesis.get("exit", {}).get("actual_date")

    mae_mfe = {"mae_pct": None, "mfe_pct": None, "source": "skipped"}
    if entry_price and entry_date and exit_date:
        mae_mfe = nse_price_adapter.compute_mae_mfe(
            thesis["ticker"], entry_price, entry_date, exit_date
        )

    # Persist MAE/MFE back into thesis if available
    if mae_mfe.get("mae_pct") is not None:
        thesis["outcome"]["mae_pct"] = mae_mfe["mae_pct"]
    if mae_mfe.get("mfe_pct") is not None:
        thesis["outcome"]["mfe_pct"] = mae_mfe["mfe_pct"]
    thesis["outcome"]["mae_mfe_source"] = mae_mfe.get("source")
    try:
        thesis_store._save_thesis(state_dir, thesis)  # noqa: SLF001
    except Exception as e:
        print(f"  could not persist MAE/MFE into thesis: {e}", file=sys.stderr)

    path = _write_postmortem(state_dir, thesis, mae_mfe, journal_dir)
    print(f"Wrote postmortem: {path}")


def summary(state_dir: Path) -> None:
    theses = thesis_store.query(state_dir, status="CLOSED")
    if not theses:
        print("No CLOSED theses yet.")
        return

    full = []
    for row in theses:
        try:
            full.append(thesis_store.get(state_dir, row["thesis_id"]))
        except Exception:
            continue

    pnls_inr = [t["outcome"]["pnl_dollars"] for t in full if t["outcome"].get("pnl_dollars") is not None]
    pnls_pct = [t["outcome"]["pnl_pct"] for t in full if t["outcome"].get("pnl_pct") is not None]
    winners = [p for p in pnls_pct if p > 0]

    print("# Indian Trader Memory — summary")
    print()
    print(f"- Closed theses: {len(full)}")
    if pnls_pct:
        print(f"- Win rate: {len(winners) / len(pnls_pct) * 100:.1f}%")
        print(f"- Average P&L %: {sum(pnls_pct) / len(pnls_pct):+.2f}%")
    if pnls_inr:
        print(f"- Total P&L: ₹{sum(pnls_inr):,.0f}")
        print(f"- Average P&L per trade: ₹{sum(pnls_inr) / len(pnls_inr):,.0f}")

    # Tax split
    stcg = [t for t in full if t["outcome"].get("tax_classification") == "STCG"]
    ltcg = [t for t in full if t["outcome"].get("tax_classification") == "LTCG"]
    print(f"- STCG trades: {len(stcg)} | LTCG trades: {len(ltcg)}")
    print()

    # Per-type breakdown
    by_type: dict[str, list] = defaultdict(list)
    for t in full:
        by_type[t["thesis_type"]].append(t)
    print("## By thesis type")
    print()
    print(f"{'Type':<20} {'Count':<7} {'Win %':<8} {'Avg %':<10} {'Total ₹':<14} {'Avg days':<10}")
    for ttype in sorted(by_type.keys()):
        sub = by_type[ttype]
        sub_pcts = [s["outcome"]["pnl_pct"] for s in sub if s["outcome"].get("pnl_pct") is not None]
        sub_wins = [p for p in sub_pcts if p > 0]
        sub_inr = [s["outcome"]["pnl_dollars"] for s in sub if s["outcome"].get("pnl_dollars") is not None]
        sub_days = [s["outcome"]["holding_days"] for s in sub if s["outcome"].get("holding_days") is not None]
        win_pct = (len(sub_wins) / len(sub_pcts) * 100) if sub_pcts else 0
        avg_pct = (sum(sub_pcts) / len(sub_pcts)) if sub_pcts else 0
        total_inr = sum(sub_inr) if sub_inr else 0
        avg_days = (sum(sub_days) / len(sub_days)) if sub_days else 0
        print(f"{ttype:<20} {len(sub):<7} {win_pct:<7.1f} {avg_pct:<+9.2f} "
              f"{total_inr:<13,.0f} {avg_days:<10.0f}")


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Indian Trader Memory — review & postmortem")
    ap.add_argument("--state-dir", default="state/theses")
    ap.add_argument("--journal-dir", default="state/journal")
    sub = ap.add_subparsers(dest="command")
    p_rev = sub.add_parser("review-due")
    p_rev.add_argument("--as-of", default=datetime.now(IST).strftime("%Y-%m-%d"))
    p_pm = sub.add_parser("postmortem")
    p_pm.add_argument("thesis_id")
    sub.add_parser("summary")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    state_dir = Path(args.state_dir).expanduser().resolve()
    journal_dir = Path(args.journal_dir).expanduser().resolve()
    if args.command == "review-due":
        review_due(state_dir, args.as_of)
    elif args.command == "postmortem":
        postmortem(state_dir, args.thesis_id, journal_dir)
    elif args.command == "summary":
        summary(state_dir)
    else:
        print("Usage: thesis_review.py [review-due|postmortem|summary]")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
