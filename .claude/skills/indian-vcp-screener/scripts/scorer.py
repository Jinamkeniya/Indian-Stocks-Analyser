"""Composite VCP screen score: trend 20%, VCP 30%, volume 15%, pivot 20%, RS 15%."""

from __future__ import annotations

WEIGHTS = {
    "trend_template": 0.20,
    "vcp_pattern": 0.30,
    "volume": 0.15,
    "pivot_proximity": 0.20,
    "relative_strength": 0.15,
}


def composite(components: dict[str, float]) -> float:
    """
    components: keys matching WEIGHTS, each score 0–100.
    Missing keys treated as 0.
    """
    total = 0.0
    for k, w in WEIGHTS.items():
        total += w * float(components.get(k, 0.0))
    return round(min(100.0, max(0.0, total)), 2)


def breakdown(components: dict[str, float]) -> dict:
    parts = {}
    for k, w in WEIGHTS.items():
        s = float(components.get(k, 0.0))
        parts[k] = {"weight": w, "raw_score": s, "weighted": round(w * s, 4)}
    return {
        "composite": composite(components),
        "components": parts,
        "weights": WEIGHTS.copy(),
    }
