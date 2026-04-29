#!/usr/bin/env python3
"""Indian Pair-Trade Screener.

Cointegration-based statistical-arbitrage screener for NSE equities.

Uses shared NSEDataClient for price data; no FMP / FINVIZ dependency.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass, asdict, field
from datetime import date
from itertools import combinations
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
    import numpy as np
    import pandas as pd
except ImportError as e:
    print(f"ERROR: numpy/pandas required: {e}", file=sys.stderr)
    sys.exit(1)

try:
    from statsmodels.tsa.stattools import adfuller
except ImportError:
    print("WARN: statsmodels not installed; ADF cointegration test will be skipped "
          "(install `pip install statsmodels`)", file=sys.stderr)
    adfuller = None


CURATED_SECTOR_PAIRS: dict[str, list[tuple[str, str]]] = {
    "BANK": [
        ("HDFCBANK", "ICICIBANK"),
        ("KOTAKBANK", "AXISBANK"),
        ("SBIN", "BANKBARODA"),
        ("HDFCBANK", "KOTAKBANK"),
        ("ICICIBANK", "AXISBANK"),
        ("PNB", "CANBK"),
    ],
    "IT": [
        ("TCS", "INFY"),
        ("HCLTECH", "WIPRO"),
        ("TECHM", "INFY"),
        ("LTIM", "MPHASIS"),
        ("TCS", "HCLTECH"),
    ],
    "AUTO": [
        ("MARUTI", "TATAMOTORS"),
        ("M&M", "BAJAJ-AUTO"),
        ("HEROMOTOCO", "TVSMOTOR"),
        ("ASHOKLEY", "EICHERMOT"),
        ("MARUTI", "M&M"),
    ],
    "FMCG": [
        ("HINDUNILVR", "ITC"),
        ("DABUR", "MARICO"),
        ("BRITANNIA", "NESTLEIND"),
        ("COLPAL", "EMAMILTD"),
        ("TATACONSUM", "HINDUNILVR"),
    ],
    "METAL": [
        ("TATASTEEL", "JSWSTEEL"),
        ("HINDALCO", "VEDL"),
        ("COALINDIA", "NMDC"),
        ("JINDALSTEL", "SAIL"),
    ],
    "OIL": [
        ("RELIANCE", "ONGC"),
        ("BPCL", "HPCL"),
        ("IOC", "BPCL"),
    ],
    "PHARMA": [
        ("SUNPHARMA", "DRREDDY"),
        ("CIPLA", "LUPIN"),
        ("DIVISLAB", "BIOCON"),
        ("SUNPHARMA", "CIPLA"),
    ],
}

# Approximate allowlist of NSE F&O stocks for short-leg viability check
# (This list is a pragmatic subset. NSE F&O universe is revised periodically.)
FNO_STOCKS: set[str] = {
    "HDFCBANK", "ICICIBANK", "KOTAKBANK", "AXISBANK", "SBIN", "BANKBARODA", "PNB", "CANBK",
    "TCS", "INFY", "HCLTECH", "WIPRO", "TECHM", "LTIM", "MPHASIS",
    "MARUTI", "TATAMOTORS", "M&M", "BAJAJ-AUTO", "HEROMOTOCO", "TVSMOTOR", "ASHOKLEY", "EICHERMOT",
    "HINDUNILVR", "ITC", "DABUR", "MARICO", "BRITANNIA", "NESTLEIND", "COLPAL",
    "TATASTEEL", "JSWSTEEL", "HINDALCO", "VEDL", "COALINDIA", "JINDALSTEL", "SAIL",
    "RELIANCE", "ONGC", "BPCL", "HPCL", "IOC",
    "SUNPHARMA", "DRREDDY", "CIPLA", "LUPIN", "DIVISLAB", "BIOCON",
    "ADANIPORTS", "ADANIENT", "ASIANPAINT", "ULTRACEMCO", "SHREECEM", "LT", "BAJFINANCE",
    "BAJAJFINSV", "HDFCLIFE", "SBILIFE", "ICICIPRULI", "INDUSINDBK", "FEDERALBNK",
    "POWERGRID", "NTPC", "TATAPOWER", "GAIL", "GRASIM",
    "TITAN", "DMART", "TRENT", "PAGEIND",
    "TATACONSUM", "MCDOWELL-N", "UBL", "VBL",
}


@dataclass
class PairResult:
    a: str
    b: str
    n_obs: int
    correlation: float
    hedge_ratio: float
    adf_stat: Optional[float]
    adf_pvalue: Optional[float]
    half_life_days: Optional[float]
    current_zscore: float
    signal: str
    strength: str
    a_in_fno: bool
    b_in_fno: bool
    execution_note: str
    warnings: list[str] = field(default_factory=list)


def fetch_closes(client: NSEDataClient, symbol: str, days: int) -> Optional[pd.Series]:
    rows = client.get_historical_prices(symbol, days=days)
    if not rows:
        return None
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").set_index("date")
    return df["close"].astype(float)


def compute_hedge_ratio(log_a: pd.Series, log_b: pd.Series) -> float:
    """OLS beta of log(A) on log(B)."""
    x = log_b.values
    y = log_a.values
    x_mean = np.mean(x)
    y_mean = np.mean(y)
    cov = np.mean((x - x_mean) * (y - y_mean))
    var = np.mean((x - x_mean) ** 2)
    if var == 0:
        return 1.0
    return float(cov / var)


def adf_spread(spread: pd.Series) -> tuple[Optional[float], Optional[float]]:
    if adfuller is None or len(spread) < 20:
        return None, None
    try:
        stat, pvalue, *_ = adfuller(spread.values, maxlag=12, autolag="AIC")
        return float(stat), float(pvalue)
    except Exception:
        return None, None


def compute_half_life(spread: pd.Series) -> Optional[float]:
    """Half-life of mean reversion from AR(1) of Δspread on lagged spread."""
    try:
        lagged = spread.shift(1).dropna()
        diff = spread.diff().dropna()
        common = diff.index.intersection(lagged.index)
        if len(common) < 20:
            return None
        x = lagged.loc[common].values
        y = diff.loc[common].values
        x_mean = np.mean(x)
        y_mean = np.mean(y)
        var = np.mean((x - x_mean) ** 2)
        cov = np.mean((x - x_mean) * (y - y_mean))
        if var == 0:
            return None
        phi = cov / var  # should be negative for mean-reverting
        if phi >= 0:
            return None
        return float(-math.log(2) / math.log(1 + phi))
    except Exception:
        return None


def signal_from_zscore(z: float, entry: float) -> tuple[str, str]:
    abs_z = abs(z)
    if z <= -entry:
        return "LONG_A_SHORT_B", "Strong" if abs_z > 2.5 else "Moderate"
    if z >= entry:
        return "SHORT_A_LONG_B", "Strong" if abs_z > 2.5 else "Moderate"
    if abs_z >= 1.5:
        return "WATCH", "Light"
    return "NONE", "None"


def execution_note(short_symbol: str) -> str:
    if short_symbol in FNO_STOCKS:
        return (f"{short_symbol} is in NSE F&O — short leg via stock futures "
                "(positional carry allowed).")
    return (f"{short_symbol} is NOT in NSE F&O (best-effort check) — "
            "short leg is intraday-only (square off before 3:20 PM IST) "
            "or swap legs if viable.")


def analyze_pair(a: str, b: str, closes: dict[str, pd.Series], entry_z: float,
                 min_correlation: float) -> Optional[PairResult]:
    if a not in closes or b not in closes:
        return None
    ca = closes[a]
    cb = closes[b]
    joined = pd.concat([ca, cb], axis=1, join="inner").dropna()
    joined.columns = ["A", "B"]
    if len(joined) < 100:
        return None

    log_a = np.log(joined["A"])
    log_b = np.log(joined["B"])
    corr = float(log_a.pct_change().corr(log_b.pct_change()))
    hedge = compute_hedge_ratio(log_a, log_b)
    spread = log_a - hedge * log_b
    rolling_mean = spread.rolling(90).mean()
    rolling_std = spread.rolling(90).std()

    z_today = (spread.iloc[-1] - rolling_mean.iloc[-1]) / rolling_std.iloc[-1] if rolling_std.iloc[-1] > 0 else 0.0
    adf_stat, adf_pv = adf_spread(spread.dropna())
    hl = compute_half_life(spread.dropna())

    warnings: list[str] = []
    if corr < min_correlation:
        warnings.append(f"correlation {corr:.2f} below threshold {min_correlation}")
    if adf_pv is not None and adf_pv > 0.05:
        warnings.append(f"ADF p-value {adf_pv:.3f} > 0.05 (not cointegrated)")
    if hl is None:
        warnings.append("half-life not estimable")
    elif hl > 90:
        warnings.append(f"half-life {hl:.0f} days > 90 (slow mean-reversion)")
    if abs(z_today) > 3:
        warnings.append(f"z-score {z_today:+.2f} beyond |3|; risk of structural break")

    signal, strength = signal_from_zscore(z_today, entry_z)

    # Determine execution note based on the short leg
    if signal == "LONG_A_SHORT_B":
        short_sym = b
    elif signal == "SHORT_A_LONG_B":
        short_sym = a
    else:
        short_sym = b  # default reference
    return PairResult(
        a=a,
        b=b,
        n_obs=len(joined),
        correlation=round(corr, 3),
        hedge_ratio=round(hedge, 4),
        adf_stat=round(adf_stat, 3) if adf_stat is not None else None,
        adf_pvalue=round(adf_pv, 4) if adf_pv is not None else None,
        half_life_days=round(hl, 1) if hl is not None else None,
        current_zscore=round(z_today, 2),
        signal=signal,
        strength=strength,
        a_in_fno=a in FNO_STOCKS,
        b_in_fno=b in FNO_STOCKS,
        execution_note=execution_note(short_sym),
        warnings=warnings,
    )


def resolve_pair_list(args: argparse.Namespace) -> tuple[list[tuple[str, str]], list[str]]:
    """Return (pair_list, universe_symbols). universe_symbols used for deduped data fetch."""
    if args.pair:
        parts = [p.strip().upper() for p in args.pair.split(",") if p.strip()]
        if len(parts) != 2:
            raise ValueError("--pair requires exactly two symbols, comma-separated")
        return [(parts[0], parts[1])], list(set(parts))
    if args.symbols:
        syms = [s.strip().upper() for s in args.symbols.split(",") if s.strip()]
        if len(syms) < 2:
            raise ValueError("--symbols requires at least 2 symbols")
        return list(combinations(syms, 2)), syms
    if args.sector:
        key = args.sector.upper()
        if key not in CURATED_SECTOR_PAIRS:
            raise ValueError(f"Unknown sector key {key}. Supported: {list(CURATED_SECTOR_PAIRS)}")
        pairs = CURATED_SECTOR_PAIRS[key]
        syms: list[str] = []
        for a, b in pairs:
            syms.extend([a, b])
        return pairs, list(set(syms))
    raise ValueError("One of --sector / --symbols / --pair must be provided")


def render_markdown(pairs: list[PairResult], sector_label: str, entry_z: float) -> str:
    today = date.today().isoformat()
    lines = []
    lines.append("# Pair Trade Screen Report")
    lines.append("")
    lines.append(f"**Date:** {today} | **Universe:** {sector_label}")
    lines.append(f"**Entry threshold:** |z| >= {entry_z}")
    lines.append("")
    lines.append("_All short-leg execution defaults to NSE stock futures; cash shorts intraday-only._")
    lines.append("")
    tradable = [p for p in pairs
                if p.signal in ("LONG_A_SHORT_B", "SHORT_A_LONG_B")
                and p.adf_pvalue is not None and p.adf_pvalue < 0.05
                and abs(p.correlation) >= 0.65]
    watches = [p for p in pairs if p.signal == "WATCH"]
    if tradable:
        lines.append("## Tradable Signals")
        lines.append("")
        lines.append("| Pair (A / B) | ρ | β | ADF p | Half-life (d) | z | Signal | Strength |")
        lines.append("|---|---|---|---|---|---|---|---|")
        for p in sorted(tradable, key=lambda x: abs(x.current_zscore), reverse=True):
            hl = f"{p.half_life_days:.0f}" if p.half_life_days is not None else "—"
            adfp = f"{p.adf_pvalue:.3f}" if p.adf_pvalue is not None else "—"
            lines.append(f"| {p.a}/{p.b} | {p.correlation:.2f} | {p.hedge_ratio:.2f} | "
                         f"{adfp} | {hl} | {p.current_zscore:+.2f} | {p.signal} | {p.strength} |")
        lines.append("")
        for p in sorted(tradable, key=lambda x: abs(x.current_zscore), reverse=True):
            lines.append(f"### {p.a} / {p.b}")
            lines.append("")
            lines.append(f"- **Signal:** {p.signal} ({p.strength})")
            lines.append(f"- **Current z:** {p.current_zscore:+.2f} | **ρ:** {p.correlation:.2f} | "
                         f"**β:** {p.hedge_ratio:.2f}")
            lines.append(f"- **Cointegration (ADF):** p={p.adf_pvalue} "
                         f"{'✓ significant' if p.adf_pvalue is not None and p.adf_pvalue < 0.05 else '✗'}")
            lines.append(f"- **Half-life:** {p.half_life_days} trading days" if p.half_life_days else "- **Half-life:** n/a")
            lines.append(f"- **F&O check:** {p.a} {'in' if p.a_in_fno else 'NOT in'} F&O, "
                         f"{p.b} {'in' if p.b_in_fno else 'NOT in'} F&O")
            lines.append(f"- **Execution:** {p.execution_note}")
            lines.append("- **Entry/Exit rules:**")
            lines.append(f"  - Enter when |z| >= {entry_z}")
            lines.append(f"  - Take partial at |z| = 1.0, full at |z| = 0")
            lines.append(f"  - Stop loss if |z| > 3.0 (possible regime break)")
            lines.append(f"  - Time-based exit: {int((p.half_life_days or 60) * 1.5)} trading days max")
            if p.warnings:
                lines.append(f"- **Warnings:** {'; '.join(p.warnings)}")
            lines.append("")
    if watches:
        lines.append("## Watch List (1.5 <= |z| < entry)")
        lines.append("")
        lines.append("| Pair | ρ | z | ADF p | Half-life | Notes |")
        lines.append("|---|---|---|---|---|---|")
        for p in watches:
            hl = f"{p.half_life_days:.0f}" if p.half_life_days is not None else "—"
            adfp = f"{p.adf_pvalue:.3f}" if p.adf_pvalue is not None else "—"
            lines.append(f"| {p.a}/{p.b} | {p.correlation:.2f} | {p.current_zscore:+.2f} | {adfp} | "
                         f"{hl} | {'; '.join(p.warnings) if p.warnings else '—'} |")
        lines.append("")

    # full diagnostic table
    lines.append("## All Pairs Diagnostic")
    lines.append("")
    lines.append("| Pair | n | ρ | β | ADF p | Half-life (d) | z | Signal |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for p in sorted(pairs, key=lambda x: abs(x.current_zscore), reverse=True):
        hl = f"{p.half_life_days:.0f}" if p.half_life_days is not None else "—"
        adfp = f"{p.adf_pvalue:.3f}" if p.adf_pvalue is not None else "—"
        lines.append(f"| {p.a}/{p.b} | {p.n_obs} | {p.correlation:.2f} | {p.hedge_ratio:.2f} | "
                     f"{adfp} | {hl} | {p.current_zscore:+.2f} | {p.signal} |")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("*Transaction cost assumed 0.25% round-trip per leg (brokerage + STT + stamp duty + GST + SEBI). "
                 "Factor into required edge.*")
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Indian Pair Trade Screener")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--sector", help="BANK | IT | AUTO | FMCG | METAL | OIL | PHARMA")
    g.add_argument("--symbols", help="Comma-separated list (will form all pairwise combos)")
    g.add_argument("--pair", help="Exactly two comma-separated symbols")
    ap.add_argument("--lookback-days", type=int, default=504)
    ap.add_argument("--min-correlation", type=float, default=0.65)
    ap.add_argument("--entry-z", type=float, default=2.0)
    ap.add_argument("--output-dir", default="reports")
    ap.add_argument("--json", action="store_true")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    try:
        pair_list, universe = resolve_pair_list(args)
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    client = NSEDataClient()
    closes: dict[str, pd.Series] = {}
    for sym in universe:
        print(f"  fetching {sym}...", file=sys.stderr)
        try:
            series = fetch_closes(client, sym, args.lookback_days)
        except Exception as e:
            print(f"    fetch error: {type(e).__name__}: {e}", file=sys.stderr)
            continue
        if series is None or len(series) < 100:
            print(f"    insufficient data for {sym}", file=sys.stderr)
            continue
        closes[sym] = series

    if len(closes) < 2:
        print("ERROR: not enough symbols with usable data", file=sys.stderr)
        return 1

    results: list[PairResult] = []
    for a, b in pair_list:
        print(f"  analyzing {a}/{b}", file=sys.stderr)
        try:
            r = analyze_pair(a, b, closes, args.entry_z, args.min_correlation)
        except Exception as e:
            print(f"    analysis error: {type(e).__name__}: {e}", file=sys.stderr)
            continue
        if r is not None:
            results.append(r)

    sector_label = args.sector.upper() if args.sector else ("custom" if args.symbols else "single-pair")
    today = date.today().isoformat()
    md = render_markdown(results, sector_label, args.entry_z)
    md_path = output_dir / f"pair_trade_{sector_label}_{today}.md"
    md_path.write_text(md, encoding="utf-8")
    print(f"Wrote {md_path}")

    if args.json:
        j_path = output_dir / f"pair_trade_{sector_label}_{today}.json"
        j_path.write_text(
            json.dumps({"as_of": today, "sector": sector_label, "pairs": [asdict(r) for r in results]},
                       indent=2, default=str),
            encoding="utf-8",
        )
        print(f"Wrote {j_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
