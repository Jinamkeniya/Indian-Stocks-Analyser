---
name: indian-vcp-screener
description: Screen NSE stocks for Mark Minervini's Volatility Contraction Pattern (VCP). Identifies Stage 2 uptrend stocks forming tight bases with contracting volatility near breakout pivot points. Uses Nifty 200 or Nifty 500 as universe. Use when looking for breakout candidates on NSE. No API key required.
---

# Indian VCP Screener

## Overview

Screen NSE-listed equities for **Volatility Contraction Pattern (VCP)** setups aligned with Mark Minervini’s methodology: Stage 2 uptrend (Trend Template), a base showing successive volatility contractions, volume dry-up into the pivot, and proximity to a defined pivot/stop. Results are scored 0–100 from weighted components and written as JSON and Markdown under `reports/` (or `--output-dir`).

## When to Use

Use this skill when:

- The user wants **breakout-style candidates** on NSE with contracting volatility and a clear pivot.
- The user asks for **VCP**, **Minervini**, **Stage 2**, **tight base**, or **pivot** screening on Indian stocks.
- The user wants a **Nifty 200 / Nifty 500** universe scan without an API key (shared `NSEDataClient`: openchart / yfinance / NSE session).

Do **not** treat screen output as buy recommendations; apply risk limits, liquidity checks, and fundamentals separately.

## Prerequisites

- Python 3.10+ with `openchart` and/or `yfinance` and `requests` (same stack as other Indian skills).
- Network access for NSE and price history.
- Run from repository root (or pass absolute `--output-dir`).

## Workflow

1. Load methodology as needed: `references/vcp_methodology.md`, `references/scoring_system.md`.
2. Run the screener:

   ```bash
   python3 .claude/skills/indian-vcp-screener/scripts/screen_vcp.py --output-dir reports/
   ```

3. Optional flags:
   - `--universe RELIANCE,TCS,...` — comma-separated symbols instead of index constituents.
   - `--index "NIFTY 500"` — index for constituents (default `NIFTY 200`).
   - `--top-n 20` — cap ranked rows in the report (default 20).
   - `--full-universe` — emit all scored symbols, not only top N.
4. Open the generated `vcp_screen_*.json` and `vcp_screen_*.md`; interpret bands using `references/scoring_system.md`.
5. If workspace email convention applies, run `python3 scripts/send_report_email.py <report-path>` after saving under `reports/`.

## Output

- **JSON**: `vcp_screen_<YYYY-MM-DD>_<HHMMSS>.json` — universe metadata, benchmark, ranked candidates with component scores, pivot/stop, risk %, contraction detail.
- **Markdown**: companion `.md` with a ranked table (symbol, composite score, pivot, stop, risk %, RS contribution, contraction count).

## Conventions

- Prices and amounts in **INR**; labels and narrative in **English**; timestamps **IST** where noted in generated files.

## Resources

| Resource | Purpose |
|----------|---------|
| `scripts/screen_vcp.py` | Main CLI |
| `scripts/scorer.py` | Composite weights and final score |
| `scripts/report_generator.py` | JSON + Markdown |
| `scripts/calculators/*.py` | Trend Template, VCP, volume, pivot proximity, RS |
| `references/vcp_methodology.md` | VCP and Stage 2 framework |
| `references/scoring_system.md` | Weights and interpretation |
