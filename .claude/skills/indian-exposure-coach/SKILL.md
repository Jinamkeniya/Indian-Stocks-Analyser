---
name: indian-exposure-coach
description: Generate a one-page Market Posture summary for Indian markets with net exposure ceiling, growth-vs-value bias, participation breadth, and recommendation (NEW_ENTRY_ALLOWED/REDUCE_ONLY/CASH_PRIORITY) by integrating signals from Indian market skills.
---

# Indian Exposure Coach

## Overview

Indian Exposure Coach synthesizes JSON outputs from breadth-chart-analyst, indian-sector-analyst, indian-market-top-detector, indian-ftd-detector, and FII/DII flow data into a single control-plane decision for NSE/BSE portfolios. Answer before stock-level work: how much equity exposure is appropriate now?

## When to Use

- Before initiating new positions to set a net exposure ceiling
- At the start of the trading week to recalibrate gross exposure
- After significant macro events (RBI MPC, major global risk, sharp INR or crude moves)
- When Indian skill outputs conflict and a unified posture is required

## Prerequisites

- Python 3.9+ (stdlib only; `zoneinfo` for IST)
- JSON files from upstream Indian skills (see Workflow Step 1)
- Optional FII/DII file in INR crores (see `scripts/calculate_exposure.py` field names)

## Workflow

### Step 1: Gather Upstream Skill Outputs

Collect the latest JSON from each integrated skill (paths vary by run; use the most recent files under `reports/`).

| Skill | Typical output pattern | Signal |
|-------|------------------------|--------|
| breadth-chart-analyst | `fetch_breadth_csv.py --json` or saved breadth JSON | Nifty 50 breadth %, 8MA/200MA posture |
| indian-sector-analyst | `sector_rotation_YYYY-MM-DD.json` (`--json` + `--save`) | Sector rotation score, risk regime label |
| indian-market-top-detector | `indian_market_top_detector_*.json` | Composite top-risk score (inverted internally) |
| indian-ftd-detector | `ftd_detector_*.json` | Post-FTD quality / structure |
| FII/DII (manual or NSE scrape) | e.g. `fii_dii_flows_*.json` | Net FII/DII in INR crore |

### Step 2: Run Exposure Scoring Engine

From the repository root (or set paths accordingly):

```bash
python3 .claude/skills/indian-exposure-coach/scripts/calculate_exposure.py \
  --breadth reports/breadth_latest.json \
  --sector reports/sector_rotation_2026-03-27.json \
  --top-risk reports/indian_market_top_detector_latest.json \
  --ftd reports/ftd_detector_latest.json \
  --fii-dii reports/fii_dii_flows_latest.json \
  --output-dir reports/
```

Missing inputs reduce confidence and trigger composite haircuts for missing critical inputs; execution still completes when possible.

### Step 3: Interpret the Market Posture Summary

Review generated JSON/Markdown for:

1. **Exposure ceiling** — Maximum suggested equity allocation (0–100%)
2. **Bias** — GROWTH vs VALUE vs DEFENSIVE vs NEUTRAL (Indian sector leadership)
3. **Participation** — BROAD / MODERATE / NARROW from breadth + sector trends
4. **Recommendation** — NEW_ENTRY_ALLOWED, REDUCE_ONLY, or CASH_PRIORITY
5. **Confidence** — HIGH, MEDIUM, LOW from input completeness

### Step 4: Apply Exposure Guidance

| Recommendation | Action |
|----------------|--------|
| NEW_ENTRY_ALLOWED | Proceed with idea generation and sizing within the ceiling |
| REDUCE_ONLY | No new longs; trim into strength |
| CASH_PRIORITY | Prioritise liquidity; avoid new equity risk |

## Output Format

Reports are written as `reports/exposure_posture_YYYY-MM-DD_HHMMSS.json` and `.md` with `generated_at` in IST (`Asia/Kolkata`).

### JSON (illustrative)

```json
{
  "schema_version": "1.0",
  "jurisdiction": "IN",
  "currency_reference": "INR",
  "generated_at": "2026-03-27T09:30:00+05:30",
  "exposure_ceiling_pct": 65,
  "bias": "GROWTH",
  "participation": "MODERATE",
  "recommendation": "NEW_ENTRY_ALLOWED",
  "confidence": "MEDIUM",
  "composite_score": 58.2,
  "component_scores": {
    "sector_score": 72,
    "top_risk_score": 55,
    "breadth_score": 60,
    "ftd_score": 48,
    "fii_dii_score": 65,
    "regime_score": 78
  },
  "inputs_provided": ["sector", "top_risk", "breadth", "ftd", "fii_dii", "regime"],
  "inputs_missing": [],
  "indian_risk_regime_label": "risk-on",
  "rationale": "..."
}
```

## Resources

- `scripts/calculate_exposure.py` — Composite scoring and report writer
- `references/exposure_framework.md` — Weights, scales, thresholds
- `references/regime_exposure_map.md` — Indian regime definitions and baseline exposure bands

## Principles

1. **Safety first** — Incomplete or conflicting inputs bias toward lower exposure and lower confidence
2. **Regime alignment** — Sector-analyst regime sets baseline tone; breadth and top-risk adjust within bounds
3. **Actionable output** — Always emit a clear recommendation, not only scores

After saving a report, run `python3 scripts/send_report_email.py <report-path>` per repository conventions when email is configured.
