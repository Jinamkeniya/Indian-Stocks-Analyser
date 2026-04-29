#!/usr/bin/env python3
"""Indian Portfolio Manager - CSV-based portfolio analyzer.

Reads a holdings CSV, enriches with live prices from NSEDataClient, computes
asset allocation, diversification, risk, performance, per-position
recommendations, and rebalancing guidance. Emits Markdown (+ optional JSON).
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from dataclasses import dataclass, field, asdict
from datetime import date, datetime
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

DEFAULT_BENCHMARK = "NIFTY 50"
STCG_RATE = 0.15
LTCG_RATE = 0.10
LTCG_EXEMPTION_INR = 100_000

# Rough SEBI/AMFI market-cap tiers in INR Crore (simplified; updated half-yearly).
LARGE_CAP_FLOOR_CR = 67_000
MID_CAP_FLOOR_CR = 22_000

# Heuristic sector mapping (fallback when CSV doesn't provide sector).
SECTOR_MAP = {
    # Banking & financials
    "HDFCBANK": "Banking", "ICICIBANK": "Banking", "SBIN": "Banking",
    "KOTAKBANK": "Banking", "AXISBANK": "Banking", "INDUSINDBK": "Banking",
    "FEDERALBNK": "Banking", "BANKBARODA": "Banking", "PNB": "Banking",
    "BAJFINANCE": "Financials", "BAJAJFINSV": "Financials",
    "HDFCLIFE": "Financials", "SBILIFE": "Financials", "ICICIPRULI": "Financials",
    "LICI": "Financials", "CHOLAFIN": "Financials", "MUTHOOTFIN": "Financials",
    # IT
    "TCS": "IT", "INFY": "IT", "WIPRO": "IT", "HCLTECH": "IT",
    "TECHM": "IT", "LTIM": "IT", "PERSISTENT": "IT", "MPHASIS": "IT",
    "COFORGE": "IT",
    # Pharma
    "SUNPHARMA": "Pharma", "DRREDDY": "Pharma", "CIPLA": "Pharma",
    "DIVISLAB": "Pharma", "LUPIN": "Pharma", "AUROPHARMA": "Pharma",
    "TORNTPHARM": "Pharma", "BIOCON": "Pharma", "APOLLOHOSP": "Healthcare",
    # FMCG
    "HINDUNILVR": "FMCG", "ITC": "FMCG", "NESTLEIND": "FMCG",
    "BRITANNIA": "FMCG", "DABUR": "FMCG", "MARICO": "FMCG",
    "GODREJCP": "FMCG", "TATACONSUM": "FMCG", "COLPAL": "FMCG",
    # Auto
    "MARUTI": "Auto", "TATAMOTORS": "Auto", "M&M": "Auto", "BAJAJ-AUTO": "Auto",
    "EICHERMOT": "Auto", "HEROMOTOCO": "Auto", "ASHOKLEY": "Auto",
    "TVSMOTOR": "Auto", "MOTHERSON": "Auto",
    # Metal
    "TATASTEEL": "Metal", "JSWSTEEL": "Metal", "HINDALCO": "Metal",
    "VEDL": "Metal", "COALINDIA": "Metal", "NMDC": "Metal",
    # Energy
    "RELIANCE": "Energy", "ONGC": "Energy", "BPCL": "Energy", "IOC": "Energy",
    "GAIL": "Energy", "NTPC": "Power", "POWERGRID": "Power", "ADANIPOWER": "Power",
    "TATAPOWER": "Power",
    # Cement
    "ULTRACEMCO": "Cement", "SHREECEM": "Cement", "GRASIM": "Cement",
    "ACC": "Cement", "AMBUJACEM": "Cement",
    # Consumer / Paints
    "ASIANPAINT": "Paints", "BERGEPAINT": "Paints", "PIDILITIND": "Chemicals",
    "TITAN": "Consumer Durables", "HAVELLS": "Consumer Durables",
    # Telecom
    "BHARTIARTL": "Telecom", "IDEA": "Telecom",
    # Realty / Infra
    "DLF": "Realty", "GODREJPROP": "Realty", "OBEROIRLTY": "Realty",
    "LT": "Infra", "ADANIPORTS": "Infra", "ADANIENT": "Infra",
}


@dataclass
class Position:
    symbol: str
    quantity: int
    avg_cost: float
    buy_date: Optional[str] = None
    sector: Optional[str] = None
    account_type: Optional[str] = None
    current_price: float = 0.0
    current_value: float = 0.0
    cost_basis: float = 0.0
    unrealized_pnl: float = 0.0
    unrealized_pct: float = 0.0
    portfolio_weight_pct: float = 0.0
    market_cap_tier: str = "Unknown"
    beta: float = 1.0
    volatility: float = 0.0
    ma50_pct: float = 0.0
    ma200_pct: float = 0.0
    trend: str = "Unknown"
    is_long_term: bool = False
    recommendation: str = "HOLD"
    rationale: str = ""


@dataclass
class PortfolioResult:
    as_of: str
    total_value: float
    cash_balance: float
    total_cost_basis: float
    total_unrealized_pnl: float
    total_unrealized_pct: float
    position_count: int
    sector_breakdown: dict[str, float] = field(default_factory=dict)
    market_cap_breakdown: dict[str, float] = field(default_factory=dict)
    hhi: float = 0.0
    top5_concentration_pct: float = 0.0
    top10_concentration_pct: float = 0.0
    largest_position: Optional[str] = None
    largest_position_pct: float = 0.0
    portfolio_beta: float = 1.0
    portfolio_volatility_pct: float = 0.0
    max_drawdown_pct: float = 0.0
    sharpe_ratio: float = 0.0
    var_95_pct: float = 0.0
    benchmark_symbol: str = DEFAULT_BENCHMARK
    benchmark_return_pct: float = 0.0
    alpha_pct: float = 0.0
    winners: int = 0
    losers: int = 0
    positions: list[Position] = field(default_factory=list)
    rebalancing_actions: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _rows_to_positions(rows: list[dict]) -> list[Position]:
    positions: list[Position] = []
    for r in rows:
        sym = (r.get("symbol") or "").strip().upper()
        if not sym:
            continue
        try:
            qty = int(r.get("quantity") or 0)
            avg = float(r.get("avg_cost") or 0.0)
        except (TypeError, ValueError):
            continue
        if qty <= 0 or avg <= 0:
            continue
        positions.append(
            Position(
                symbol=sym,
                quantity=qty,
                avg_cost=avg,
                buy_date=(r.get("buy_date") or None),
                sector=(r.get("sector") or None),
                account_type=(r.get("account_type") or None),
            )
        )
    return positions


def load_holdings(
    source: str = "auto",
    csv_path: Optional[Path] = None,
) -> list[Position]:
    """Load holdings via the unified portfolio source.

    Parameters
    ----------
    source: "auto" | "kite" | "csv" — see kite_client.load_portfolio.
    csv_path: explicit CSV path (used when source == "csv" or as fallback in
        "auto"). When None, kite_client uses portfolios/my_holdings_pm.csv.
    """
    rows = kite_client.load_portfolio(
        no_portfolio=False,
        source=source,
        csv_fallback=csv_path,
    )
    if not rows:
        return []
    return _rows_to_positions(rows)


def infer_sector(symbol: str, provided: Optional[str]) -> str:
    if provided:
        return provided
    return SECTOR_MAP.get(symbol, "Other")


def compute_returns(closes: list[float]) -> list[float]:
    rets = []
    for i in range(1, len(closes)):
        if closes[i - 1] > 0:
            rets.append(math.log(closes[i] / closes[i - 1]))
    return rets


def compute_beta(stock_returns: list[float], bench_returns: list[float]) -> float:
    n = min(len(stock_returns), len(bench_returns))
    if n < 30:
        return 1.0
    sr = stock_returns[-n:]
    br = bench_returns[-n:]
    mean_s = sum(sr) / n
    mean_b = sum(br) / n
    cov = sum((sr[i] - mean_s) * (br[i] - mean_b) for i in range(n)) / n
    var_b = sum((br[i] - mean_b) ** 2 for i in range(n)) / n
    if var_b == 0:
        return 1.0
    return round(cov / var_b, 2)


def compute_max_drawdown(closes_chrono: list[float]) -> float:
    if not closes_chrono:
        return 0.0
    peak = closes_chrono[0]
    max_dd = 0.0
    for price in closes_chrono:
        if price > peak:
            peak = price
        if peak > 0:
            dd = (price - peak) / peak
            if dd < max_dd:
                max_dd = dd
    return round(max_dd * 100, 2)


def compute_var_95(returns: list[float]) -> float:
    if not returns:
        return 0.0
    sorted_rets = sorted(returns)
    idx = max(0, int(len(sorted_rets) * 0.05) - 1)
    return round(sorted_rets[idx] * 100, 2)


def compute_sharpe(returns: list[float], risk_free_rate_pct: float) -> float:
    if len(returns) < 30:
        return 0.0
    mean_daily = sum(returns) / len(returns)
    std_daily = statistics.stdev(returns) if len(returns) > 1 else 0.0
    if std_daily == 0:
        return 0.0
    annual_ret = mean_daily * 252
    annual_std = std_daily * math.sqrt(252)
    rf_daily = risk_free_rate_pct / 100.0
    return round((annual_ret - rf_daily) / annual_std, 2)


def compute_ma_position(closes_chrono: list[float]) -> tuple[float, float, str]:
    if not closes_chrono:
        return 0.0, 0.0, "Unknown"
    current = closes_chrono[-1]
    ma50 = sum(closes_chrono[-50:]) / min(50, len(closes_chrono))
    ma200 = sum(closes_chrono[-200:]) / min(200, len(closes_chrono))
    ma50_pct = round((current - ma50) / ma50 * 100, 2) if ma50 > 0 else 0.0
    ma200_pct = round((current - ma200) / ma200 * 100, 2) if ma200 > 0 else 0.0
    if current > ma50 > ma200:
        trend = "Uptrend"
    elif current < ma50 < ma200:
        trend = "Downtrend"
    else:
        trend = "Sideways"
    return ma50_pct, ma200_pct, trend


def recommend_action(p: Position) -> tuple[str, str]:
    """HOLD / ADD / TRIM / SELL with rationale."""
    reasons = []
    rec = "HOLD"
    weight = p.portfolio_weight_pct

    if weight > 15:
        reasons.append(f"position is {weight:.1f}% of portfolio (>15% concentration threshold)")
        rec = "TRIM"
    if p.unrealized_pct > 50 and p.ma50_pct < 0:
        reasons.append("up >50% but has broken below MA50 (distribution signs)")
        rec = "TRIM"
    if p.unrealized_pct < -20 and p.trend == "Downtrend":
        reasons.append("down >20% with confirmed downtrend (thesis likely broken)")
        rec = "SELL"
    if weight < 2 and p.trend == "Uptrend" and p.unrealized_pct > 5:
        reasons.append("underweight (<2%) in a confirmed uptrend")
        rec = "ADD"
    if not reasons:
        if p.trend == "Uptrend":
            reasons.append(f"holding in uptrend at {weight:.1f}% weight; thesis intact")
        else:
            reasons.append(f"holding at {weight:.1f}% weight; monitor trend")

    return rec, "; ".join(reasons)


def build_rebalancing_actions(result: PortfolioResult) -> list[dict]:
    actions: list[dict] = []
    # Sector concentration
    for sector, pct in result.sector_breakdown.items():
        if pct > 35:
            actions.append({
                "priority": "HIGH",
                "type": "SECTOR_TRIM",
                "sector": sector,
                "current_pct": round(pct, 1),
                "target_pct": 30.0,
                "rationale": f"{sector} sector at {pct:.1f}% exceeds 35% ceiling",
            })
    # Position concentration
    for p in result.positions:
        if p.portfolio_weight_pct > 15:
            actions.append({
                "priority": "HIGH",
                "type": "POSITION_TRIM",
                "symbol": p.symbol,
                "current_pct": round(p.portfolio_weight_pct, 1),
                "target_pct": 10.0,
                "rationale": f"{p.symbol} at {p.portfolio_weight_pct:.1f}% exceeds 15% single-position ceiling",
                "tax_impact": estimate_tax_impact(p, trim_fraction=(p.portfolio_weight_pct - 10) / p.portfolio_weight_pct),
            })
    # Cash deployment
    if result.total_value > 0:
        cash_pct = result.cash_balance / result.total_value * 100
        if cash_pct > 10:
            actions.append({
                "priority": "MEDIUM",
                "type": "CASH_DEPLOY",
                "cash_pct": round(cash_pct, 1),
                "cash_inr": round(result.cash_balance, 0),
                "rationale": f"Cash is {cash_pct:.1f}% of portfolio (>10% idle)",
            })
    # Sort by priority
    priority_rank = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    actions.sort(key=lambda a: priority_rank.get(a.get("priority", "LOW"), 3))
    return actions


def estimate_tax_impact(p: Position, trim_fraction: float) -> dict:
    """Rough STCG/LTCG tax estimate on a proposed trim."""
    shares_to_sell = p.quantity * trim_fraction
    proceeds = shares_to_sell * p.current_price
    cost = shares_to_sell * p.avg_cost
    gain = proceeds - cost
    if gain <= 0:
        return {"gain_inr": round(gain, 0), "tax_inr": 0.0, "regime": "Loss"}
    if p.is_long_term:
        # LTCG 10% above Rs 1L annual exemption (tracked portfolio-wide, here per-position estimate)
        taxable = max(0, gain - LTCG_EXEMPTION_INR)
        tax = taxable * LTCG_RATE
        return {"gain_inr": round(gain, 0), "tax_inr": round(tax, 0), "regime": "LTCG"}
    else:
        tax = gain * STCG_RATE
        return {"gain_inr": round(gain, 0), "tax_inr": round(tax, 0), "regime": "STCG"}


def is_long_term(buy_date_str: Optional[str]) -> bool:
    if not buy_date_str:
        return False
    try:
        bd = datetime.strptime(buy_date_str, "%Y-%m-%d").date()
    except ValueError:
        return False
    days_held = (date.today() - bd).days
    return days_held >= 365


def compute_hhi(weights_pct: list[float]) -> float:
    """HHI on decimal fractions; returns 0-10000 (sum of squared percentages)."""
    return round(sum(w * w for w in weights_pct), 1)


def classify_sizing_tier(symbol: str) -> str:
    """Proxy for market-cap tier using Nifty 50 / Next 50 membership."""
    nifty50 = {
        "RELIANCE", "TCS", "HDFCBANK", "ICICIBANK", "INFY", "HINDUNILVR", "ITC",
        "SBIN", "BHARTIARTL", "KOTAKBANK", "LT", "HCLTECH", "AXISBANK", "BAJFINANCE",
        "ASIANPAINT", "MARUTI", "TITAN", "SUNPHARMA", "ULTRACEMCO", "NESTLEIND",
        "M&M", "WIPRO", "POWERGRID", "NTPC", "BAJAJFINSV", "ONGC", "ADANIENT",
        "HDFCLIFE", "JSWSTEEL", "TATAMOTORS", "TATASTEEL", "TECHM", "COALINDIA",
        "HINDALCO", "GRASIM", "INDUSINDBK", "CIPLA", "DRREDDY", "BRITANNIA",
        "DIVISLAB", "SBILIFE", "EICHERMOT", "HEROMOTOCO", "BPCL", "UPL",
        "APOLLOHOSP", "TATACONSUM", "BAJAJ-AUTO", "ADANIPORTS", "LTIM",
    }
    if symbol in nifty50:
        return "Large-cap"
    return "Mid/Small-cap"


def analyze(cash_balance: float, benchmark: str,
            top_positions: int, risk_free_rate_pct: float,
            source: str = "auto",
            csv_path: Optional[Path] = None) -> PortfolioResult:
    positions = load_holdings(source=source, csv_path=csv_path)
    if not positions:
        raise ValueError(
            f"No valid positions loaded (source={source}). "
            f"If using Kite, verify .env credentials and run scripts/kite_setup.py. "
            f"If using CSV, check the path."
        )

    client = NSEDataClient()
    result = PortfolioResult(
        as_of=date.today().isoformat(),
        total_value=0.0,
        cash_balance=cash_balance,
        total_cost_basis=0.0,
        total_unrealized_pnl=0.0,
        total_unrealized_pct=0.0,
        position_count=len(positions),
        benchmark_symbol=benchmark,
    )

    # Benchmark series for beta and relative-return calc
    bench_history = client.get_historical_prices(benchmark, days=400)
    bench_closes_chrono: list[float] = []
    if bench_history:
        bench_closes_chrono = [r["close"] for r in sorted(bench_history, key=lambda x: x["date"])]
    bench_returns = compute_returns(bench_closes_chrono)

    # Benchmark 252-trading-day return
    if len(bench_closes_chrono) >= 252:
        result.benchmark_return_pct = round(
            (bench_closes_chrono[-1] / bench_closes_chrono[-252] - 1) * 100, 2
        )

    # Portfolio daily returns (weighted sum)
    all_position_return_series: list[list[float]] = []
    position_weights_for_port_series: list[float] = []

    # Enrich each position
    for p in positions:
        p.sector = infer_sector(p.symbol, p.sector)
        p.market_cap_tier = classify_sizing_tier(p.symbol)
        p.is_long_term = is_long_term(p.buy_date)

        history = client.get_historical_prices(p.symbol, days=400)
        if not history:
            result.warnings.append(f"No price data for {p.symbol}; using avg_cost as current price")
            p.current_price = p.avg_cost
        else:
            latest = history[0]
            p.current_price = float(latest["close"])
            closes_chrono = [r["close"] for r in sorted(history, key=lambda x: x["date"])]
            p.ma50_pct, p.ma200_pct, p.trend = compute_ma_position(closes_chrono)
            stock_rets = compute_returns(closes_chrono)
            p.volatility = round(statistics.stdev(stock_rets) * math.sqrt(252) * 100, 2) if len(stock_rets) > 1 else 0.0
            p.beta = compute_beta(stock_rets, bench_returns)
            all_position_return_series.append(stock_rets)

        p.cost_basis = p.quantity * p.avg_cost
        p.current_value = p.quantity * p.current_price
        p.unrealized_pnl = p.current_value - p.cost_basis
        p.unrealized_pct = round(p.unrealized_pnl / p.cost_basis * 100, 2) if p.cost_basis > 0 else 0.0

        result.total_value += p.current_value
        result.total_cost_basis += p.cost_basis

    result.total_value += cash_balance
    result.total_unrealized_pnl = sum(p.unrealized_pnl for p in positions)
    result.total_unrealized_pct = round(
        result.total_unrealized_pnl / result.total_cost_basis * 100, 2
    ) if result.total_cost_basis > 0 else 0.0

    # Portfolio weights
    equity_value = result.total_value - cash_balance
    for p in positions:
        p.portfolio_weight_pct = round(p.current_value / result.total_value * 100, 2) if result.total_value > 0 else 0.0
        position_weights_for_port_series.append(p.current_value / equity_value if equity_value > 0 else 0.0)

    # Sector and market-cap breakdowns
    sec_buckets: dict[str, float] = {}
    mc_buckets: dict[str, float] = {}
    for p in positions:
        sec_buckets[p.sector or "Other"] = sec_buckets.get(p.sector or "Other", 0.0) + p.portfolio_weight_pct
        mc_buckets[p.market_cap_tier] = mc_buckets.get(p.market_cap_tier, 0.0) + p.portfolio_weight_pct
    result.sector_breakdown = {k: round(v, 2) for k, v in sorted(sec_buckets.items(), key=lambda x: -x[1])}
    result.market_cap_breakdown = {k: round(v, 2) for k, v in sorted(mc_buckets.items(), key=lambda x: -x[1])}

    # Concentration
    sorted_positions = sorted(positions, key=lambda x: x.current_value, reverse=True)
    weights_pct = [p.portfolio_weight_pct for p in sorted_positions]
    result.hhi = compute_hhi(weights_pct)
    result.top5_concentration_pct = round(sum(weights_pct[:5]), 2)
    result.top10_concentration_pct = round(sum(weights_pct[:10]), 2)
    if sorted_positions:
        result.largest_position = sorted_positions[0].symbol
        result.largest_position_pct = sorted_positions[0].portfolio_weight_pct

    # Portfolio beta (weighted)
    total_equity_weight = sum(p.current_value for p in positions)
    if total_equity_weight > 0:
        result.portfolio_beta = round(
            sum(p.beta * p.current_value for p in positions) / total_equity_weight, 2
        )

    # Build portfolio return series (aligned on benchmark dates)
    if all_position_return_series and bench_returns:
        min_len = min(len(s) for s in all_position_return_series)
        min_len = min(min_len, len(bench_returns))
        if min_len >= 30:
            port_rets: list[float] = []
            for i in range(-min_len, 0):
                r = 0.0
                tot_w = 0.0
                for series, w in zip(all_position_return_series, position_weights_for_port_series):
                    if len(series) >= min_len:
                        r += series[i] * w
                        tot_w += w
                port_rets.append(r / tot_w if tot_w > 0 else 0.0)
            result.portfolio_volatility_pct = round(
                statistics.stdev(port_rets) * math.sqrt(252) * 100, 2
            ) if len(port_rets) > 1 else 0.0
            result.sharpe_ratio = compute_sharpe(port_rets, risk_free_rate_pct)
            result.var_95_pct = compute_var_95(port_rets)
            # Drawdown on reconstructed equity curve
            equity = [1.0]
            for r in port_rets:
                equity.append(equity[-1] * math.exp(r))
            result.max_drawdown_pct = compute_max_drawdown(equity)

    if result.benchmark_return_pct != 0:
        result.alpha_pct = round(result.total_unrealized_pct - result.benchmark_return_pct, 2)

    # Winners / losers
    result.winners = sum(1 for p in positions if p.unrealized_pnl > 0)
    result.losers = sum(1 for p in positions if p.unrealized_pnl < 0)

    # Per-position recommendations
    for p in sorted_positions[:top_positions]:
        p.recommendation, p.rationale = recommend_action(p)
    for p in sorted_positions[top_positions:]:
        p.recommendation = "HOLD"
        p.rationale = "Outside top positions for detailed review"

    result.positions = sorted_positions
    result.rebalancing_actions = build_rebalancing_actions(result)
    return result


def render_markdown(result: PortfolioResult) -> str:
    lines: list[str] = []
    lines.append("# Portfolio Analysis Report")
    lines.append("")
    lines.append(f"**Report Date:** {result.as_of}")
    lines.append(f"**Benchmark:** {result.benchmark_symbol}")
    lines.append(f"**Portfolio Value:** ₹{result.total_value:,.0f} (cash ₹{result.cash_balance:,.0f})")
    lines.append(f"**Total Unrealized P&L:** ₹{result.total_unrealized_pnl:,.0f} ({result.total_unrealized_pct:+.2f}%)")
    lines.append(f"**Positions:** {result.position_count} | **Winners:** {result.winners} | **Losers:** {result.losers}")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Executive Summary")
    lines.append("")
    summary_bullets = []
    # Overall health
    if result.total_unrealized_pct > 10:
        summary_bullets.append(f"Portfolio is up {result.total_unrealized_pct:+.2f}% (healthy unrealized gains).")
    elif result.total_unrealized_pct < -5:
        summary_bullets.append(f"Portfolio is down {result.total_unrealized_pct:+.2f}% — review position thesis.")
    else:
        summary_bullets.append(f"Portfolio flat at {result.total_unrealized_pct:+.2f}%.")
    # Beta
    if result.portfolio_beta > 1.2:
        summary_bullets.append(f"Beta {result.portfolio_beta:.2f} indicates higher-than-market volatility.")
    elif result.portfolio_beta < 0.8:
        summary_bullets.append(f"Beta {result.portfolio_beta:.2f} indicates defensive positioning.")
    else:
        summary_bullets.append(f"Beta {result.portfolio_beta:.2f} is broadly market-like.")
    # Concentration
    if result.largest_position_pct > 15:
        summary_bullets.append(
            f"Concentration risk: {result.largest_position} at {result.largest_position_pct:.1f}% exceeds 15%."
        )
    # Alpha
    if result.alpha_pct != 0:
        direction = "ahead of" if result.alpha_pct > 0 else "behind"
        summary_bullets.append(f"Portfolio is {abs(result.alpha_pct):+.2f}% {direction} {result.benchmark_symbol}.")
    # Rebalancing
    if result.rebalancing_actions:
        high = sum(1 for a in result.rebalancing_actions if a.get("priority") == "HIGH")
        summary_bullets.append(f"{len(result.rebalancing_actions)} rebalancing action(s) suggested ({high} high-priority).")
    for b in summary_bullets:
        lines.append(f"- {b}")
    lines.append("")
    if result.warnings:
        lines.append("**Data warnings:**")
        for w in result.warnings:
            lines.append(f"- {w}")
        lines.append("")

    # Holdings Overview
    lines.append("---")
    lines.append("")
    lines.append("## Holdings Overview")
    lines.append("")
    lines.append("| # | Symbol | Qty | Avg Cost | Price | Value (₹) | Weight | P&L % | Sector |")
    lines.append("|---|--------|-----|----------|-------|-----------|--------|-------|--------|")
    for i, p in enumerate(result.positions, 1):
        lines.append(
            f"| {i} | {p.symbol} | {p.quantity:,} | ₹{p.avg_cost:,.2f} | ₹{p.current_price:,.2f} | "
            f"₹{p.current_value:,.0f} | {p.portfolio_weight_pct:.2f}% | {p.unrealized_pct:+.2f}% | {p.sector} |"
        )
    lines.append("")

    # Asset Allocation
    lines.append("---")
    lines.append("")
    lines.append("## Asset Allocation")
    lines.append("")
    lines.append("### Sector Breakdown")
    lines.append("")
    lines.append("| Sector | Weight % |")
    lines.append("|--------|---------|")
    for s, w in result.sector_breakdown.items():
        lines.append(f"| {s} | {w:.2f}% |")
    lines.append("")
    lines.append("### Market-Cap Tier")
    lines.append("")
    lines.append("| Tier | Weight % |")
    lines.append("|------|---------|")
    for t, w in result.market_cap_breakdown.items():
        lines.append(f"| {t} | {w:.2f}% |")
    lines.append("")

    # Diversification
    lines.append("---")
    lines.append("")
    lines.append("## Diversification Analysis")
    lines.append("")
    lines.append(f"- **HHI (sum of squared position % weights):** {result.hhi:.1f}")
    lines.append(f"- **Top 5 concentration:** {result.top5_concentration_pct:.2f}%")
    lines.append(f"- **Top 10 concentration:** {result.top10_concentration_pct:.2f}%")
    lines.append(f"- **Largest position:** {result.largest_position} ({result.largest_position_pct:.2f}%)")
    lines.append("")
    if result.hhi > 2500:
        lines.append("- **Concentration risk: HIGH** (HHI > 2500)")
    elif result.hhi > 1500:
        lines.append("- **Concentration risk: MODERATE** (HHI 1500-2500)")
    else:
        lines.append("- **Concentration risk: LOW** (HHI < 1500)")
    lines.append("")

    # Risk
    lines.append("---")
    lines.append("")
    lines.append("## Risk Assessment")
    lines.append("")
    lines.append(f"- **Portfolio Beta (vs {result.benchmark_symbol}):** {result.portfolio_beta:.2f}")
    lines.append(f"- **Annualized Volatility:** {result.portfolio_volatility_pct:.2f}%")
    lines.append(f"- **Sharpe Ratio:** {result.sharpe_ratio:.2f}")
    lines.append(f"- **Max Drawdown (252d reconstructed):** {result.max_drawdown_pct:.2f}%")
    lines.append(f"- **Daily VaR 95%:** {result.var_95_pct:.2f}% (one-day worst 5% case)")
    lines.append("")

    # Performance
    lines.append("---")
    lines.append("")
    lines.append("## Performance Review")
    lines.append("")
    lines.append(f"- **Portfolio unrealized return:** {result.total_unrealized_pct:+.2f}%")
    lines.append(f"- **{result.benchmark_symbol} (trailing ~252 trading days):** {result.benchmark_return_pct:+.2f}%")
    lines.append(f"- **Alpha vs benchmark:** {result.alpha_pct:+.2f}%")
    top_gainers = sorted(result.positions, key=lambda x: x.unrealized_pct, reverse=True)[:5]
    top_losers = sorted(result.positions, key=lambda x: x.unrealized_pct)[:5]
    lines.append("")
    lines.append("### Top 5 Gainers")
    lines.append("")
    lines.append("| Symbol | P&L % | Value (₹) |")
    lines.append("|--------|-------|-----------|")
    for p in top_gainers:
        lines.append(f"| {p.symbol} | {p.unrealized_pct:+.2f}% | ₹{p.current_value:,.0f} |")
    lines.append("")
    lines.append("### Top 5 Losers")
    lines.append("")
    lines.append("| Symbol | P&L % | Value (₹) |")
    lines.append("|--------|-------|-----------|")
    for p in top_losers:
        lines.append(f"| {p.symbol} | {p.unrealized_pct:+.2f}% | ₹{p.current_value:,.0f} |")
    lines.append("")

    # Per-Position Analysis
    lines.append("---")
    lines.append("")
    lines.append("## Position Analysis (Top Holdings)")
    lines.append("")
    for p in result.positions[:10]:
        tax_flag = "LTCG" if p.is_long_term else "STCG"
        lines.append(f"### {p.symbol} ({p.portfolio_weight_pct:.2f}% of portfolio)")
        lines.append("")
        lines.append(f"- **Value:** ₹{p.current_value:,.0f} at ₹{p.current_price:,.2f} (cost ₹{p.avg_cost:,.2f}, {p.unrealized_pct:+.2f}%)")
        lines.append(f"- **Sector / Tier:** {p.sector} / {p.market_cap_tier}")
        lines.append(f"- **Technical:** {p.trend} (MA50 {p.ma50_pct:+.2f}%, MA200 {p.ma200_pct:+.2f}%)")
        lines.append(f"- **Risk:** Beta {p.beta:.2f}, Vol {p.volatility:.1f}%")
        lines.append(f"- **Tax regime on sale:** {tax_flag}" + (f" (held {p.buy_date})" if p.buy_date else ""))
        lines.append(f"- **Recommendation:** **{p.recommendation}** — {p.rationale}")
        lines.append("")

    # Rebalancing
    lines.append("---")
    lines.append("")
    lines.append("## Rebalancing Recommendations")
    lines.append("")
    if not result.rebalancing_actions:
        lines.append("No rebalancing required. Portfolio is within concentration and allocation thresholds.")
    else:
        for a in result.rebalancing_actions:
            lines.append(f"### [{a.get('priority')}] {a.get('type')}")
            lines.append("")
            for k, v in a.items():
                if k in ("priority", "type"):
                    continue
                if isinstance(v, dict):
                    lines.append(f"- **{k}:** " + ", ".join(f"{kk}={vv}" for kk, vv in v.items()))
                else:
                    lines.append(f"- **{k}:** {v}")
            lines.append("")

    # Action items
    lines.append("---")
    lines.append("")
    lines.append("## Action Items")
    lines.append("")
    lines.append("**Immediate:**")
    for a in result.rebalancing_actions:
        if a.get("priority") == "HIGH":
            summary = a.get("type", "").replace("_", " ").title()
            target = a.get("symbol") or a.get("sector") or ""
            lines.append(f"- [ ] {summary} — {target}: {a.get('rationale', '')}")
    lines.append("")
    lines.append("**Monitoring:**")
    for p in result.positions:
        if p.recommendation in ("TRIM", "SELL"):
            lines.append(f"- [ ] Watch {p.symbol} for exit execution ({p.recommendation})")
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("*This report is for informational purposes only and is not investment advice. "
                 "Tax calculations are estimates; consult a tax professional for specific guidance.*")
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Indian Portfolio Manager")
    ap.add_argument(
        "--source",
        choices=("auto", "kite", "csv"),
        default="auto",
        help="Portfolio source: auto (Kite then CSV fallback), kite (Kite only), csv (CSV only). Default: auto.",
    )
    ap.add_argument(
        "--holdings-csv",
        default=None,
        help="Path to holdings CSV. Used when --source=csv or as fallback in auto mode. "
             "Defaults to portfolios/my_holdings_pm.csv.",
    )
    ap.add_argument(
        "--no-portfolio",
        action="store_true",
        help="Skip portfolio loading entirely. This skill requires a portfolio so it will exit cleanly.",
    )
    ap.add_argument("--cash-balance", type=float, default=0.0, help="Cash balance in INR")
    ap.add_argument("--benchmark", default=DEFAULT_BENCHMARK, help=f"Benchmark index (default {DEFAULT_BENCHMARK})")
    ap.add_argument("--top-positions", type=int, default=10, help="Top N positions for deep dive")
    ap.add_argument("--risk-free-rate", type=float, default=6.5, help="Annualized India T-bill rate in percent")
    ap.add_argument("--output-dir", default="reports", help="Output directory")
    ap.add_argument("--json", action="store_true", help="Also emit JSON output")
    return ap.parse_args()


def main() -> int:
    args = parse_args()

    if args.no_portfolio:
        print(
            "indian-portfolio-manager requires a portfolio to analyze. "
            "Skipping (no-portfolio mode). Use indian-investment-advisor for "
            "generic idea generation without holdings.",
            file=sys.stderr,
        )
        return 0

    csv_path: Optional[Path] = None
    if args.holdings_csv:
        csv_path = Path(args.holdings_csv).expanduser().resolve()
        if args.source == "csv" and not csv_path.is_file():
            print(f"ERROR: holdings CSV not found at {csv_path}", file=sys.stderr)
            return 1
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        result = analyze(
            cash_balance=args.cash_balance,
            benchmark=args.benchmark,
            top_positions=args.top_positions,
            risk_free_rate_pct=args.risk_free_rate,
            source=args.source,
            csv_path=csv_path,
        )
    except Exception as e:
        print(f"ERROR: analysis failed: {e}", file=sys.stderr)
        return 1

    today = result.as_of
    md_path = output_dir / f"portfolio_analysis_{today}.md"
    md_path.write_text(render_markdown(result), encoding="utf-8")
    print(f"Wrote {md_path}")

    if args.json:
        json_path = output_dir / f"portfolio_analysis_{today}.json"
        serializable = {
            **{k: v for k, v in asdict(result).items() if k != "positions"},
            "positions": [asdict(p) for p in result.positions],
        }
        json_path.write_text(json.dumps(serializable, indent=2, default=str), encoding="utf-8")
        print(f"Wrote {json_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
