"""Weighted composite market-top risk score and risk-zone actions."""

from __future__ import annotations

WEIGHTS = {
    "distribution_days": 0.25,
    "leading_stocks": 0.20,
    "defensive_rotation": 0.15,
    "breadth": 0.15,
    "index_technical": 0.15,
    "sentiment": 0.10,
}


def composite_score(components: dict[str, float]) -> float:
    s = 0.0
    for k, w in WEIGHTS.items():
        s += w * float(components.get(k, 0.0))
    return round(min(100.0, max(0.0, s)), 1)


def risk_zone(score: float) -> tuple[str, str]:
    if score <= 25:
        return "Low", "Topping risk appears limited versus model thresholds. Maintain normal risk budget; keep standard stops and position sizing."
    if score <= 50:
        return "Elevated", "Several late-cycle flags present. Trim gross exposure modestly, raise cash slightly, and avoid aggressive pyramiding. Favor quality and liquidity."
    if score <= 75:
        return "High", "Material distribution or rotation signals. Reduce position sizes, tighten stops, hedge index or raise cash meaningfully. Defer aggressive new longs."
    return "Critical", "Strong convergence of top-risk signals. Prioritize capital preservation: significant cash raise, hedges, and strict risk limits until structure improves."


def build_scorer_output(components: dict[str, dict]) -> dict:
    flat_scores = {k: float(v.get("score", 0.0)) for k, v in components.items()}
    total = composite_score(flat_scores)
    zone, action = risk_zone(total)
    return {
        "component_scores": flat_scores,
        "weights": WEIGHTS,
        "composite_score": total,
        "risk_zone": zone,
        "recommended_action": action,
    }
