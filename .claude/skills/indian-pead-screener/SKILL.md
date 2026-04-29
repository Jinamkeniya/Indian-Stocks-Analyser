---
name: indian-pead-screener
description: Screen post-earnings gap-up Indian stocks for PEAD (Post-Earnings Announcement Drift) patterns using weekly candle analysis. Stage-based monitoring — MONITORING → SIGNAL_READY (red candle found) → BREAKOUT (price breaks above red candle high) → EXPIRED (>5 weeks). Use after indian-earnings-trade-analyzer to find trade setups. Supports Mode A (manual symbols) and Mode B (JSON from earnings-trade-analyzer).
---

# Indian PEAD Screener

## Overview

Screen NSE-listed names for **Post-Earnings Announcement Drift (PEAD)** using **weekly** candles: post-earnings gap context, first **red** (bearish) weekly candle as pullback reference, then **breakout** above that candle’s high. Stages track whether the setup is still forming, actionable, triggered, or stale.

## When to Use

Use this skill when:

- The user wants **weekly** PEAD-style setups **after** earnings, aligned with red-candle pullback and breakout rules.
- The user already ran **indian-earnings-trade-analyzer** and has JSON output, or can supply `--symbols` and `--earnings-date` (Mode A).
- The user asks for entry/stop/target in INR, R:R, liquidity checks, or stage (MONITORING / SIGNAL_READY / BREAKOUT / EXPIRED).

Do **not** treat outputs as investment advice; combine with risk management and **indian-position-sizer** for sizing.

## Prerequisites

- **Data**: 90 calendar days of OHLCV via shared `NSEDataClient` (`../../_shared/nse_data_client.py`) — `get_historical_prices(symbol, days=90)`.
- **Inputs**:
  - **Mode B**: `--candidates-json` — array of objects with `symbol` and `earnings_date` or `date` (same as earnings analyzer). Optional filter `--min-grade B` using `grade` from analyzer JSON.
  - **Mode A**: `--symbols` (comma-separated) + `--earnings-date` (shared YYYY-MM-DD).
- **References**: Load `references/pead_strategy.md` for concept and weekly rules; `references/entry_exit_rules.md` for levels, expiry, and position sizing notes.

## Workflow

1. Obtain candidates from **indian-earnings-trade-analyzer** JSON or build a manual list with earnings dates.
2. From repo root (or any cwd):

   ```bash
   python3 .claude/skills/indian-pead-screener/scripts/screen_pead.py \
     --candidates-json reports/earnings_trade_analysis_YYYY-MM-DD_HHMMSS.json \
     --min-grade B \
     --output-dir reports/
   ```

   Or Mode A:

   ```bash
   python3 .claude/skills/indian-pead-screener/scripts/screen_pead.py \
     --symbols RELIANCE,TCS \
     --earnings-date 2026-03-15 \
     --output-dir reports/
   ```

3. Read generated JSON and markdown: stages, composite score, INR levels, R:R, liquidity flags.
4. For position size, follow **indian-position-sizer** using stop at red weekly low (see `references/entry_exit_rules.md`).

## Output

- **JSON**: `pead_screen_<YYYY-MM-DD>_<HHMMSS>.json` with `schema_version: "1.0"`, IST `generated_at`, ranked `candidates`, and `filtered_out`.
- **Markdown**: companion `.md` with tables for stages, levels (INR), R:R, and scores.

## Output Conventions

- Amounts in **INR**; timestamps **IST**; labels and narrative **English**.
- After saving under `reports/`, if workspace convention applies, run `python3 scripts/send_report_email.py <report-path>` when email is configured.

## Resources

| Resource | Purpose |
|----------|---------|
| `scripts/screen_pead.py` | Main CLI |
| `scripts/scorer.py` | Composite weights (setup_quality, breakout_strength, liquidity, risk_reward) |
| `scripts/report_generator.py` | JSON + markdown |
| `scripts/calculators/weekly_candle_calculator.py` | ISO weekly bars, earnings-week split, red candle metadata |
| `scripts/calculators/breakout_calculator.py` | Stage detection, breakout strength score |
| `scripts/calculators/liquidity_calculator.py` | ADV, volume, price thresholds |
| `scripts/calculators/risk_reward_calculator.py` | Entry/stop/target, R:R scoring |
| `references/pead_strategy.md` | PEAD and weekly rules for India |
| `references/entry_exit_rules.md` | Entry/stop/target, expiry, sizer integration |
