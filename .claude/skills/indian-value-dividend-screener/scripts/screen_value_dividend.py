#!/usr/bin/env python3
"""Indian Value-Dividend Screener.

Two-stage screener for high-quality dividend opportunities on NSE:
  Stage 1: Fundamental filter (P/E, P/B, yield, RoE, D/E, div growth)
  Stage 2: Composite scoring (DivGrowth 35% + Quality 30% + Value 20% + Tech 15%)

Uses yfinance for fundamentals, NSEDataClient for OHLCV and index constituents.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from dataclasses import dataclass, field, asdict
from datetime import date
from pathlib import Path
from typing import Optional

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / ".claude" / "skills" / "_shared"))

try:
    from nse_data_client import NSEDataClient  # type: ignore
except Exception as e:
    print(f"ERROR: cannot import NSEDataClient: {e}", file=sys.stderr)
    sys.exit(1)

try:
    import yfinance as yf
except ImportError:
    yf = None


FINANCIAL_SECTORS_EXCLUDE = {
    "Banking", "Financials", "PSU Bank", "Private Bank",
    "NBFC", "Insurance",
}

# Rough sector classifications; not exhaustive — used only for exclusion check.
FINANCIAL_SYMBOLS = {
    "HDFCBANK", "ICICIBANK", "SBIN", "KOTAKBANK", "AXISBANK", "INDUSINDBK",
    "FEDERALBNK", "BANKBARODA", "PNB", "CANBK", "IDFCFIRSTB", "BANDHANBNK",
    "BAJFINANCE", "BAJAJFINSV", "CHOLAFIN", "MUTHOOTFIN", "M&MFIN",
    "HDFCLIFE", "SBILIFE", "ICICIPRULI", "ICICIGI", "LICI",
    "SHRIRAMFIN", "MAXHEALTH",
}


@dataclass
class Fundamentals:
    symbol: str
    sector: Optional[str] = None
    industry: Optional[str] = None
    market_cap: Optional[float] = None
    pe_ratio: Optional[float] = None
    pb_ratio: Optional[float] = None
    dividend_yield_pct: Optional[float] = None
    return_on_equity_pct: Optional[float] = None
    debt_to_equity: Optional[float] = None
    div_growth_3y_pct: Optional[float] = None
    dividends_last_5y: list[float] = field(default_factory=list)
    consecutive_div_years: int = 0
    current_price: Optional[float] = None
    ma50: Optional[float] = None
    ma200: Optional[float] = None
    year_high: Optional[float] = None
    year_low: Optional[float] = None
    data_source: str = ""
    missing_fields: list[str] = field(default_factory=list)


@dataclass
class Candidate:
    fundamentals: Fundamentals
    stage1_passed: bool = False
    stage1_failures: list[str] = field(default_factory=list)
    dividend_growth_score: float = 0.0
    quality_score: float = 0.0
    value_score: float = 0.0
    technical_score: float = 0.0
    composite_score: float = 0.0
    grade: str = "D"


def fetch_fundamentals(symbol: str, client: NSEDataClient) -> Fundamentals:
    f = Fundamentals(symbol=symbol)

    # Historical prices for technicals
    hist = client.get_historical_prices(symbol, days=400)
    if hist:
        closes_chrono = [r["close"] for r in sorted(hist, key=lambda x: x["date"])]
        if closes_chrono:
            f.current_price = closes_chrono[-1]
            if len(closes_chrono) >= 50:
                f.ma50 = sum(closes_chrono[-50:]) / 50
            if len(closes_chrono) >= 200:
                f.ma200 = sum(closes_chrono[-200:]) / 200
            f.year_high = max(closes_chrono[-252:]) if len(closes_chrono) >= 252 else max(closes_chrono)
            f.year_low = min(closes_chrono[-252:]) if len(closes_chrono) >= 252 else min(closes_chrono)

    # yfinance fundamentals
    if yf is None:
        f.missing_fields.append("yfinance-unavailable")
        return f
    try:
        yf_sym = symbol + ".NS"
        ticker = yf.Ticker(yf_sym)
        info = ticker.info or {}
        f.sector = info.get("sector")
        f.industry = info.get("industry")
        f.market_cap = info.get("marketCap")
        f.pe_ratio = info.get("trailingPE")
        f.pb_ratio = info.get("priceToBook")
        dy = info.get("dividendYield")
        # yfinance sometimes returns dividendYield as decimal (0.018) and sometimes as pct (1.8)
        if dy is not None:
            f.dividend_yield_pct = dy * 100 if dy < 1 else dy
        roe = info.get("returnOnEquity")
        if roe is not None:
            f.return_on_equity_pct = roe * 100 if abs(roe) < 10 else roe
        de = info.get("debtToEquity")
        if de is not None:
            # yfinance returns debt/equity × 100 for some stocks (e.g., 120 for 1.2) — normalize
            f.debt_to_equity = de / 100 if de > 10 else de
        f.data_source = "yfinance"

        # Dividend series
        try:
            divs = ticker.dividends
            if divs is not None and not divs.empty:
                # Group by year
                by_year = {}
                for dt, val in divs.items():
                    year = dt.year
                    by_year[year] = by_year.get(year, 0.0) + float(val)
                years = sorted(by_year.keys())[-6:]  # last 6 years
                f.dividends_last_5y = [by_year[y] for y in years[-5:] if y in by_year]
                # 3-year CAGR
                if len(f.dividends_last_5y) >= 3:
                    earliest = f.dividends_last_5y[-3]
                    latest = f.dividends_last_5y[-1]
                    if earliest > 0:
                        cagr = (latest / earliest) ** (1 / 2) - 1  # 3 years = 2 periods
                        f.div_growth_3y_pct = round(cagr * 100, 2)
                # Consecutive years with non-zero dividend
                consec = 0
                for y in reversed(years):
                    if by_year.get(y, 0) > 0:
                        consec += 1
                    else:
                        break
                f.consecutive_div_years = consec
        except Exception:
            pass
    except Exception as e:
        f.missing_fields.append(f"yfinance-error:{type(e).__name__}")

    # Mark missing fields
    for attr in ("pe_ratio", "pb_ratio", "dividend_yield_pct",
                 "return_on_equity_pct", "debt_to_equity", "div_growth_3y_pct"):
        if getattr(f, attr) is None:
            f.missing_fields.append(attr)
    return f


def stage1_filter(f: Fundamentals, args) -> tuple[bool, list[str]]:
    failures = []
    if f.pe_ratio is None or f.pe_ratio <= 0:
        failures.append("pe_missing_or_negative")
    elif f.pe_ratio > args.max_pe:
        failures.append(f"pe={f.pe_ratio:.1f}>{args.max_pe}")

    if f.pb_ratio is None or f.pb_ratio <= 0:
        failures.append("pb_missing_or_negative")
    elif f.pb_ratio > args.max_pb:
        failures.append(f"pb={f.pb_ratio:.1f}>{args.max_pb}")

    if f.dividend_yield_pct is None:
        failures.append("yield_missing")
    elif f.dividend_yield_pct < args.min_yield:
        failures.append(f"yield={f.dividend_yield_pct:.2f}%<{args.min_yield}%")

    if f.return_on_equity_pct is None:
        failures.append("roe_missing")
    elif f.return_on_equity_pct < args.min_roe:
        failures.append(f"roe={f.return_on_equity_pct:.1f}%<{args.min_roe}%")

    if f.debt_to_equity is None:
        # Only fail if a known non-financial; be lenient
        failures.append("de_missing")
    elif f.debt_to_equity > args.max_de:
        failures.append(f"de={f.debt_to_equity:.2f}>{args.max_de}")

    if f.div_growth_3y_pct is None:
        failures.append("divgrowth_missing")
    elif f.div_growth_3y_pct < args.min_div_growth:
        failures.append(f"divgrowth={f.div_growth_3y_pct:.1f}%<{args.min_div_growth}%")

    return len(failures) == 0, failures


def score_dividend_growth(f: Fundamentals) -> float:
    if f.div_growth_3y_pct is None:
        return 0.0
    dg = f.div_growth_3y_pct
    if dg < 5:
        base = 0
    elif dg < 8:
        base = 40
    elif dg < 12:
        base = 60
    elif dg < 15:
        base = 80
    else:
        base = 100
    # Consecutive dividend years bonus
    bonus = min(10, f.consecutive_div_years)
    return min(100.0, base + bonus)


def score_quality(f: Fundamentals) -> float:
    if f.return_on_equity_pct is None:
        return 0.0
    roe = f.return_on_equity_pct
    if roe < 12:
        base = 0
    elif roe < 15:
        base = 50
    elif roe < 20:
        base = 75
    else:
        base = 100
    de = f.debt_to_equity or 0
    if de > 0.75:
        base -= 20
    elif de > 0.5:
        base -= 10
    return max(0.0, min(100.0, base))


def score_value_sector_normalized(f: Fundamentals, sector_pes: list[float],
                                   sector_pbs: list[float]) -> float:
    if f.pe_ratio is None or f.pb_ratio is None:
        return 0.0
    # Percentile rank within sector (lower = better = higher score)
    pe_percentile = percentile_rank(f.pe_ratio, sector_pes)
    pb_percentile = percentile_rank(f.pb_ratio, sector_pbs)
    # Invert: low percentile (cheap) → high score
    pe_score = (1 - pe_percentile) * 100
    pb_score = (1 - pb_percentile) * 100
    return (pe_score + pb_score) / 2


def score_technical(f: Fundamentals) -> float:
    if f.current_price is None:
        return 0.0
    score = 0
    if f.ma200 is not None and f.current_price > f.ma200:
        score += 50
    if f.ma50 is not None and f.current_price > f.ma50:
        score += 25
    if f.year_high is not None and f.year_high > 0:
        if f.current_price >= f.year_high * 0.85:
            score += 15
        if f.current_price >= f.year_high * 1.0:  # breakout beyond
            score += 10
    return min(100.0, score)


def percentile_rank(value: float, series: list[float]) -> float:
    """Return value's percentile rank in series (0-1)."""
    if not series:
        return 0.5
    sorted_series = sorted(v for v in series if v is not None and v > 0)
    if not sorted_series:
        return 0.5
    below = sum(1 for v in sorted_series if v < value)
    return below / len(sorted_series)


def grade_from_score(score: float) -> str:
    if score >= 80:
        return "A"
    if score >= 65:
        return "B"
    if score >= 50:
        return "C"
    return "D"


def get_universe(client: NSEDataClient, universe_arg: str,
                 include_financials: bool) -> list[str]:
    # If user passes comma-separated symbols
    if "," in universe_arg or (universe_arg and not universe_arg.upper().startswith("NIFTY")):
        raw = [s.strip().upper() for s in universe_arg.split(",") if s.strip()]
        return [s for s in raw if include_financials or s not in FINANCIAL_SYMBOLS]
    # Otherwise try fetching index constituents
    constituents = client.get_index_constituents(universe_arg) or []
    if not constituents:
        print(f"WARNING: could not fetch constituents for {universe_arg}; "
              f"defaulting to Nifty 50 fallback list.", file=sys.stderr)
        constituents = list({
            "RELIANCE", "TCS", "HDFCBANK", "ICICIBANK", "INFY", "HINDUNILVR",
            "ITC", "SBIN", "BHARTIARTL", "KOTAKBANK", "LT", "HCLTECH",
            "AXISBANK", "BAJFINANCE", "ASIANPAINT", "MARUTI", "TITAN",
            "SUNPHARMA", "ULTRACEMCO", "NESTLEIND", "M&M", "WIPRO",
            "POWERGRID", "NTPC", "BAJAJFINSV", "ONGC", "ADANIENT",
            "HDFCLIFE", "JSWSTEEL", "TATAMOTORS", "TATASTEEL", "TECHM",
            "COALINDIA", "HINDALCO", "GRASIM", "INDUSINDBK", "CIPLA",
            "DRREDDY", "BRITANNIA", "DIVISLAB", "SBILIFE", "EICHERMOT",
            "HEROMOTOCO", "BPCL", "UPL", "APOLLOHOSP", "TATACONSUM",
            "BAJAJ-AUTO", "ADANIPORTS", "LTIM",
        })
    if not include_financials:
        constituents = [s for s in constituents if s not in FINANCIAL_SYMBOLS]
    return constituents


def screen(args) -> list[Candidate]:
    client = NSEDataClient()
    universe = get_universe(client, args.universe, args.include_financials)
    print(f"Universe size: {len(universe)} symbols", file=sys.stderr)

    candidates: list[Candidate] = []
    for i, sym in enumerate(universe):
        if i > 0 and i % 25 == 0:
            print(f"  processed {i}/{len(universe)}", file=sys.stderr)
        try:
            f = fetch_fundamentals(sym, client)
        except Exception as e:
            print(f"  {sym}: fetch error {type(e).__name__}: {e}", file=sys.stderr)
            continue
        c = Candidate(fundamentals=f)
        passed, failures = stage1_filter(f, args)
        c.stage1_passed = passed
        c.stage1_failures = failures
        candidates.append(c)

    # Stage 2: score only passers (value score is sector-normalized)
    passers = [c for c in candidates if c.stage1_passed]
    # Build sector benchmark lists
    from collections import defaultdict
    sector_pes: dict[str, list[float]] = defaultdict(list)
    sector_pbs: dict[str, list[float]] = defaultdict(list)
    for c in passers:
        sec = c.fundamentals.sector or "Unknown"
        if c.fundamentals.pe_ratio:
            sector_pes[sec].append(c.fundamentals.pe_ratio)
        if c.fundamentals.pb_ratio:
            sector_pbs[sec].append(c.fundamentals.pb_ratio)

    for c in passers:
        f = c.fundamentals
        sec = f.sector or "Unknown"
        c.dividend_growth_score = score_dividend_growth(f)
        c.quality_score = score_quality(f)
        c.value_score = score_value_sector_normalized(f, sector_pes[sec], sector_pbs[sec])
        c.technical_score = score_technical(f)
        c.composite_score = round(
            0.35 * c.dividend_growth_score
            + 0.30 * c.quality_score
            + 0.20 * c.value_score
            + 0.15 * c.technical_score,
            2,
        )
        c.grade = grade_from_score(c.composite_score)
    passers.sort(key=lambda x: x.composite_score, reverse=True)
    return candidates, passers


def render_markdown(all_candidates: list[Candidate], passers: list[Candidate],
                    top_n: int, args) -> str:
    top = passers[:top_n]
    today = date.today().isoformat()
    lines = []
    lines.append("# Indian Value-Dividend Screener Report")
    lines.append("")
    lines.append(f"**Date:** {today}")
    lines.append(f"**Universe:** {args.universe} ({len(all_candidates)} symbols evaluated)")
    lines.append(f"**Stage 1 passers:** {len(passers)}")
    lines.append(f"**Top candidates shown:** {len(top)}")
    lines.append("")
    lines.append("## Methodology")
    lines.append("")
    lines.append(f"- **Stage 1 filter**: P/E ≤ {args.max_pe}, P/B ≤ {args.max_pb}, yield ≥ {args.min_yield}%, "
                 f"RoE ≥ {args.min_roe}%, D/E ≤ {args.max_de}, 3Y div CAGR ≥ {args.min_div_growth}%")
    lines.append("- **Stage 2 composite**: DivGrowth (35%) + Quality/RoE (30%) + Value/sector-normalized (20%) + Technicals (15%)")
    lines.append("- **Grades**: A ≥ 80, B 65–79, C 50–64, D < 50")
    if not args.include_financials:
        lines.append("- **Banks/NBFCs excluded** (capital structure materially different)")
    lines.append("")

    lines.append("## Top Candidates")
    lines.append("")
    lines.append("| # | Symbol | Sector | Price | P/E | P/B | Yield | RoE | D/E | 3Y DivCAGR | Composite | Grade |")
    lines.append("|---|--------|--------|-------|-----|-----|-------|-----|-----|-----------|-----------|-------|")
    for i, c in enumerate(top, 1):
        f = c.fundamentals
        lines.append(
            f"| {i} | {f.symbol} | {f.sector or '—'} | ₹{(f.current_price or 0):,.2f} | "
            f"{(f.pe_ratio or 0):.1f} | {(f.pb_ratio or 0):.2f} | "
            f"{(f.dividend_yield_pct or 0):.2f}% | {(f.return_on_equity_pct or 0):.1f}% | "
            f"{(f.debt_to_equity or 0):.2f} | {(f.div_growth_3y_pct or 0):.1f}% | "
            f"{c.composite_score:.1f} | **{c.grade}** |"
        )
    lines.append("")

    lines.append("## Per-Candidate Briefs (Top 5)")
    lines.append("")
    for c in top[:5]:
        f = c.fundamentals
        lines.append(f"### {f.symbol} (Grade **{c.grade}**, Score {c.composite_score:.1f})")
        lines.append("")
        lines.append(f"- **Sector / Industry:** {f.sector or '—'} / {f.industry or '—'}")
        lines.append(f"- **Price:** ₹{(f.current_price or 0):,.2f}")
        lines.append(f"- **Valuation:** P/E {(f.pe_ratio or 0):.1f}, P/B {(f.pb_ratio or 0):.2f}")
        lines.append(f"- **Yield:** {(f.dividend_yield_pct or 0):.2f}% | "
                     f"**RoE:** {(f.return_on_equity_pct or 0):.1f}% | "
                     f"**D/E:** {(f.debt_to_equity or 0):.2f}")
        lines.append(f"- **Dividend growth:** 3Y CAGR {(f.div_growth_3y_pct or 0):.1f}%, "
                     f"{f.consecutive_div_years} consecutive years paying dividends")
        lines.append(f"- **Technicals:** MA50 ₹{(f.ma50 or 0):,.2f}, MA200 ₹{(f.ma200 or 0):,.2f}, "
                     f"52w high ₹{(f.year_high or 0):,.2f}, 52w low ₹{(f.year_low or 0):,.2f}")
        lines.append(f"- **Sub-scores:** DivGrowth {c.dividend_growth_score:.0f} | "
                     f"Quality {c.quality_score:.0f} | Value {c.value_score:.0f} | "
                     f"Tech {c.technical_score:.0f}")
        lines.append("")

    # Rejected summary (first 30)
    rejects = [c for c in all_candidates if not c.stage1_passed]
    if rejects:
        lines.append("## Stage 1 Rejections (sample)")
        lines.append("")
        lines.append("| Symbol | Failed thresholds |")
        lines.append("|--------|-------------------|")
        for c in rejects[:30]:
            lines.append(f"| {c.fundamentals.symbol} | {', '.join(c.stage1_failures)} |")
        if len(rejects) > 30:
            lines.append(f"| ... | {len(rejects) - 30} more |")
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("*This screener surfaces candidates for further due diligence — it is not a buy signal. "
                 "Always verify fundamentals via latest annual report, Screener.in, or Tickertape. "
                 "Exit / entry timing should use `indian-technical-analyst` or `indian-stock-analysis`.*")
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Indian Value-Dividend Screener")
    ap.add_argument("--universe", default="NIFTY 500", help="Index name or comma-separated symbols")
    ap.add_argument("--min-yield", type=float, default=1.5)
    ap.add_argument("--max-pe", type=float, default=25.0)
    ap.add_argument("--max-pb", type=float, default=3.0)
    ap.add_argument("--min-roe", type=float, default=12.0)
    ap.add_argument("--max-de", type=float, default=1.0)
    ap.add_argument("--min-div-growth", type=float, default=5.0)
    ap.add_argument("--top-n", type=int, default=20)
    ap.add_argument("--include-financials", action="store_true")
    ap.add_argument("--output-dir", default="reports")
    ap.add_argument("--json", action="store_true")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    all_candidates, passers = screen(args)
    today = date.today().isoformat()
    md_path = output_dir / f"value_dividend_screen_{today}.md"
    md_path.write_text(render_markdown(all_candidates, passers, args.top_n, args), encoding="utf-8")
    print(f"Wrote {md_path}")

    if args.json:
        json_path = output_dir / f"value_dividend_screen_{today}.json"
        payload = {
            "as_of": today,
            "universe": args.universe,
            "total_evaluated": len(all_candidates),
            "stage1_passers": len(passers),
            "top": [asdict(c) for c in passers[:args.top_n]],
        }
        json_path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
        print(f"Wrote {json_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
