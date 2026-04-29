#!/usr/bin/env python3
"""Indian sector rotation analysis using Nifty sectoral indices.

Fetches sectoral index data via openchart/yfinance and produces sector
rankings, risk-regime scoring, overbought/oversold flags, and market-cycle
phase estimation for Indian markets (NSE).

Dependencies: openchart or yfinance (via _shared/nse_data_client.py)
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from dataclasses import dataclass
from datetime import date, datetime

# Add shared module path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "_shared"))
try:
    from nse_data_client import NSEDataClient
except ImportError:
    print("ERROR: nse_data_client.py not found in _shared/", file=sys.stderr)
    sys.exit(1)

SECTORAL_INDICES = {
    "Nifty Bank": "NIFTY BANK",
    "Nifty IT": "NIFTY IT",
    "Nifty Pharma": "NIFTY PHARMA",
    "Nifty FMCG": "NIFTY FMCG",
    "Nifty Auto": "NIFTY AUTO",
    "Nifty Metal": "NIFTY METAL",
    "Nifty Realty": "NIFTY REALTY",
    "Nifty Energy": "NIFTY ENERGY",
    "Nifty Infra": "NIFTY INFRA",
    "Nifty PSU Bank": "NIFTY PSU BANK",
    "Nifty Pvt Bank": "NIFTY PVT BANK",
    "Nifty Media": "NIFTY MEDIA",
    "Nifty Fin Service": "NIFTY FIN SERVICE",
    "Nifty Healthcare": "NIFTY HEALTHCARE",
}

CYCLICAL_SECTORS = [
    "Nifty Bank", "Nifty IT", "Nifty Auto", "Nifty Realty",
    "Nifty Fin Service", "Nifty Infra", "Nifty Pvt Bank",
]
DEFENSIVE_SECTORS = [
    "Nifty FMCG", "Nifty Pharma", "Nifty Healthcare",
]
COMMODITY_SECTORS = [
    "Nifty Metal", "Nifty Energy",
]

OVERBOUGHT_THRESHOLD = 15.0
OVERSOLD_THRESHOLD = -15.0

CYCLE_PHASES = {
    "early": {
        "leaders": ["Nifty Bank", "Nifty Fin Service", "Nifty Auto", "Nifty Realty"],
        "laggards": ["Nifty FMCG", "Nifty Pharma", "Nifty Healthcare"],
    },
    "mid": {
        "leaders": ["Nifty IT", "Nifty Bank", "Nifty Auto", "Nifty Infra"],
        "laggards": ["Nifty FMCG", "Nifty Pharma"],
    },
    "late": {
        "leaders": ["Nifty Metal", "Nifty Energy", "Nifty PSU Bank"],
        "laggards": ["Nifty IT", "Nifty Auto", "Nifty Realty"],
    },
    "recession": {
        "leaders": ["Nifty FMCG", "Nifty Pharma", "Nifty Healthcare", "Nifty IT"],
        "laggards": ["Nifty Bank", "Nifty Auto", "Nifty Realty", "Nifty Metal"],
    },
}


@dataclass
class SectorData:
    sector: str
    current_price: float
    pct_change_1m: float
    pct_change_3m: float
    pct_from_52w_high: float
    trend: str
    ratio: float  # Normalized relative strength (0-1 scale)


def fetch_sector_data(client: NSEDataClient) -> list[SectorData]:
    """Fetch performance data for all Nifty sectoral indices."""
    results = []
    nifty_history = client.get_historical_prices("NIFTY 50", days=260)
    if not nifty_history or len(nifty_history) < 60:
        print("WARNING: Could not fetch Nifty 50 benchmark data", file=sys.stderr)
        return []

    nifty_current = nifty_history[0]["close"]
    nifty_1m = nifty_history[min(21, len(nifty_history) - 1)]["close"]
    nifty_3m = nifty_history[min(63, len(nifty_history) - 1)]["close"]

    for display_name, symbol in SECTORAL_INDICES.items():
        history = client.get_historical_prices(symbol, days=260)
        if not history or len(history) < 22:
            print(f"WARNING: Insufficient data for {display_name}", file=sys.stderr)
            continue

        current = history[0]["close"]
        price_1m = history[min(21, len(history) - 1)]["close"]
        price_3m = history[min(63, len(history) - 1)]["close"]
        high_52w = max(d["high"] for d in history)

        pct_1m = (current - price_1m) / price_1m * 100
        pct_3m = (current - price_3m) / price_3m * 100
        pct_from_high = (current - high_52w) / high_52w * 100

        # Relative strength vs Nifty 50 (1m)
        nifty_1m_ret = (nifty_current - nifty_1m) / nifty_1m * 100
        rs = pct_1m - nifty_1m_ret

        # Trend from 50-day SMA
        sma_50 = sum(d["close"] for d in history[:50]) / 50 if len(history) >= 50 else current
        trend = "up" if current > sma_50 else "down"

        # Normalize ratio to 0-1 (sigmoid-like mapping of relative strength)
        ratio = 1.0 / (1.0 + math.exp(-rs / 5.0))

        results.append(SectorData(
            sector=display_name,
            current_price=round(current, 2),
            pct_change_1m=round(pct_1m, 2),
            pct_change_3m=round(pct_3m, 2),
            pct_from_52w_high=round(pct_from_high, 2),
            trend=trend,
            ratio=round(ratio, 4),
        ))

    return results


def rank_sectors(sectors: list[SectorData]) -> list[dict]:
    sorted_sectors = sorted(sectors, key=lambda s: s.ratio, reverse=True)
    return [
        {
            "rank": i + 1,
            "sector": s.sector,
            "ratio": s.ratio,
            "pct_change_1m": s.pct_change_1m,
            "pct_change_3m": s.pct_change_3m,
            "pct_from_52w_high": s.pct_from_52w_high,
            "trend": s.trend,
        }
        for i, s in enumerate(sorted_sectors)
    ]


def analyze_groups(sectors: list[SectorData]) -> dict:
    sector_map = {s.sector: s for s in sectors}
    cyclical_ratios = [sector_map[n].ratio for n in CYCLICAL_SECTORS if n in sector_map]
    defensive_ratios = [sector_map[n].ratio for n in DEFENSIVE_SECTORS if n in sector_map]
    commodity_ratios = [sector_map[n].ratio for n in COMMODITY_SECTORS if n in sector_map]

    def avg(lst): return sum(lst) / len(lst) if lst else None

    cyclical_avg = avg(cyclical_ratios)
    defensive_avg = avg(defensive_ratios)
    commodity_avg = avg(commodity_ratios)

    if cyclical_avg is None or defensive_avg is None:
        return {"score": 50, "regime": "incomplete data", "cyclical_avg": None, "defensive_avg": None}

    difference = cyclical_avg - defensive_avg
    base_score = _difference_to_score(difference)

    late_cycle_flag = False
    commodity_penalty = 0
    if commodity_avg is not None:
        if commodity_avg > cyclical_avg and commodity_avg > defensive_avg:
            late_cycle_flag = True
            commodity_penalty = -10 if (commodity_avg - max(cyclical_avg, defensive_avg)) > 0.10 else -5

    score = round(min(100, max(0, base_score + commodity_penalty)))
    regime = _score_to_regime(score)

    return {
        "cyclical_avg": round(cyclical_avg, 4),
        "defensive_avg": round(defensive_avg, 4),
        "commodity_avg": round(commodity_avg, 4) if commodity_avg else None,
        "difference": round(difference, 4),
        "score": score,
        "regime": regime,
        "late_cycle_flag": late_cycle_flag,
    }


def identify_overbought_oversold(sectors: list[SectorData]) -> tuple[list[dict], list[dict]]:
    overbought = [{"sector": s.sector, "pct_1m": s.pct_change_1m} for s in sectors if s.pct_change_1m > OVERBOUGHT_THRESHOLD]
    oversold = [{"sector": s.sector, "pct_1m": s.pct_change_1m} for s in sectors if s.pct_change_1m < OVERSOLD_THRESHOLD]
    return overbought, oversold


def analyze_trends(sectors: list[SectorData]) -> dict:
    up = [s.sector for s in sectors if s.trend == "up"]
    down = [s.sector for s in sectors if s.trend == "down"]
    return {"uptrend_count": len(up), "downtrend_count": len(down), "uptrend_sectors": up, "downtrend_sectors": down}


def estimate_cycle_phase(sectors: list[SectorData]) -> dict:
    if not sectors:
        return {"phase": "unknown", "confidence": "low", "scores": {}}

    sorted_by_ratio = sorted(sectors, key=lambda s: s.ratio, reverse=True)
    n = len(sorted_by_ratio)
    top_half = {s.sector for s in sorted_by_ratio[: n // 2 + 1]}
    bottom_half = {s.sector for s in sorted_by_ratio[n // 2:]}
    trend_map = {s.sector: s.trend for s in sectors}

    scores: dict[str, float] = {}
    for phase_name, phase_def in CYCLE_PHASES.items():
        leaders = phase_def["leaders"]
        laggards = phase_def["laggards"]

        leader_hits = sum(1 for s in leaders if s in top_half)
        leader_score = leader_hits / len(leaders) if leaders else 0

        laggard_hits = sum(1 for s in laggards if s in bottom_half)
        laggard_score = laggard_hits / len(laggards) if laggards else 0

        trend_hits = 0
        trend_total = 0
        for s in leaders:
            if s in trend_map:
                trend_total += 1
                if trend_map[s] == "up":
                    trend_hits += 1
        for s in laggards:
            if s in trend_map:
                trend_total += 1
                if trend_map[s] == "down":
                    trend_hits += 1
        trend_score = trend_hits / trend_total if trend_total else 0

        total = leader_score * 0.4 + laggard_score * 0.3 + trend_score * 0.3
        scores[phase_name] = round(total * 100, 1)

    sorted_phases = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    best_phase = sorted_phases[0][0]
    best_score = sorted_phases[0][1]
    second_score = sorted_phases[1][1] if len(sorted_phases) > 1 else 0

    gap = best_score - second_score
    confidence = "high" if gap > 20 else ("moderate" if gap > 10 else "low")

    phase_def = CYCLE_PHASES[best_phase]
    evidence = []
    matched_leaders = [s for s in phase_def["leaders"] if s in top_half]
    matched_laggards = [s for s in phase_def["laggards"] if s in bottom_half]
    if matched_leaders:
        evidence.append(f"Leaders in top ranks: {', '.join(matched_leaders)}")
    if matched_laggards:
        evidence.append(f"Laggards in bottom ranks: {', '.join(matched_laggards)}")

    return {"phase": best_phase, "confidence": confidence, "scores": scores, "evidence": evidence}


def format_human(ranking, groups, overbought, oversold, trends, cycle) -> str:
    lines = [f"# Indian Sector Rotation Analysis — {date.today().isoformat()}", ""]
    lines.append("## Risk Regime")
    lines.append(f"**{groups.get('regime', 'N/A').upper()}** (score: {groups.get('score', 'N/A')}/100)")
    lines.append("")
    if groups.get("cyclical_avg") is not None:
        lines.append(f"- Cyclical avg ratio: {groups['cyclical_avg']}")
        lines.append(f"- Defensive avg ratio: {groups['defensive_avg']}")
        if groups.get("commodity_avg"):
            lines.append(f"- Commodity avg ratio: {groups['commodity_avg']}")
        if groups.get("late_cycle_flag"):
            lines.append("- **Late Cycle Flag**: Commodity sectors leading")
    lines.append("")

    lines.append("## Cycle Phase Estimate")
    lines.append(f"**{cycle.get('phase', 'unknown').title()}** (confidence: {cycle.get('confidence', 'N/A')})")
    lines.append("")
    if cycle.get("scores"):
        for p, s in sorted(cycle["scores"].items(), key=lambda x: x[1], reverse=True):
            marker = " <-" if p == cycle["phase"] else ""
            lines.append(f"- {p.title()}: {s}{marker}")
    lines.append("")
    if cycle.get("evidence"):
        for e in cycle["evidence"]:
            lines.append(f"- {e}")
    lines.append("")

    lines.append("## Sector Ranking")
    lines.append("| Rank | Sector | RS Ratio | 1M % | 3M % | From 52W High | Trend |")
    lines.append("|------|--------|----------|------|------|---------------|-------|")
    for r in ranking:
        lines.append(f"| {r['rank']} | {r['sector']} | {r['ratio']} | {r['pct_change_1m']}% | {r['pct_change_3m']}% | {r['pct_from_52w_high']}% | {r['trend']} |")
    lines.append("")

    lines.append("## Trend Summary")
    lines.append(f"- Uptrending: {trends['uptrend_count']} | Downtrending: {trends['downtrend_count']}")
    lines.append("")

    if overbought or oversold:
        lines.append("## Overbought / Oversold")
        if overbought:
            lines.append("**Overbought** (1M > 15%):")
            for s in overbought:
                lines.append(f"- {s['sector']}: {s['pct_1m']}%")
        if oversold:
            lines.append("**Oversold** (1M < -15%):")
            for s in oversold:
                lines.append(f"- {s['sector']}: {s['pct_1m']}%")
        lines.append("")

    lines.append("---")
    lines.append(f"*Generated: {datetime.now().isoformat(timespec='seconds')}*")
    return "\n".join(lines)


def format_json(ranking, groups, overbought, oversold, trends, cycle) -> str:
    data = {
        "meta": {"generated_at": datetime.now().isoformat(timespec="seconds"), "date": date.today().isoformat()},
        "groups": groups,
        "cycle_phase": cycle,
        "ranking": ranking,
        "overbought": overbought,
        "oversold": oversold,
        "trends": trends,
    }
    return json.dumps(data, indent=2, ensure_ascii=False)


def _difference_to_score(diff: float) -> float:
    if diff > 0.15:
        return min(100, 90 + (diff - 0.15) / 0.10 * 10)
    elif diff > 0.05:
        return 70 + (diff - 0.05) / 0.10 * 19
    elif diff > -0.05:
        return 45 + (diff + 0.05) / 0.10 * 24
    elif diff > -0.15:
        return 20 + (diff + 0.15) / 0.10 * 24
    else:
        return max(0, 19 + (diff + 0.15) / 0.10 * 19)


def _score_to_regime(score: int) -> str:
    if score >= 90:
        return "strong risk-on"
    elif score >= 70:
        return "risk-on"
    elif score >= 45:
        return "balanced"
    elif score >= 20:
        return "defensive tilt"
    else:
        return "strong risk-off"


def main() -> None:
    parser = argparse.ArgumentParser(description="Indian sector rotation analysis (NSE sectoral indices)")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    parser.add_argument("--output-dir", default="reports/", help="Output directory")
    parser.add_argument("--save", action="store_true", help="Save output to file")
    args = parser.parse_args()

    print("Fetching Nifty sectoral index data...", file=sys.stderr)
    client = NSEDataClient()
    sectors = fetch_sector_data(client)

    if not sectors:
        print("ERROR: No sector data available", file=sys.stderr)
        sys.exit(1)

    print(f"Analyzed {len(sectors)} sectors", file=sys.stderr)

    ranking = rank_sectors(sectors)
    groups = analyze_groups(sectors)
    overbought, oversold = identify_overbought_oversold(sectors)
    trends = analyze_trends(sectors)
    cycle = estimate_cycle_phase(sectors)

    if args.json:
        output = format_json(ranking, groups, overbought, oversold, trends, cycle)
    else:
        output = format_human(ranking, groups, overbought, oversold, trends, cycle)

    print(output)

    if args.save:
        os.makedirs(args.output_dir, exist_ok=True)
        ext = ".json" if args.json else ".md"
        filename = f"sector_rotation_{date.today().isoformat()}{ext}"
        filepath = os.path.join(args.output_dir, filename)
        with open(filepath, "w") as f:
            f.write(output)
        print(f"Saved to {filepath}", file=sys.stderr)

    print(f"\nAPI stats: {client.get_api_stats()}", file=sys.stderr)


if __name__ == "__main__":
    main()
