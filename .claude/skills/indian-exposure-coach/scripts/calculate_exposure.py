#!/usr/bin/env python3
"""
Indian Exposure Coach — composite market posture from Indian skill JSON outputs.

IST timestamps, INR crores for FII/DII. Stdlib only.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")

# Composite weights (must sum to 1.0)
WEIGHTS = {
    "sector": 0.25,
    "top_risk": 0.20,
    "breadth": 0.15,
    "ftd": 0.10,
    "fii_dii": 0.15,
    "regime": 0.15,
}

CRITICAL_INPUTS = {"sector", "top_risk", "breadth"}

# Sector analyst regime label -> regime_score (0-100)
REGIME_SCORES = {
    "strong risk-on": 92,
    "risk-on": 78,
    "balanced": 52,
    "defensive tilt": 32,
    "strong risk-off": 12,
}


def _ist_now() -> datetime:
    return datetime.now(IST)


def load_json_file(path: Optional[Path]) -> Optional[dict[str, Any]]:
    if path is None or not path.exists():
        return None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"Warning: Could not load {path}: {e}", file=sys.stderr)
        return None


def _norm_regime(s: str) -> str:
    return " ".join(s.lower().strip().split())


def extract_regime_score_from_sector(data: Optional[dict[str, Any]]) -> Optional[int]:
    if data is None:
        return None
    groups = data.get("groups")
    if not isinstance(groups, dict):
        return None
    if "regime_score" in groups:
        return int(groups["regime_score"])
    label = groups.get("regime")
    if not isinstance(label, str):
        return None
    key = _norm_regime(label)
    if key == "incomplete data":
        return None
    return REGIME_SCORES.get(key, 50)


def extract_regime_label(data: Optional[dict[str, Any]]) -> str:
    if data is None:
        return "Unknown"
    groups = data.get("groups")
    if isinstance(groups, dict) and isinstance(groups.get("regime"), str):
        return groups["regime"]
    return "Unknown"


def extract_sector_score(data: Optional[dict[str, Any]]) -> Optional[int]:
    if data is None:
        return None
    groups = data.get("groups")
    if isinstance(groups, dict) and "score" in groups:
        try:
            return int(max(0, min(100, round(float(groups["score"])))))
        except (TypeError, ValueError):
            return None
    if "sector_score" in data:
        try:
            return int(max(0, min(100, round(float(data["sector_score"])))))
        except (TypeError, ValueError):
            return None
    return None


def extract_breadth_score(data: Optional[dict[str, Any]]) -> Optional[int]:
    if data is None:
        return None
    if "breadth_score" in data:
        return int(max(0, min(100, int(data["breadth_score"]))))
    if "composite_score" in data:
        return int(max(0, min(100, int(data["composite_score"]))))
    b200 = data.get("breadth_200ma")
    b8 = data.get("breadth_8ma")
    if b200 is not None:
        try:
            pct = float(b200)
        except (TypeError, ValueError):
            return None
        # Map Nifty % above 200DMA-style breadth to 0-100 posture score
        if pct >= 62:
            base = 85
        elif pct >= 55:
            base = 70
        elif pct >= 45:
            base = 55
        elif pct >= 35:
            base = 38
        else:
            base = 22
        if data.get("dead_cross") is True:
            base = max(0, base - 12)
        if b8 is not None:
            try:
                b8f = float(b8)
            except (TypeError, ValueError):
                return int(max(0, min(100, base)))
            if b8f >= 73:
                base = min(100, base + 5)
            elif b8f <= 23:
                base = max(0, base - 8)
        return int(max(0, min(100, base)))
    # Legacy US-style fields if ever pasted
    if "ad_ratio" in data and "nh_nl_ratio" in data:
        try:
            ad = float(data["ad_ratio"])
            nh_nl = float(data["nh_nl_ratio"])
        except (TypeError, ValueError):
            return None
        if ad > 1.5 and nh_nl > 3.0:
            return 90
        if ad >= 1.0 and nh_nl >= 1.0:
            return 65
        if ad >= 0.7 and nh_nl >= 0.5:
            return 40
        return 20
    return None


def extract_top_risk_score(data: Optional[dict[str, Any]]) -> Optional[int]:
    """Higher score = lower top risk (safer for new exposure)."""
    if data is None:
        return None
    if "top_risk_score" in data:
        return int(max(0, min(100, int(data["top_risk_score"]))))
    scorer = data.get("scorer")
    if isinstance(scorer, dict) and "composite_score" in scorer:
        try:
            comp = float(scorer["composite_score"])
        except (TypeError, ValueError):
            return None
        return int(max(0, min(100, round(100.0 - comp))))
    if "top_probability" in data:
        try:
            prob = float(data["top_probability"])
        except (TypeError, ValueError):
            return None
        return int(max(0, min(100, round(100.0 - prob))))
    return None


def extract_ftd_score(data: Optional[dict[str, Any]]) -> Optional[int]:
    if data is None:
        return None
    if "ftd_score" in data:
        return int(max(0, min(100, int(data["ftd_score"]))))
    summ = data.get("summary")
    if isinstance(summ, dict):
        q = summ.get("quality_score_conservative_min")
        if q is not None:
            try:
                return int(max(0, min(100, round(float(q)))))
            except (TypeError, ValueError):
                pass
    pf = data.get("post_ftd_health")
    if isinstance(pf, dict):
        scores = []
        for k in ("nifty", "bank_nifty"):
            block = pf.get(k)
            if isinstance(block, dict) and block.get("quality_score") is not None:
                try:
                    scores.append(float(block["quality_score"]))
                except (TypeError, ValueError):
                    pass
        if scores:
            return int(max(0, min(100, round(min(scores)))))
    return None


def _fii_dii_from_net_crore(fii: float, dii: float) -> int:
    """Map net FII (INR Cr) to 0-100; DII provides a support floor."""
    if fii >= 500:
        base = 90
    elif fii >= 100:
        base = 72
    elif fii >= -100:
        base = 50
    elif fii >= -500:
        base = 32
    else:
        base = 15

    if dii >= 3000:
        base = min(100, base + 12)
    elif dii >= 1500:
        base = min(100, base + 7)
    elif dii <= -2000:
        base = max(0, base - 10)

    if fii < -200 and dii > 2000:
        base = max(base, 48)
    return int(max(0, min(100, base)))


def extract_fii_dii_score(data: Optional[dict[str, Any]]) -> Optional[int]:
    if data is None:
        return None
    if "fii_dii_score" in data:
        return int(max(0, min(100, int(data["fii_dii_score"]))))
    if "institutional_score" in data:
        return int(max(0, min(100, int(data["institutional_score"]))))
    if "flow_direction" in data:
        direction = str(data["flow_direction"]).lower().strip()
        mapping = {
            "strong_buying": 90,
            "buying": 70,
            "neutral": 50,
            "selling": 30,
            "strong_selling": 15,
        }
        return mapping.get(direction, 50)

    fii = None
    dii = None
    for fk in ("fii_net_inr_crore", "fii_net_crore", "fii_net_cr", "net_fii_crore"):
        if fk in data:
            try:
                fii = float(data[fk])
            except (TypeError, ValueError):
                pass
            break
    for dk in ("dii_net_inr_crore", "dii_net_crore", "dii_net_cr", "net_dii_crore"):
        if dk in data:
            try:
                dii = float(data[dk])
            except (TypeError, ValueError):
                pass
            break

    if fii is not None:
        if dii is None:
            dii = 0.0
        return _fii_dii_from_net_crore(fii, dii)

    nested = data.get("fii_dii") or data.get("flows")
    if isinstance(nested, dict):
        return extract_fii_dii_score(nested)
    return None


def calculate_composite_score(
    scores: dict[str, Optional[int]],
) -> tuple[float, list[str], list[str]]:
    provided: list[str] = []
    missing: list[str] = []
    weighted_sum = 0.0
    total_weight = 0.0

    for key, weight in WEIGHTS.items():
        sc = scores.get(key)
        if sc is not None:
            weighted_sum += sc * weight
            total_weight += weight
            provided.append(key)
        else:
            missing.append(key)

    if total_weight == 0:
        return 50.0, provided, missing

    composite = weighted_sum / total_weight
    missing_critical = set(missing) & CRITICAL_INPUTS
    haircut = len(missing_critical) * 10
    composite = max(0.0, composite - haircut)
    return composite, provided, missing


def determine_exposure_ceiling(composite: float) -> int:
    if composite >= 80:
        return min(100, int(90 + (composite - 80)))
    if composite >= 65:
        return int(70 + (composite - 65) * 1.3)
    if composite >= 50:
        return int(50 + (composite - 50) * 1.3)
    if composite >= 35:
        return int(30 + (composite - 35) * 1.3)
    if composite >= 20:
        return int(10 + (composite - 20) * 1.3)
    return max(0, int(composite / 2))


def determine_recommendation(
    composite: float, top_risk_score: Optional[int], missing_critical: int
) -> str:
    if composite < 30:
        return "CASH_PRIORITY"
    if top_risk_score is not None and top_risk_score < 25:
        return "CASH_PRIORITY"
    if composite < 50:
        return "REDUCE_ONLY"
    if top_risk_score is not None and top_risk_score < 40:
        return "REDUCE_ONLY"
    if missing_critical >= 2:
        return "REDUCE_ONLY"
    return "NEW_ENTRY_ALLOWED"


def _sector_bias_from_name(name: str) -> Optional[str]:
    n = name.lower()
    if any(x in n for x in ("it", "auto", "media")):
        return "GROWTH"
    if any(
        x in n
        for x in (
            "bank",
            "fin service",
            "metal",
            "energy",
            "infra",
            "realty",
            "psu",
        )
    ):
        return "VALUE"
    if any(x in n for x in ("fmcg", "pharma", "healthcare")):
        return "DEFENSIVE"
    return None


def determine_bias(
    regime_label: str,
    sector_data: Optional[dict[str, Any]],
    fii_dii_data: Optional[dict[str, Any]],
) -> str:
    rl = _norm_regime(regime_label)
    if "strong risk-off" in rl or rl == "strong risk-off":
        return "DEFENSIVE"
    if "defensive tilt" in rl or rl.startswith("defensive"):
        return "DEFENSIVE"

    leader: Optional[str] = None
    if sector_data and isinstance(sector_data.get("ranking"), list) and sector_data["ranking"]:
        first = sector_data["ranking"][0]
        if isinstance(first, dict) and first.get("sector"):
            leader = str(first["sector"])
    if leader:
        b = _sector_bias_from_name(leader)
        if b:
            return b

    if sector_data and isinstance(sector_data.get("groups"), dict):
        g = sector_data["groups"]
        if g.get("late_cycle_flag") and isinstance(g.get("commodity_avg"), (int, float)):
            return "VALUE"

    fs = extract_fii_dii_score(fii_dii_data)
    if fs is not None and fs >= 72 and "risk-on" in rl:
        return "GROWTH"
    if fs is not None and fs <= 35:
        return "DEFENSIVE"

    return "NEUTRAL"


def determine_participation(
    breadth_score: Optional[int], sector_data: Optional[dict[str, Any]]
) -> str:
    broad_breadth = breadth_score is not None and breadth_score >= 50
    up_c = down_c = 0
    if sector_data and isinstance(sector_data.get("trends"), dict):
        t = sector_data["trends"]
        up_c = int(t.get("uptrend_count") or 0)
        down_c = int(t.get("downtrend_count") or 0)
    sector_broad = up_c >= down_c + 2
    sector_ok = up_c >= down_c

    late = False
    if sector_data and isinstance(sector_data.get("groups"), dict):
        late = bool(sector_data["groups"].get("late_cycle_flag"))

    if broad_breadth and sector_broad and not late:
        return "BROAD"
    if (broad_breadth and sector_ok) or (sector_broad and breadth_score is not None and breadth_score >= 40):
        return "MODERATE"
    return "NARROW"


def determine_confidence(provided: list[str], missing: list[str]) -> str:
    n_provided = len(provided)
    missing_critical = len(set(missing) & CRITICAL_INPUTS)
    if n_provided >= 5 and missing_critical == 0:
        return "HIGH"
    if n_provided >= 3 or missing_critical <= 1:
        return "MEDIUM"
    return "LOW"


def generate_rationale(
    exposure_ceiling_pct: int,
    composite: float,
    recommendation: str,
    participation: str,
    regime_label: str,
    scores: dict[str, Optional[int]],
    missing: list[str],
) -> str:
    parts: list[str] = []

    if participation == "BROAD":
        parts.append("Broad participation suggests healthy Indian market internals.")
    elif participation == "NARROW":
        parts.append("Narrow participation points to fragile leadership on NSE.")

    tr = scores.get("top_risk")
    if tr is not None:
        if tr >= 70:
            parts.append("Top-risk model reads as contained versus late-cycle thresholds.")
        elif tr < 40:
            parts.append("Elevated top-risk score warrants defensive posture.")

    rg = scores.get("regime")
    if rg is not None:
        if rg >= 70:
            parts.append("Sector rotation regime is risk-on versus defensives.")
        elif rg < 40:
            parts.append("Sector rotation regime is defensive or risk-off.")

    parts.append(f"Sector risk-regime label: {regime_label}.")

    if missing:
        crit = set(missing) & CRITICAL_INPUTS
        if crit:
            parts.append(
                "Missing critical inputs (" + ", ".join(sorted(crit)) + ") reduces confidence."
            )

    if recommendation == "CASH_PRIORITY":
        parts.append("Capital preservation is the priority for Indian equities.")
    elif recommendation == "REDUCE_ONLY":
        parts.append("Avoid new entries; trim into strength within the risk budget.")
    else:
        parts.append(
            f"New positions may be considered within the {exposure_ceiling_pct}% exposure ceiling."
        )

    return " ".join(parts)


def generate_markdown_report(result: dict[str, Any]) -> str:
    lines = [
        "# Indian Market Posture Summary",
        f"**Generated (IST):** {result['generated_at']} | **Confidence:** {result['confidence']}",
        "",
        f"## Exposure Ceiling: {result['exposure_ceiling_pct']}%",
        "",
        "| Dimension | Score | Status |",
        "|-----------|-------|--------|",
    ]
    status_map = ((70, 101, "Strong"), (50, 70, "Healthy"), (30, 50, "Cautious"), (0, 30, "Weak"))
    comp = result.get("component_scores") or {}
    order = [
        ("sector_score", "Sector rotation"),
        ("top_risk_score", "Top risk (inverted)"),
        ("breadth_score", "Breadth"),
        ("ftd_score", "FTD / follow-through"),
        ("fii_dii_score", "FII/DII flows"),
        ("regime_score", "Risk regime"),
    ]
    for key, label in order:
        score = comp.get(key)
        if score is None:
            continue
        status = "N/A"
        for lo, hi, lab in status_map:
            if lo <= score < hi:
                status = lab
                break
        lines.append(f"| {label} | {score} | {status} |")

    lines.extend(
        [
            "",
            f"## Recommendation: {result['recommendation']}",
            "",
            f"**Bias:** {result['bias']}",
            f"**Participation:** {result['participation']}",
            "",
            "### Rationale",
            result["rationale"],
            "",
        ]
    )
    if result.get("inputs_missing"):
        lines.extend(["### Missing inputs", ", ".join(result["inputs_missing"]), ""])
    return "\n".join(lines)


def _default_output_dir() -> Path:
    p = Path(__file__).resolve()
    for d in [p.parent, *p.parents]:
        if (d / "CLAUDE.md").exists():
            return d / "reports"
    return Path.cwd() / "reports"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Indian market exposure posture from upstream skill JSON files"
    )
    parser.add_argument("--breadth", type=Path, help="Breadth JSON (breadth-chart-analyst)")
    parser.add_argument("--sector", type=Path, help="Sector rotation JSON (indian-sector-analyst)")
    parser.add_argument("--top-risk", type=Path, dest="top_risk", help="Indian market top detector JSON")
    parser.add_argument("--ftd", type=Path, help="Indian FTD detector JSON")
    parser.add_argument("--fii-dii", type=Path, dest="fii_dii", help="FII/DII flows JSON (INR crore)")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Output directory (default: <repo>/reports)",
    )
    parser.add_argument("--json-only", action="store_true", help="Write JSON only")

    args = parser.parse_args()
    out_dir = args.output_dir if args.output_dir is not None else _default_output_dir()

    sector_data = load_json_file(args.sector)
    scores: dict[str, Optional[int]] = {
        "sector": extract_sector_score(sector_data),
        "regime": extract_regime_score_from_sector(sector_data),
        "breadth": extract_breadth_score(load_json_file(args.breadth)),
        "top_risk": extract_top_risk_score(load_json_file(args.top_risk)),
        "ftd": extract_ftd_score(load_json_file(args.ftd)),
        "fii_dii": extract_fii_dii_score(load_json_file(args.fii_dii)),
    }

    composite, provided, missing = calculate_composite_score(scores)
    exposure_ceiling = determine_exposure_ceiling(composite)
    missing_critical = len(set(missing) & CRITICAL_INPUTS)
    recommendation = determine_recommendation(composite, scores["top_risk"], missing_critical)

    regime_label = extract_regime_label(sector_data)
    bias = determine_bias(regime_label, sector_data, load_json_file(args.fii_dii))
    participation = determine_participation(scores["breadth"], sector_data)
    confidence = determine_confidence(provided, missing)

    rationale = generate_rationale(
        exposure_ceiling,
        composite,
        recommendation,
        participation,
        regime_label,
        scores,
        missing,
    )

    now = _ist_now()
    component_scores = {f"{k}_score": v for k, v in scores.items() if v is not None}

    result: dict[str, Any] = {
        "schema_version": "1.0",
        "jurisdiction": "IN",
        "currency_reference": "INR",
        "generated_at": now.isoformat(),
        "exposure_ceiling_pct": exposure_ceiling,
        "bias": bias,
        "participation": participation,
        "recommendation": recommendation,
        "confidence": confidence,
        "composite_score": round(composite, 1),
        "component_scores": component_scores,
        "inputs_provided": provided,
        "inputs_missing": missing,
        "rationale": rationale,
        "indian_risk_regime_label": regime_label,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    ts = now.strftime("%Y-%m-%d_%H%M%S")
    json_path = out_dir / f"exposure_posture_{ts}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"JSON report: {json_path}")

    if not args.json_only:
        md_path = out_dir / f"exposure_posture_{ts}.md"
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(generate_markdown_report(result))
        print(f"Markdown report: {md_path}")

    print(f"\nExposure ceiling: {exposure_ceiling}%")
    print(f"Recommendation: {recommendation}")
    print(f"Bias: {bias}")
    print(f"Confidence: {confidence}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
