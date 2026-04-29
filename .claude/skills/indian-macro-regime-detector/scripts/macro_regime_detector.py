#!/usr/bin/env python3
"""Indian Macro Regime Detector.

Analyzes 6 cross-asset components on Indian markets to classify the current
macro regime (Concentration / Broadening / Contraction / Inflationary /
Transitional) and recommend structural positioning bias.

Data is fetched via _shared/nse_data_client.py. No API key required.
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


# --- Symbol candidates (best-available, with fallbacks) ---
NIFTY_50 = "NIFTY 50"
NIFTY_50_EQW = "NIFTY50 EQUAL WEIGHT"  # may not resolve via openchart; yfinance fallback: NIFTY50EQL.NS
NIFTY_NEXT_50 = "NIFTY NEXT 50"
NIFTY_MIDCAP_100 = "NIFTY MIDCAP 100"
NIFTY_SMLCAP_250 = "NIFTY SMLCAP 250"
NIFTY_AUTO = "NIFTY AUTO"
NIFTY_FMCG = "NIFTY FMCG"
NIFTY_BANK = "NIFTY BANK"
NIFTY_CONS_DURABLES = "NIFTY CONSUMPTION"  # consumer durables not directly broken out; use consumption
INDIA_VIX = "INDIA VIX"


@dataclass
class ComponentResult:
    name: str
    value: Optional[float]
    score: int
    interpretation: str
    data_quality: str  # "good" | "partial" | "missing"


@dataclass
class RegimeResult:
    as_of: str
    regime: str
    confidence: str  # "high" | "medium" | "low"
    composite_score: int
    components: list[ComponentResult] = field(default_factory=list)
    positioning_bias: dict = field(default_factory=dict)
    watch_triggers: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


# ------------- Component calculators -------------

def _pct_change(series_chrono: list[float], lookback: int) -> Optional[float]:
    if len(series_chrono) < lookback + 1:
        return None
    return (series_chrono[-1] / series_chrono[-lookback - 1] - 1) * 100


def _ratio_series(num: list[float], den: list[float]) -> list[float]:
    n = min(len(num), len(den))
    return [num[-n + i] / den[-n + i] for i in range(n) if den[-n + i] != 0]


def _slope(series: list[float], window: int) -> float:
    """Simple linear slope per period over the last `window` observations, normalized by series mean."""
    if len(series) < window or window < 2:
        return 0.0
    y = series[-window:]
    x = list(range(window))
    mean_x = sum(x) / window
    mean_y = sum(y) / window
    num = sum((x[i] - mean_x) * (y[i] - mean_y) for i in range(window))
    den = sum((x[i] - mean_x) ** 2 for i in range(window))
    if den == 0 or mean_y == 0:
        return 0.0
    return num / den / mean_y * 100  # % per period


def component_concentration(client: NSEDataClient, lookback: int) -> ComponentResult:
    """Nifty 50 Equal Weight vs Nifty 50. Rising ratio = broadening; falling = concentration."""
    eqw = client.get_historical_prices(NIFTY_50_EQW, days=lookback)
    base = client.get_historical_prices(NIFTY_50, days=lookback)
    if not eqw or not base:
        # Fallback proxy: Nifty Next 50 vs Nifty 50
        eqw = client.get_historical_prices(NIFTY_NEXT_50, days=lookback)
        quality = "partial"
        note = "Using Nifty Next 50 as a proxy for broader-than-top-10 participation."
    else:
        quality = "good"
        note = ""
    if not eqw or not base:
        return ComponentResult("Equity Concentration", None, 0,
                               "Data unavailable.", "missing")
    eqw_chrono = [r["close"] for r in sorted(eqw, key=lambda x: x["date"])]
    base_chrono = [r["close"] for r in sorted(base, key=lambda x: x["date"])]
    ratio = _ratio_series(eqw_chrono, base_chrono)
    if len(ratio) < 60:
        return ComponentResult("Equity Concentration", None, 0,
                               "Insufficient history.", "missing")
    slope_60d = _slope(ratio, 60)
    latest_ratio = ratio[-1]
    if slope_60d > 1.0:
        score = 2
        interp = f"Breadth broadening strongly (ratio slope +{slope_60d:.2f}%/period); risk-on signal."
    elif slope_60d > 0.3:
        score = 1
        interp = f"Mild broadening (ratio slope +{slope_60d:.2f}%)."
    elif slope_60d < -1.0:
        score = -2
        interp = f"Sharp concentration (ratio slope {slope_60d:.2f}%); a few mega-caps carrying index."
    elif slope_60d < -0.3:
        score = -1
        interp = f"Mild concentration (ratio slope {slope_60d:.2f}%)."
    else:
        score = 0
        interp = f"Flat breadth (ratio slope {slope_60d:.2f}%)."
    if note:
        interp = note + " " + interp
    return ComponentResult("Equity Concentration", round(latest_ratio, 4), score, interp, quality)


def component_yield_curve(client: NSEDataClient, lookback: int) -> ComponentResult:
    """India 10Y-2Y G-Sec spread proxy.

    yfinance symbols for G-Sec yields are not reliably available; we use a
    qualitative proxy: banking sector trend vs Nifty (a flat/inverted curve
    typically pressures net interest margins). If direct yield data is
    present, use it; otherwise rely on the proxy and flag.
    """
    # Try yfinance ^INDG10YR / ^INDG02YR
    ten = client.get_historical_prices("^INDG10YR", days=lookback)
    two = client.get_historical_prices("^INDG02YR", days=lookback)
    if ten and two:
        ten_chrono = [r["close"] for r in sorted(ten, key=lambda x: x["date"])]
        two_chrono = [r["close"] for r in sorted(two, key=lambda x: x["date"])]
        n = min(len(ten_chrono), len(two_chrono))
        spread = [ten_chrono[-n + i] - two_chrono[-n + i] for i in range(n)]
        if len(spread) < 60:
            return ComponentResult("Yield Curve (10Y-2Y)", None, 0,
                                   "Insufficient yield history.", "missing")
        latest = spread[-1]
        slope_60d = _slope(spread, 60)
        if latest < 0:
            score = -2
            interp = f"Inverted curve ({latest:+.2f}pp); historically precedes slowdowns."
        elif latest < 0.3:
            score = -1
            interp = f"Flat curve (+{latest:.2f}pp); contraction risk."
        elif latest > 1.2 and slope_60d > 0:
            score = 2
            interp = f"Steepening curve (+{latest:.2f}pp, rising); recovery / risk-on."
        elif latest > 0.8:
            score = 1
            interp = f"Normal positive slope (+{latest:.2f}pp)."
        else:
            score = 0
            interp = f"Moderate slope (+{latest:.2f}pp)."
        return ComponentResult("Yield Curve (10Y-2Y G-Sec)", round(latest, 3), score, interp, "good")
    # Proxy using Bank Nifty / Nifty 50 trend
    bn = client.get_historical_prices(NIFTY_BANK, days=lookback)
    n50 = client.get_historical_prices(NIFTY_50, days=lookback)
    if not bn or not n50:
        return ComponentResult("Yield Curve (proxy)", None, 0,
                               "Yield and proxy data unavailable.", "missing")
    bn_chrono = [r["close"] for r in sorted(bn, key=lambda x: x["date"])]
    n50_chrono = [r["close"] for r in sorted(n50, key=lambda x: x["date"])]
    ratio = _ratio_series(bn_chrono, n50_chrono)
    slope_60d = _slope(ratio, 60)
    if slope_60d > 1.0:
        score = 1
        interp = f"Proxy: Bank Nifty outperforming (+{slope_60d:.2f}%/period) suggests NIM-friendly curve."
    elif slope_60d < -1.0:
        score = -1
        interp = f"Proxy: Bank Nifty underperforming ({slope_60d:.2f}%/period) suggests curve flattening pressure."
    else:
        score = 0
        interp = f"Proxy: Bank Nifty relative flat ({slope_60d:+.2f}%)."
    return ComponentResult("Yield Curve (proxy via Bank Nifty)", round(ratio[-1], 4), score,
                           interp + " [using Bank Nifty/Nifty proxy; direct G-Sec data missing]", "partial")


def component_credit_stress(client: NSEDataClient, lookback: int) -> ComponentResult:
    """Credit stress proxy using India VIX spike persistence."""
    vix = client.get_historical_prices(INDIA_VIX, days=lookback)
    if not vix:
        return ComponentResult("Credit Stress (VIX proxy)", None, 0,
                               "VIX data unavailable.", "missing")
    vix_chrono = [r["close"] for r in sorted(vix, key=lambda x: x["date"])]
    if len(vix_chrono) < 60:
        return ComponentResult("Credit Stress (VIX proxy)", None, 0,
                               "Insufficient history.", "missing")
    mean_60 = sum(vix_chrono[-60:]) / 60
    latest = vix_chrono[-1]
    days_above_20 = sum(1 for v in vix_chrono[-60:] if v > 20)
    if latest > 25 or days_above_20 > 20:
        score = -2
        interp = f"Elevated stress: VIX={latest:.1f}, {days_above_20}/60 days above 20. Risk-off."
    elif latest > 18:
        score = -1
        interp = f"Mildly elevated: VIX={latest:.1f} (60d avg {mean_60:.1f})."
    elif latest < 12:
        score = 2
        interp = f"Complacency / low stress: VIX={latest:.1f}. Risk-on (but watch for spike setups)."
    elif latest < 15:
        score = 1
        interp = f"Low stress: VIX={latest:.1f}."
    else:
        score = 0
        interp = f"Neutral stress: VIX={latest:.1f}."
    return ComponentResult("Credit Stress (India VIX proxy)", round(latest, 2), score,
                           interp + " [proxy — direct corporate bond spreads unavailable]", "partial")


def component_size_factor(client: NSEDataClient, lookback: int) -> ComponentResult:
    """Nifty Smallcap 250 / Nifty 50 ratio. Rising = risk-on."""
    sml = client.get_historical_prices(NIFTY_SMLCAP_250, days=lookback)
    if not sml:
        sml = client.get_historical_prices(NIFTY_MIDCAP_100, days=lookback)
        quality = "partial"
        note = "Using Nifty Midcap 100 as small-cap proxy."
    else:
        quality = "good"
        note = ""
    n50 = client.get_historical_prices(NIFTY_50, days=lookback)
    if not sml or not n50:
        return ComponentResult("Size Factor", None, 0,
                               "Data unavailable.", "missing")
    sml_chrono = [r["close"] for r in sorted(sml, key=lambda x: x["date"])]
    n50_chrono = [r["close"] for r in sorted(n50, key=lambda x: x["date"])]
    ratio = _ratio_series(sml_chrono, n50_chrono)
    if len(ratio) < 60:
        return ComponentResult("Size Factor", None, 0,
                               "Insufficient history.", "missing")
    slope_60d = _slope(ratio, 60)
    if slope_60d > 1.5:
        score = 2
        interp = f"Small/mid-caps leading strongly (+{slope_60d:.2f}%/period); classic risk-on."
    elif slope_60d > 0.5:
        score = 1
        interp = f"Small/mid-caps mildly leading (+{slope_60d:.2f}%)."
    elif slope_60d < -1.5:
        score = -2
        interp = f"Small/mid-caps underperforming sharply ({slope_60d:.2f}%); risk-off flight to large."
    elif slope_60d < -0.5:
        score = -1
        interp = f"Small/mid-caps mildly lagging ({slope_60d:.2f}%)."
    else:
        score = 0
        interp = f"No clear size preference ({slope_60d:+.2f}%)."
    if note:
        interp = note + " " + interp
    return ComponentResult("Size Factor (Smallcap 250 / Nifty 50)", round(ratio[-1], 4), score, interp, quality)


def component_equity_bond_corr(client: NSEDataClient, lookback: int) -> ComponentResult:
    """Equity-bond correlation over 90d rolling window."""
    n50 = client.get_historical_prices(NIFTY_50, days=lookback)
    # Try bond proxy via GOVRATEGS.NS or similar; fall back to INDG10YR inversion (yield up = bond down)
    bond = client.get_historical_prices("GOVRATEGS.NS", days=lookback) or \
           client.get_historical_prices("^INDG10YR", days=lookback)
    if not n50 or not bond:
        return ComponentResult("Equity-Bond Correlation", None, 0,
                               "Data unavailable.", "missing")
    n50_chrono = [r["close"] for r in sorted(n50, key=lambda x: x["date"])]
    bond_chrono = [r["close"] for r in sorted(bond, key=lambda x: x["date"])]
    n = min(len(n50_chrono), len(bond_chrono))
    if n < 100:
        return ComponentResult("Equity-Bond Correlation", None, 0,
                               "Insufficient history.", "missing")
    eq_rets = []
    bd_rets = []
    for i in range(1, n):
        if n50_chrono[-n + i - 1] > 0 and bond_chrono[-n + i - 1] > 0:
            eq_rets.append(math.log(n50_chrono[-n + i] / n50_chrono[-n + i - 1]))
            bd_rets.append(math.log(bond_chrono[-n + i] / bond_chrono[-n + i - 1]))
    w = 90
    if len(eq_rets) < w:
        return ComponentResult("Equity-Bond Correlation", None, 0,
                               "Insufficient returns.", "missing")
    eq_w = eq_rets[-w:]
    bd_w = bd_rets[-w:]
    mean_e = sum(eq_w) / w
    mean_b = sum(bd_w) / w
    cov = sum((eq_w[i] - mean_e) * (bd_w[i] - mean_b) for i in range(w)) / w
    std_e = statistics.stdev(eq_w) if w > 1 else 0.0
    std_b = statistics.stdev(bd_w) if w > 1 else 0.0
    corr = cov / (std_e * std_b) if std_e > 0 and std_b > 0 else 0.0
    if corr < -0.3:
        score = 1
        interp = f"Healthy negative correlation ({corr:.2f}); bonds diversifying equity — normal regime."
    elif corr > 0.3:
        score = -2
        interp = f"Positive correlation ({corr:.2f}); stocks and bonds moving together — inflationary regime signature."
    else:
        score = 0
        interp = f"Weak correlation ({corr:.2f})."
    return ComponentResult("Equity-Bond Correlation (90d)", round(corr, 3), score, interp, "partial")


def component_cyc_vs_def(client: NSEDataClient, lookback: int) -> ComponentResult:
    """(Nifty Auto + Consumption) / Nifty FMCG. Rising = cyclicals leading = risk-on."""
    auto = client.get_historical_prices(NIFTY_AUTO, days=lookback)
    cons = client.get_historical_prices(NIFTY_CONS_DURABLES, days=lookback)
    fmcg = client.get_historical_prices(NIFTY_FMCG, days=lookback)
    if not auto or not fmcg:
        return ComponentResult("Cyclical-Defensive Rotation", None, 0,
                               "Data unavailable.", "missing")
    auto_chrono = [r["close"] for r in sorted(auto, key=lambda x: x["date"])]
    fmcg_chrono = [r["close"] for r in sorted(fmcg, key=lambda x: x["date"])]
    if cons:
        cons_chrono = [r["close"] for r in sorted(cons, key=lambda x: x["date"])]
        n = min(len(auto_chrono), len(cons_chrono), len(fmcg_chrono))
        cyc = [(auto_chrono[-n + i] + cons_chrono[-n + i]) / 2 for i in range(n)]
    else:
        cons_chrono = None
        n = min(len(auto_chrono), len(fmcg_chrono))
        cyc = [auto_chrono[-n + i] for i in range(n)]
    den = [fmcg_chrono[-n + i] for i in range(n)]
    ratio = _ratio_series(cyc, den)
    if len(ratio) < 60:
        return ComponentResult("Cyclical-Defensive Rotation", None, 0,
                               "Insufficient history.", "missing")
    slope_60d = _slope(ratio, 60)
    if slope_60d > 1.5:
        score = 2
        interp = f"Cyclicals strongly leading (+{slope_60d:.2f}%/period); risk-on / early-to-mid cycle."
    elif slope_60d > 0.5:
        score = 1
        interp = f"Cyclicals mildly leading (+{slope_60d:.2f}%)."
    elif slope_60d < -1.5:
        score = -2
        interp = f"Defensives strongly leading ({slope_60d:.2f}%/period); risk-off / late-cycle."
    elif slope_60d < -0.5:
        score = -1
        interp = f"Defensives mildly leading ({slope_60d:.2f}%)."
    else:
        score = 0
        interp = f"No clear cyclical/defensive preference ({slope_60d:+.2f}%)."
    return ComponentResult("Cyclical-Defensive Rotation", round(ratio[-1], 4), score, interp, "good" if cons_chrono else "partial")


# ------------- Regime classification -------------

REGIMES = ["Concentration", "Broadening", "Contraction", "Inflationary", "Transitional"]


def classify_regime(components: list[ComponentResult]) -> tuple[str, str, int, dict, list[str]]:
    """Return (regime, confidence, composite_score, positioning_bias, watch_triggers)."""
    by_name = {c.name: c for c in components}

    comp_score = sum(c.score for c in components)
    eq_bond = by_name.get("Equity-Bond Correlation (90d)")
    size = by_name.get("Size Factor (Smallcap 250 / Nifty 50)") or by_name.get("Size Factor")
    if size is None:
        # find anything starting with Size Factor
        size = next((c for c in components if c.name.startswith("Size Factor")), None)
    cyc = by_name.get("Cyclical-Defensive Rotation")
    conc = next((c for c in components if c.name.startswith("Equity Concentration")), None)
    yc = next((c for c in components if c.name.startswith("Yield Curve")), None)
    credit = by_name.get("Credit Stress (India VIX proxy)")

    # Regime rules (priority order)
    # 1. Inflationary: positive equity-bond corr + cyclicals/commodities leading
    if eq_bond and eq_bond.score == -2 and cyc and cyc.score > 0:
        regime = "Inflationary"
    # 2. Broadening: positive size + positive concentration + positive cyc
    elif size and size.score > 0 and conc and conc.score > 0 and cyc and cyc.score > 0:
        regime = "Broadening"
    # 3. Contraction: flat/negative yield curve + rising credit stress + defensives leading
    elif yc and yc.score <= 0 and credit and credit.score <= -1 and cyc and cyc.score < 0:
        regime = "Contraction"
    # 4. Concentration: negative concentration + flat size + flat cyc
    elif conc and conc.score < 0 and (size is None or size.score <= 0):
        regime = "Concentration"
    else:
        regime = "Transitional"

    # Confidence based on component agreement
    scores = [c.score for c in components if c.score != 0]
    if len(scores) >= 4:
        same_direction = sum(1 for s in scores if (s > 0) == (comp_score > 0))
        if same_direction >= len(scores) - 1:
            confidence = "high"
        elif same_direction >= len(scores) * 0.6:
            confidence = "medium"
        else:
            confidence = "low"
    else:
        confidence = "low"

    bias = POSITIONING_BIAS[regime]
    triggers = WATCH_TRIGGERS[regime]
    return regime, confidence, comp_score, bias, triggers


POSITIONING_BIAS = {
    "Concentration": {
        "equity_pct": "50-70%",
        "large_cap_pct": "70-85%",
        "mid_cap_pct": "10-20%",
        "small_cap_pct": "5-10%",
        "sector_tilt": "Quality large-caps (Nifty 50 leaders); avoid mid/small-caps; watch for breakouts as a regime-change signal",
        "hedging": "Consider Nifty OTM puts on any >3% single-day rally into known resistance",
    },
    "Broadening": {
        "equity_pct": "80-95%",
        "large_cap_pct": "45-55%",
        "mid_cap_pct": "25-35%",
        "small_cap_pct": "15-25%",
        "sector_tilt": "Cyclicals (auto, metals, capital goods, private banks, realty); add mid/small-cap growth",
        "hedging": "Minimal — use trailing stops, keep cash for opportunistic adds",
    },
    "Contraction": {
        "equity_pct": "30-50%",
        "large_cap_pct": "85-95%",
        "mid_cap_pct": "5-10%",
        "small_cap_pct": "0-5%",
        "sector_tilt": "Defensives (FMCG, pharma, utilities, PSU large-cap banks); raise cash; consider gold/G-Sec allocation",
        "hedging": "Nifty PUT options; staged exits; defer new longs",
    },
    "Inflationary": {
        "equity_pct": "60-75%",
        "large_cap_pct": "55-65%",
        "mid_cap_pct": "20-30%",
        "small_cap_pct": "10-20%",
        "sector_tilt": "Energy (Reliance, ONGC), metals (Tata Steel, JSW), select FMCG pricing power (HUL, Nestle), real assets; underweight duration-sensitive IT",
        "hedging": "Commodity-linked equity hedges; watch crude and INR",
    },
    "Transitional": {
        "equity_pct": "50-70%",
        "large_cap_pct": "65-75%",
        "mid_cap_pct": "15-25%",
        "small_cap_pct": "5-15%",
        "sector_tilt": "Balanced mix; avoid concentrating; add to proven leaders only; keep dry powder",
        "hedging": "Selective hedges; raise 5-10% cash vs your baseline",
    },
}


WATCH_TRIGGERS = {
    "Concentration": [
        "Equal-weight / cap-weight ratio turns up for 2+ consecutive months (breadth broadening)",
        "Smallcap 250 / Nifty 50 ratio breaks out above 200-day SMA",
        "India VIX stays <15 for 30+ days with broad participation",
    ],
    "Broadening": [
        "Smallcap leadership reversal: Smallcap 250 vs Nifty 50 breaks below 50DMA for 10+ sessions",
        "Cyclicals vs FMCG ratio rolls over for 60 days",
        "India VIX spike > 20 with sustained volume",
    ],
    "Contraction": [
        "First follow-through day signal (check `indian-ftd-detector`)",
        "Yield curve re-steepening from inverted / flat",
        "Credit stress proxy (VIX) back below 15 sustainably",
    ],
    "Inflationary": [
        "Equity-bond correlation turns negative sustainably",
        "Commodity leadership reversal (metals/energy lagging for 60+ days)",
        "RBI pivot signal / INR stabilization",
    ],
    "Transitional": [
        "Any 3+ components move to the same direction (convergence signals next regime)",
        "Single-day >2% Nifty move with volume (regime-change catalyst)",
        "RBI MPC surprise, Union Budget day, major geopolitical event",
    ],
}


# ------------- Reporting -------------

def render_markdown(result: RegimeResult) -> str:
    lines: list[str] = []
    lines.append("# Indian Macro Regime Report")
    lines.append("")
    lines.append(f"**As of:** {result.as_of}")
    lines.append(f"**Current Regime:** **{result.regime}** (confidence: {result.confidence})")
    lines.append(f"**Composite Score:** {result.composite_score:+d} (sum of 6 components, each scored −2 to +2)")
    lines.append("")
    lines.append("## Executive Summary")
    lines.append("")
    lines.append(f"The Indian market is in a **{result.regime}** regime based on 6 cross-asset signals.")
    lines.append("")
    lines.append(f"- Composite score: {result.composite_score:+d} (from {sum(1 for c in result.components if c.score != 0)} active components)")
    lines.append(f"- Confidence: {result.confidence}")
    lines.append(f"- Recommended equity exposure: {result.positioning_bias.get('equity_pct', 'n/a')}")
    lines.append("")
    if result.warnings:
        lines.append("**Data quality warnings:**")
        for w in result.warnings:
            lines.append(f"- {w}")
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## Component Breakdown")
    lines.append("")
    lines.append("| # | Component | Value | Score | Interpretation |")
    lines.append("|---|-----------|-------|-------|----------------|")
    for i, c in enumerate(result.components, 1):
        val = f"{c.value:.4f}" if isinstance(c.value, (int, float)) else "n/a"
        lines.append(f"| {i} | {c.name} | {val} | {c.score:+d} | {c.interpretation} |")
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## Positioning Bias")
    lines.append("")
    for k, v in result.positioning_bias.items():
        lines.append(f"- **{k.replace('_', ' ').title()}:** {v}")
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## Regime-Change Watch Triggers")
    lines.append("")
    for t in result.watch_triggers:
        lines.append(f"- {t}")
    lines.append("")
    lines.append("*Recheck this skill weekly or after any significant macro event (RBI MPC, Budget, large India VIX spike).*")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("*Structural regime assessment — complementary to tactical `indian-sector-analyst`, `indian-market-top-detector`, and `indian-ftd-detector`.*")
    return "\n".join(lines)


def detect(lookback: int) -> RegimeResult:
    client = NSEDataClient()
    components = [
        component_concentration(client, lookback),
        component_yield_curve(client, lookback),
        component_credit_stress(client, lookback),
        component_size_factor(client, lookback),
        component_equity_bond_corr(client, lookback),
        component_cyc_vs_def(client, lookback),
    ]
    regime, confidence, composite, bias, triggers = classify_regime(components)
    warnings = []
    for c in components:
        if c.data_quality == "missing":
            warnings.append(f"{c.name}: data unavailable")
        elif c.data_quality == "partial":
            warnings.append(f"{c.name}: using proxy data (reduced precision)")
    return RegimeResult(
        as_of=date.today().isoformat(),
        regime=regime,
        confidence=confidence,
        composite_score=composite,
        components=components,
        positioning_bias=bias,
        watch_triggers=triggers,
        warnings=warnings,
    )


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Indian Macro Regime Detector")
    ap.add_argument("--lookback-days", type=int, default=400)
    ap.add_argument("--output-dir", default="reports")
    ap.add_argument("--json", action="store_true")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    result = detect(args.lookback_days)
    md_path = output_dir / f"macro_regime_{result.as_of}.md"
    md_path.write_text(render_markdown(result), encoding="utf-8")
    print(f"Wrote {md_path}")
    if args.json:
        json_path = output_dir / f"macro_regime_{result.as_of}.json"
        serializable = {
            **{k: v for k, v in asdict(result).items() if k != "components"},
            "components": [asdict(c) for c in result.components],
        }
        json_path.write_text(json.dumps(serializable, indent=2, default=str), encoding="utf-8")
        print(f"Wrote {json_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
