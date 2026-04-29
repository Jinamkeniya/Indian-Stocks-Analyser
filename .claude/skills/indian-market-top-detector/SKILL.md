---
name: indian-market-top-detector
description: Detect market top and late-cycle risk signals for Indian equities (Nifty 50, Bank Nifty) using a six-component model—O'Neil-style distribution days on both indices, breadth divergence, defensive vs offensive sector rotation, index technical structure (MA stack, failed rallies, lower highs), leading sector deterioration, and sentiment (India VIX, NSE put/call ratio, FII flows). Use when the user asks about Indian market tops, distribution days, late-cycle warnings, risk of correction, or composite topping scores for NSE indices. Run scripts/market_top_detector.py then present JSON/MD results. References: references/market_top_methodology.md, references/distribution_day_guide.md, references/historical_tops.md. All data via NSE through the shared NSEDataClient; outputs use INR and IST timestamps.
---

# Indian Market Top Detector

## Overview

This skill scores **late-cycle / market-top risk** for Indian benchmarks (Nifty 50 and Bank Nifty) using six components aligned with classical distribution analysis and India-specific context. Outputs are in **INR** where prices appear, with timestamps in **IST**.

## When to Use

- User asks whether the Indian market is forming a top, is extended, or shows distribution.
- User wants **Nifty 50** or **Bank Nifty** risk scores, distribution-day counts, or defensive rotation signals.
- User requests a **systematic checklist** (not a single indicator) for topping risk.

## Prerequisites

- Python 3.10+ with dependencies used by the shared client: `openchart`, `yfinance`, `requests` (see `../../_shared/nse_data_client.py`).
- Network access to NSE (session cookies / APIs may be rate-limited).

## Workflow

1. Run the detector script from the repository root (or any cwd; paths are configurable):

   ```bash
   python3 .claude/skills/indian-market-top-detector/scripts/market_top_detector.py --output-dir reports/
   ```

2. Optional flags:
   - **`--history-days`**: default **80** (matches distribution-window needs). Use **220+** if you want 200-day SMA fidelity in the technical module.
   - **`--breadth-200dma-pct`**: approximate Nifty % above 200-DMA (from breadth data or research); improves the breadth-divergence score.

   ```bash
   python3 .claude/skills/indian-market-top-detector/scripts/market_top_detector.py \
     --output-dir reports/ \
     --history-days 220 \
     --breadth-200dma-pct 42.5
   ```

3. Read the generated **JSON** (machine-readable) and **Markdown** (human-readable) under `reports/` with prefix `indian_market_top_detector_`.

4. For methodology, dual-index distribution rules, and historical context, load references as needed:

   - `references/market_top_methodology.md`
   - `references/distribution_day_guide.md`
   - `references/historical_tops.md`

5. Present results: **composite score (0–100)**, **risk zone**, component breakdown, and **recommended risk-budget actions** from the report.

6. If the repository email helper is configured, send the Markdown report: `python3 scripts/send_report_email.py <report-path>` (from repo root).

## Output

Reports include:

- Per-component scores (each 0–100, higher = more topping risk).
- Weighted composite and risk zone: Low (0–25), Elevated (26–50), High (51–75), Critical (76–100).
- Suggested portfolio / risk-budget actions.

## Resources

| Resource | Purpose |
| -------- | ------- |
| `scripts/market_top_detector.py` | CLI orchestrator |
| `scripts/scorer.py` | Weighted composite and risk zones |
| `scripts/report_generator.py` | JSON + Markdown output |
| `scripts/calculators/` | Distribution, breadth, rotation, technicals, leaders, sentiment |
| `references/market_top_methodology.md` | Six-pillar framework for India |
| `references/distribution_day_guide.md` | Distribution / stalling rules (Nifty 50 + Bank Nifty, 25-day window) |
| `references/historical_tops.md` | Case studies with indicative component scores |
| `../../_shared/nse_data_client.py` | `NSEDataClient` (OHLCV, quote, India VIX, FII/DII, put/call ratio) |

## Conventions

- All reference documentation is in **English**.
- Analysis narrative in reports is in **English**; prices in **INR**; report timestamps **IST**.
