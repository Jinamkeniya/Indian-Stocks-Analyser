#!/usr/bin/env python3
"""Indian Dividend Review Monitor.

Evaluates a dividend-focused portfolio against 5 trigger families:
  T1 — Dividend cut/skip
  T2 — Coverage deterioration (payout ratio / OCF vs dividend)
  T3 — Credit stress (CRISIL/ICRA news proxies)
  T4 — SEBI Reg 30 regulatory disclosure queue
  T5 — Structural price decline

Outputs per-holding state (OK / WARN / REVIEW) with action recommendation.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import dataclass, field, asdict
from datetime import date
from pathlib import Path
from typing import Optional

REPO_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT / ".claude" / "skills" / "_shared"))

try:
    from nse_data_client import NSEDataClient  # type: ignore
except Exception as e:
    print(f"ERROR: cannot import NSEDataClient: {e}", file=sys.stderr)
    sys.exit(1)

try:
    import kite_client  # type: ignore
except Exception as e:
    print(f"ERROR: cannot import kite_client: {e}", file=sys.stderr)
    sys.exit(1)

try:
    import yfinance as yf
except ImportError:
    yf = None


@dataclass
class TriggerResult:
    code: str
    name: str
    level: str  # OK | WARN | REVIEW
    evidence: str = ""
    details: dict = field(default_factory=dict)


@dataclass
class HoldingMonitor:
    symbol: str
    quantity: Optional[int] = None
    avg_cost: Optional[float] = None
    current_price: Optional[float] = None
    sector: Optional[str] = None
    triggers: list[TriggerResult] = field(default_factory=list)
    overall_state: str = "OK"
    action: str = "MAINTAIN"
    web_search_queries: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def load_symbols_from_kite(source: str = "auto", csv_fallback: Optional[Path] = None) -> list[dict]:
    """Load holdings from the unified portfolio source (Kite -> CSV fallback)."""
    rows = kite_client.load_portfolio(
        no_portfolio=False,
        source=source,
        csv_fallback=csv_fallback,
    ) or []
    return [
        {
            "symbol": r["symbol"],
            "quantity": r.get("quantity"),
            "avg_cost": r.get("avg_cost"),
            "sector": r.get("sector"),
        }
        for r in rows
    ]


def load_symbols_from_csv(path: Path) -> list[dict]:
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            sym = (r.get("symbol") or r.get("Symbol") or "").strip().upper()
            if not sym:
                continue
            rows.append({
                "symbol": sym,
                "quantity": int(float(r.get("quantity", 0))) if r.get("quantity") else None,
                "avg_cost": float(r.get("avg_cost", 0)) if r.get("avg_cost") else None,
                "sector": (r.get("sector") or "").strip() or None,
            })
    return rows


def load_from_portfolio_json(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    for p in data.get("positions", []):
        rows.append({
            "symbol": p.get("symbol"),
            "quantity": p.get("quantity"),
            "avg_cost": p.get("avg_cost"),
            "sector": p.get("sector"),
        })
    return rows


# ---------- Trigger implementations ----------

def trigger_t1_dividend_cut(symbol: str) -> TriggerResult:
    """Detect dividend cut or skip vs prior year."""
    tr = TriggerResult(code="T1", name="Dividend cut/skip", level="OK")
    if yf is None:
        tr.evidence = "yfinance unavailable — cannot evaluate"
        return tr
    try:
        ticker = yf.Ticker(symbol + ".NS")
        divs = ticker.dividends
        if divs is None or divs.empty:
            tr.evidence = "No dividend history on yfinance — may be non-payer or data gap"
            return tr
        by_year: dict[int, float] = {}
        for dt, val in divs.items():
            by_year[dt.year] = by_year.get(dt.year, 0.0) + float(val)
        years = sorted(by_year.keys())
        if len(years) < 2:
            tr.evidence = "Insufficient dividend history (< 2 years)"
            return tr
        current_year = years[-1]
        prior_year = years[-2]
        # If we are still partway through current fiscal year, latest value may underestimate
        # Use comparison of last two complete fiscal years when possible
        cur = by_year[current_year]
        prev = by_year[prior_year]
        tr.details = {"latest_year": current_year, "latest_div": round(cur, 2),
                      "prior_year": prior_year, "prior_div": round(prev, 2)}
        if prev == 0:
            tr.evidence = f"Prior-year dividend was zero; {current_year} paid ₹{cur:.2f}"
            return tr
        pct_change = (cur - prev) / prev * 100
        tr.details["pct_change"] = round(pct_change, 2)
        if pct_change < -30:
            tr.level = "REVIEW"
            tr.evidence = f"Annual dividend cut {pct_change:.1f}% ({current_year} ₹{cur:.2f} vs {prior_year} ₹{prev:.2f})"
        elif pct_change < -10:
            tr.level = "WARN"
            tr.evidence = f"Annual dividend reduced {pct_change:.1f}% ({current_year} ₹{cur:.2f} vs {prior_year} ₹{prev:.2f})"
        else:
            tr.evidence = f"Dividend stable or growing: {pct_change:+.1f}% YoY"
    except Exception as e:
        tr.evidence = f"Error: {type(e).__name__}: {e}"
    return tr


def trigger_t2_coverage(symbol: str) -> TriggerResult:
    """Payout ratio check."""
    tr = TriggerResult(code="T2", name="Coverage deterioration", level="OK")
    if yf is None:
        tr.evidence = "yfinance unavailable"
        return tr
    try:
        ticker = yf.Ticker(symbol + ".NS")
        info = ticker.info or {}
        payout = info.get("payoutRatio")  # decimal
        if payout is None:
            tr.evidence = "Payout ratio not available from yfinance"
            return tr
        payout_pct = payout * 100
        tr.details = {"payout_ratio_pct": round(payout_pct, 1)}
        if payout_pct > 100:
            tr.level = "REVIEW"
            tr.evidence = f"Payout ratio {payout_pct:.1f}% > 100% — dividends exceed earnings (unsustainable)"
        elif payout_pct > 75:
            tr.level = "WARN"
            tr.evidence = f"Payout ratio {payout_pct:.1f}% — flirting with unsustainable"
        else:
            tr.evidence = f"Payout ratio {payout_pct:.1f}% — comfortable"
    except Exception as e:
        tr.evidence = f"Error: {type(e).__name__}: {e}"
    return tr


def trigger_t3_credit_stress(symbol: str, emit_queries: bool) -> TriggerResult:
    """Emit WebSearch queries for manual CRISIL/ICRA verification."""
    tr = TriggerResult(code="T3", name="Credit stress (CRISIL/ICRA)", level="OK")
    year = date.today().year
    queries = [
        f"CRISIL rating action {symbol} {year}",
        f"ICRA downgrade {symbol} {year}",
        f"{symbol} credit rating downgrade",
        f"{symbol} promoter pledge increase",
    ]
    if emit_queries:
        tr.evidence = "Manual verification required — see suggested search queries below."
        tr.details["web_search_queries"] = queries
    else:
        tr.evidence = "Manual verification not run (use --web-search to emit queries)"
    return tr


def trigger_t4_sebi_reg30(symbol: str, emit_queries: bool) -> TriggerResult:
    """Emit NSE / SEBI Reg 30 disclosure queries."""
    tr = TriggerResult(code="T4", name="SEBI Reg 30 disclosures", level="OK")
    queries = [
        f"{symbol} corporate announcement site:nseindia.com",
        f"{symbol} SEBI disclosure last 30 days",
        f"{symbol} auditor resignation",
        f"{symbol} regulatory order",
    ]
    if emit_queries:
        tr.evidence = "Manual verification required — check NSE Corporate Announcements page."
        tr.details["web_search_queries"] = queries
    else:
        tr.evidence = "Manual verification not run (use --web-search to emit queries)"
    return tr


def trigger_t5_price_decline(client: NSEDataClient, symbol: str) -> TriggerResult:
    """Structural technical decline."""
    tr = TriggerResult(code="T5", name="Structural price decline", level="OK")
    hist = client.get_historical_prices(symbol, days=400)
    if not hist:
        tr.evidence = "No price data"
        return tr
    closes_chrono = [r["close"] for r in sorted(hist, key=lambda x: x["date"])]
    if len(closes_chrono) < 200:
        tr.evidence = "Insufficient price history (< 200 days)"
        return tr
    latest = closes_chrono[-1]
    ma50 = sum(closes_chrono[-50:]) / 50
    ma200 = sum(closes_chrono[-200:]) / 200
    year_high = max(closes_chrono[-252:]) if len(closes_chrono) >= 252 else max(closes_chrono)
    drawdown = (latest - year_high) / year_high * 100
    tr.details = {
        "price": round(latest, 2),
        "ma50": round(ma50, 2),
        "ma200": round(ma200, 2),
        "year_high": round(year_high, 2),
        "drawdown_pct": round(drawdown, 2),
    }
    if latest < ma200 and ma50 < ma200 and drawdown < -30:
        tr.level = "REVIEW"
        tr.evidence = f"Below MA200, MA50 < MA200 (death cross), down {drawdown:.1f}% from 52w high"
    elif latest < ma200 and drawdown < -15:
        tr.level = "WARN"
        tr.evidence = f"Below MA200, down {drawdown:.1f}% from 52w high"
    else:
        tr.evidence = f"Price above MA200 or drawdown modest ({drawdown:.1f}%); technicals OK"
    return tr


# ---------- Orchestration ----------

def monitor_holding(row: dict, client: NSEDataClient, emit_queries: bool) -> HoldingMonitor:
    sym = row["symbol"]
    h = HoldingMonitor(symbol=sym, quantity=row.get("quantity"),
                       avg_cost=row.get("avg_cost"), sector=row.get("sector"))
    quote = client.get_quote(sym)
    if quote:
        h.current_price = quote.get("close") or quote.get("price")

    # Run triggers
    h.triggers.append(trigger_t1_dividend_cut(sym))
    h.triggers.append(trigger_t2_coverage(sym))
    h.triggers.append(trigger_t3_credit_stress(sym, emit_queries))
    h.triggers.append(trigger_t4_sebi_reg30(sym, emit_queries))
    h.triggers.append(trigger_t5_price_decline(client, sym))

    # Aggregate
    levels = [t.level for t in h.triggers]
    if "REVIEW" in levels:
        h.overall_state = "REVIEW"
    elif "WARN" in levels:
        h.overall_state = "WARN"
    else:
        h.overall_state = "OK"

    # Action
    review_count = levels.count("REVIEW")
    warn_count = levels.count("WARN")
    if review_count >= 2:
        h.action = "EXIT candidate — ≥2 REVIEW triggers; reduce position substantially or exit"
    elif review_count == 1:
        h.action = "REDUCE candidate — one REVIEW trigger; trim and monitor"
    elif warn_count >= 2:
        h.action = "WATCH closely — multiple WARN signals; refresh next week"
    elif warn_count == 1:
        h.action = "MONITOR — one WARN signal; next review in 2-4 weeks"
    else:
        h.action = "MAINTAIN — no triggers fired"

    # Collect web search queries
    for t in h.triggers:
        q = t.details.get("web_search_queries") or []
        for query in q:
            h.web_search_queries.append(f"[{t.code}] {query}")
    return h


def render_markdown(holdings: list[HoldingMonitor]) -> str:
    today = date.today().isoformat()
    total = len(holdings)
    n_ok = sum(1 for h in holdings if h.overall_state == "OK")
    n_warn = sum(1 for h in holdings if h.overall_state == "WARN")
    n_review = sum(1 for h in holdings if h.overall_state == "REVIEW")

    lines = []
    lines.append("# Dividend Review Monitor Report")
    lines.append("")
    lines.append(f"**Date:** {today}")
    lines.append(f"**Holdings evaluated:** {total}")
    lines.append(f"**State distribution:** OK {n_ok} | WARN {n_warn} | **REVIEW {n_review}**")
    lines.append("")

    # REVIEW holdings first
    reviews = [h for h in holdings if h.overall_state == "REVIEW"]
    if reviews:
        lines.append("## REVIEW Flagged Holdings")
        lines.append("")
        for h in reviews:
            lines.append(f"### {h.symbol}")
            lines.append("")
            if h.current_price:
                lines.append(f"- **Current price:** ₹{h.current_price:,.2f}")
            if h.avg_cost:
                lines.append(f"- **Avg cost:** ₹{h.avg_cost:,.2f}")
            lines.append(f"- **Action:** **{h.action}**")
            lines.append("")
            lines.append("| Trigger | State | Evidence |")
            lines.append("|---------|-------|----------|")
            for t in h.triggers:
                lines.append(f"| {t.code} {t.name} | {t.level} | {t.evidence} |")
            lines.append("")

    # WARN holdings
    warns = [h for h in holdings if h.overall_state == "WARN"]
    if warns:
        lines.append("## WARN Flagged Holdings")
        lines.append("")
        for h in warns:
            lines.append(f"### {h.symbol}")
            lines.append("")
            lines.append(f"- **Action:** {h.action}")
            warned = [t for t in h.triggers if t.level != "OK"]
            if warned:
                lines.append("")
                lines.append("| Trigger | State | Evidence |")
                lines.append("|---------|-------|----------|")
                for t in warned:
                    lines.append(f"| {t.code} {t.name} | {t.level} | {t.evidence} |")
            lines.append("")

    # OK holdings (summary only)
    oks = [h for h in holdings if h.overall_state == "OK"]
    if oks:
        lines.append("## OK Holdings (summary)")
        lines.append("")
        lines.append("| Symbol | Price | Action |")
        lines.append("|--------|-------|--------|")
        for h in oks:
            price = f"₹{h.current_price:,.2f}" if h.current_price else "—"
            lines.append(f"| {h.symbol} | {price} | {h.action} |")
        lines.append("")

    # Web search queue
    queued = [(h.symbol, q) for h in holdings for q in h.web_search_queries]
    if queued:
        lines.append("## Manual Verification Queue")
        lines.append("")
        lines.append("For each WARN/REVIEW holding, run these WebSearch queries to verify T3/T4 triggers:")
        lines.append("")
        last_sym = None
        for sym, q in queued:
            if sym != last_sym:
                lines.append(f"**{sym}:**")
                last_sym = sym
            lines.append(f"- `{q}`")
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("*T1 = dividend cut, T2 = payout coverage, T3 = CRISIL/ICRA, T4 = SEBI Reg 30, T5 = price decline. "
                 "REVIEW = 1+ critical trigger(s); WARN = investigate; OK = no triggers.*")
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Indian Dividend Review Monitor")
    ap.add_argument(
        "--source",
        choices=("auto", "kite", "csv"),
        default="auto",
        help="Portfolio source when no explicit input given. "
             "auto=Kite then CSV fallback (default), kite=Kite only, csv=CSV only.",
    )
    ap.add_argument("--holdings-csv", help="Path to holdings CSV (overrides --source)")
    ap.add_argument("--symbols", help="Comma-separated symbols (overrides --source)")
    ap.add_argument("--portfolio-json", help="JSON from indian-portfolio-manager (overrides --source)")
    ap.add_argument(
        "--no-portfolio",
        action="store_true",
        help="Skip portfolio loading. Requires --symbols.",
    )
    ap.add_argument("--output-dir", default="reports")
    ap.add_argument("--web-search", action="store_true", help="Emit suggested WebSearch queries for T3/T4")
    ap.add_argument("--json", action="store_true")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    if args.no_portfolio:
        if not args.symbols:
            print(
                "ERROR: --no-portfolio requires --symbols (skill needs at least a symbol list).",
                file=sys.stderr,
            )
            return 1
        rows = [{"symbol": s.strip().upper()} for s in args.symbols.split(",") if s.strip()]
    elif args.holdings_csv:
        rows = load_symbols_from_csv(Path(args.holdings_csv).expanduser().resolve())
    elif args.portfolio_json:
        rows = load_from_portfolio_json(Path(args.portfolio_json).expanduser().resolve())
    elif args.symbols:
        rows = [{"symbol": s.strip().upper()} for s in args.symbols.split(",") if s.strip()]
    else:
        try:
            rows = load_symbols_from_kite(source=args.source)
        except Exception as e:
            print(
                f"ERROR: portfolio load failed (source={args.source}): {e}. "
                f"Pass --symbols, --holdings-csv, or --portfolio-json explicitly.",
                file=sys.stderr,
            )
            return 1

    if not rows:
        print("ERROR: no symbols to evaluate", file=sys.stderr)
        return 1

    client = NSEDataClient()
    holdings: list[HoldingMonitor] = []
    for row in rows:
        try:
            h = monitor_holding(row, client, args.web_search)
        except Exception as e:
            print(f"  {row['symbol']}: {type(e).__name__}: {e}", file=sys.stderr)
            h = HoldingMonitor(symbol=row["symbol"])
            h.warnings.append(f"monitor_error:{type(e).__name__}")
            h.overall_state = "WARN"
            h.action = "INVESTIGATE — monitor error"
        holdings.append(h)

    today = date.today().isoformat()
    md_path = output_dir / f"dividend_review_{today}.md"
    md_path.write_text(render_markdown(holdings), encoding="utf-8")
    print(f"Wrote {md_path}")

    if args.json:
        json_path = output_dir / f"dividend_review_{today}.json"
        payload = {
            "as_of": today,
            "holdings": [asdict(h) for h in holdings],
        }
        json_path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
        print(f"Wrote {json_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
