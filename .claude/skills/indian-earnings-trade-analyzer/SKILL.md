---
name: indian-earnings-trade-analyzer
description: Scores recent post-earnings Indian stocks using 5-factor weighted system — Gap Size (25%), Pre-Earnings Trend (30%), Volume Trend (20%), MA200 Position (15%), MA50 Position (10%). Grades A/B/C/D. Use when screening for post-earnings momentum trades on NSE. Workflow — run script with earnings data from earnings-calendar skill, present ranked results.
---

# Indian Earnings Trade Analyzer

## Overview

This skill ranks NSE-listed candidates that have recently reported earnings (or have a defined earnings event date) using a transparent five-factor composite score (0–100) and letter grades. It is designed for post-earnings momentum-style screening, not for primary earnings prediction.

## When to Use

Use this skill when:

- The user wants to screen Indian stocks **after** an earnings event for trade ideas or follow-through.
- The user has (or can obtain) a list of `{symbol, earnings_date}` or output from `earnings-calendar` / `fetch_earnings_india.py` (uses `date` field — the script maps it to the same role as `earnings_date`).
- The user asks for ranked post-earnings setups, gap/volume/trend context, or a repeatable scoring rubric for NSE names.

Do **not** use this skill as a substitute for fundamental analysis, risk management, or compliance checks.

## Prerequisites

- **Data**: 250 trading days of OHLCV per symbol via the shared `NSEDataClient` (`../../_shared/nse_data_client.py`) — requires `openchart` and/or `yfinance` as in other Indian skills.
- **Inputs**:
  - JSON path: `--candidates-json` (array of objects with `symbol` and `earnings_date` or `date`), **or**
  - `--symbols` plus `--earnings-date` for a single shared event date.
- **References**: Load `references/scoring_methodology.md` when the user asks *why* factors or grades are defined the way they are, or how Indian session timing affects interpretation.

## Workflow

1. Obtain candidate symbols and earnings dates using the **earnings-calendar** skill (`fetch_earnings_india.py`) or a hand-built JSON list.
2. Run the analyzer CLI from the repository root (or any cwd; paths can be absolute):

   ```bash
   python3 .claude/skills/indian-earnings-trade-analyzer/scripts/analyze_earnings_trades.py \
     --candidates-json path/to/earnings.json \
     --output-dir reports/
   ```

3. Optionally set `--min-grade B`, `--min-market-cap <value>`, or `--apply-entry-filter` (excludes last close \< ₹100).
4. Read the generated JSON and markdown in `reports/` (or `--output-dir`): candidates sorted by composite score descending.
5. Present ranked results with component scores, gaps, and grades; cite methodology from `references/scoring_methodology.md` if the user questions the framework.

## Output

- **JSON**: `earnings_trade_analysis_<YYYY-MM-DD>_<HHMMSS>.json` with `schema_version: "1.0"`, IST `generated_at`, and per-symbol breakdown.
- **Markdown**: companion `.md` with a ranked table (symbol, earnings date, gap %, composite, grade, factor scores).

## Output Conventions

- Amounts in **INR** where relevant; timestamps in **IST**; narrative and labels in **English**.
- After saving a report under `reports/`, if the workspace convention applies, run `python3 scripts/send_report_email.py <report-path>` when email delivery is configured.

## Resources

| Resource | Purpose |
|----------|---------|
| `scripts/analyze_earnings_trades.py` | Main CLI |
| `scripts/scorer.py` | Weights, composite, grades, optional entry filter |
| `scripts/report_generator.py` | JSON + markdown emission |
| `scripts/calculators/*.py` | Individual factor scorers |
| `references/scoring_methodology.md` | Factor definitions and Indian market notes |
