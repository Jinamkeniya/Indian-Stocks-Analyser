---
name: indian-portfolio-analyzer
description: Master orchestrator for Indian equity portfolio analysis. Use when the user says "analyze my portfolio", "review my holdings", "portfolio health check", "how is my Indian portfolio doing", or uploads a CSV/Excel of NSE/BSE holdings. Loads holdings live from Zerodha Kite Connect by default with CSV fallback. Chains nine Indian skills across six phases (Input → Market Context → Position Health → Risk & Regime → Recommendations → Report) to produce a single portfolio report in INR with holdings review, concentration/risk metrics, dividend watch list, tax-aware rebalancing suggestions, and optional thesis registration in Indian Trader Memory.
---

# Indian Portfolio Analyzer (Workflow Orchestrator)

## Portfolio Mode Detection (READ FIRST)

This skill is portfolio-centric and assumes the user wants their book analyzed.
Holdings are loaded from **Zerodha Kite Connect (default)** with automatic
fallback to `portfolios/my_holdings_pm.csv` if Kite is unavailable. To bypass
the portfolio entirely, the user must request "generic" or "no portfolio" mode.

- If the user prompt contains any of `--no-portfolio`, "no portfolio",
  "without portfolio", "generic analysis", "don't use my holdings",
  "ignore my portfolio", "don't load my portfolio", or similar phrasing →
  this skill is the wrong tool. Politely redirect to
  `indian-investment-advisor` (idea generation, no holdings) or
  `indian-stock-analysis` (single-stock deep dive).
- Otherwise (default): proceed normally and source holdings via Kite.

## Overview

This workflow converts an Indian equity portfolio (live from Zerodha Kite
Connect, with CSV fallback) into a single consolidated markdown report
covering:

- Current value in ₹ and % allocations
- Sector / market-cap / stock concentration
- Risk metrics (beta vs Nifty 50, drawdown, concentration)
- Dividend-income quality & distress triggers
- Market regime context (macro, sector rotation, top-risk)
- Per-position action: HOLD / ADD / TRIM / SELL
- STCG/LTCG-aware rebalancing suggestions
- Optional: register ideas or existing holdings into Indian Trader Memory

The orchestrator loads holdings live from Zerodha Kite Connect (Personal
API, free tier) by default and falls back to a CSV snapshot at
`portfolios/my_holdings_pm.csv` on any failure. Users can override with
`--source csv` or supply a different `--holdings-csv` to the consumer
scripts. All output is in INR and English.

## When to Use

- "Analyse my portfolio"
- "Review my Indian holdings"
- "How is my portfolio doing?"
- "Rebalance advice for my Indian stocks"
- "Is my portfolio too concentrated?"
- "Portfolio health check"
- User attaches a CSV of NSE/BSE holdings

## When NOT to Use

- Single-stock research → use `indian-stock-analysis`
- Generating new trade ideas (not evaluating existing book) →
  `indian-investment-advisor`
- Technical analysis on a specific chart → `indian-technical-analyst`
- F&O / derivatives / intraday leverage analysis — out of scope

## Prerequisites

1. **Zerodha Kite Connect** credentials in `.env` (default source):
   - `KITE_API_KEY`, `KITE_API_SECRET`, `KITE_USER_ID`, `KITE_PASSWORD`,
     `KITE_TOTP_SECRET`
   - One-time setup: `python3 scripts/kite_setup.py`
   - See repo `CLAUDE.md` for the full Kite walkthrough.

2. **Optional CSV fallback** at `portfolios/my_holdings_pm.csv` with columns:
   ```
   symbol,quantity,avg_cost,buy_date,sector,account_type
   ```
   Used automatically when Kite is unreachable, or explicitly via
   `--source csv` on the consumer scripts.

3. **Optional buy-date overlay** at `portfolios/buy_dates.json`
   (Kite's API does not return purchase dates). Bootstrap once with
   `python3 scripts/seed_buy_dates_from_csv.py`. Required for accurate
   STCG/LTCG tagging when sourcing from Kite.

4. **Optional** cash balance, target cash %, and existing Indian Trader
   Memory state directory (default `state/theses`).

5. **Python packages**: `openchart`, `yfinance`, `requests`, `numpy`,
   `pandas`, `pyyaml`, `jsonschema` (for trader-memory), `kiteconnect`,
   `pyotp`.

6. **Reports directory**: `reports/` (created if missing).

## Six-Phase Workflow

### Phase 1 — Input & Intake (~2 min)

1. Decide source:
   - Default: Zerodha Kite Connect (live).
   - If `.env` is missing Kite credentials OR Kite returns an error,
     fall back to `portfolios/my_holdings_pm.csv` automatically.
   - User can force a path with `--source csv --holdings-csv ...` when
     invoking the underlying `analyze_portfolio.py` script.
2. Load holdings via `_shared/kite_client.load_portfolio()`. Validate the
   returned symbol list and quantities.
3. If any symbol is unknown to `_shared/nse_data_client.py`, warn but
   continue.
4. Ask the user to confirm:
   - Cash balance (₹)
   - Target cash % (default 10%)
   - Benchmark (default Nifty 50)
   - Whether to register any ideas into Indian Trader Memory

### Phase 2 — Market Context (~3 min, parallel)

Run in parallel where possible:

1. **`indian-market-environment`** — Pre-market / opening context snapshot
   (Nifty / Sensex / GIFT Nifty / USD-INR / India VIX / FII-DII / RBI MPC).
2. **`indian-macro-regime-detector`** — 1-2 year structural regime
   (Concentration / Broadening / Contraction / Inflationary / Transitional).
3. **`indian-sector-analyst`** — Current sector rotation and
   cyclical-vs-defensive score.

Output the composite market view in 4-6 bullets at the top of the report.

### Phase 3 — Position-Level Health (~5 min)

Run **`indian-portfolio-manager`** with the CSV. It produces:

- Per-position current value, weight, unrealised P&L
- Beta / drawdown / stop-loss gap metrics
- HOLD / ADD / TRIM / SELL recommendation per row
- Concentration (HHI), sector allocation, market-cap tier mix

In parallel, run **`indian-dividend-review-monitor`** on the dividend-
paying subset of holdings:

- T1-T5 trigger status (OK / WARN / REVIEW) per dividend name
- Flagged names are surfaced on the report

### Phase 4 — Risk & Regime Synthesis (~3 min)

Run **`indian-market-top-detector`** and, if the market is in correction,
**`indian-ftd-detector`** to determine market timing risk.

Cross-reference the outputs:
- If top-detector score ≥ 70 AND portfolio has high small-cap tilt →
  flag drawdown risk
- If macro regime = Contraction AND portfolio has high cyclical % →
  flag sector-rotation risk
- If regime = Concentration AND portfolio is broadly diversified → note
  potential underperformance vs index

Construct a two-paragraph **Portfolio Risk Profile** section.

### Phase 5 — Tax-Aware Recommendations (~2 min)

For each position flagged by `indian-portfolio-manager` as TRIM/SELL,
annotate with STCG vs LTCG:

- STCG (< 12 months held): 20% on gain (FY 2026 rules)
- LTCG (>= 12 months): 12.5% on gain above ₹1.25 L exempt

Prefer LTCG-classified sells where possible. Flag STCG sells explicitly
with estimated tax impact.

For each HOLD with a dividend WARN/REVIEW, suggest either partial trim
or watch-list placement — do not auto-recommend full exit on a single
dividend signal alone.

For each ADD recommendation, optionally run
**`indian-position-sizer`** to compute additional share count at the
target entry and stop, given current cash.

Finally, if user opted in, **register IDEA theses** into
**`indian-trader-memory`** for any ADD candidates via the
`thesis_ingest.py --source manual` adapter; note the returned thesis IDs
in the report.

### Phase 6 — Consolidated Report (~1 min)

Produce a single markdown: `reports/portfolio_analysis_[YYYY-MM-DD].md`.

Sections (top to bottom):

1. **Executive Summary** — one paragraph: total value, YTD return, top
   concern, top opportunity.
2. **Market Context** — outputs from Phase 2 (regime + env + sector
   rotation).
3. **Portfolio Overview** — total value in ₹, cash %, number of holdings,
   top 5 by weight, sector allocation, market-cap mix.
4. **Position Health** — table with symbol, shares, avg cost, last price,
   P&L %, P&L ₹, weight %, beta, recommended action, rationale, tax tag.
5. **Dividend Watch** — flagged names from dividend-review-monitor with
   trigger family and suggested action.
6. **Risk Profile** — synthesis of top-detector, macro regime, sector
   rotation, and portfolio concentration.
7. **Recommendations** — grouped by action:
   - SELL (with STCG/LTCG tax estimate)
   - TRIM
   - ADD (with position-sizer share count if run)
   - HOLD / WATCH
8. **Rebalancing Plan** — step-by-step INR allocation deltas to reach
   target weights with minimum tax drag.
9. **Next Review** — suggested cadence (typically 30-45 days, or on next
   earnings cycle).

After saving, run:

```bash
python3 scripts/send_report_email.py reports/portfolio_analysis_<date>.md
```

(silently skip on non-zero exit / unconfigured recipients).

## Error Handling & Degraded Modes

| Situation | Action |
|-----------|--------|
| CSV missing columns | List missing cols; do not run |
| Some symbols fail to price | Log warning; compute for the remainder; note N/A in report |
| `openchart` fails | Fall back to `yfinance` via `NSEDataClient`; continue |
| Dividend monitor fails for some names | Skip those names; note in report |
| Top-detector / FTD unavailable | Use macro regime alone; note degraded risk section |
| Trader memory state dir missing | Create it; log |

## Skills Chained

| Phase | Skill | Purpose |
|-------|-------|---------|
| 2 | `indian-market-environment` | Snapshot: indices, USD-INR, VIX, FII/DII, calendar |
| 2 | `indian-macro-regime-detector` | 1-2 year structural regime (5 states) |
| 2 | `indian-sector-analyst` | Current sector rotation & risk regime |
| 3 | `indian-portfolio-manager` | Per-position health + concentration/drawdown/beta |
| 3 | `indian-dividend-review-monitor` | T1-T5 distress triggers for dividend names |
| 4 | `indian-market-top-detector` | Tactical top-risk score (0-100) |
| 4 | `indian-ftd-detector` | Bottom confirmation (only if market in correction) |
| 5 | `indian-position-sizer` | Shares/INR for ADD candidates |
| 5 | `indian-trader-memory` | Optional thesis registration |

## Output Format Example (trimmed)

```
# Indian Portfolio Analysis — 2026-04-19

## Executive Summary
- Total value: ₹48,73,000 across 22 holdings; cash 6.3%.
- YTD P&L: +₹3,12,000 (+6.8%); 1-year: +12.1% vs Nifty +9.4%.
- Top concern: HDFCBANK at 14.2% — single-stock concentration high.
- Top opportunity: TCS pullback to 50w MA; ADD candidate at ₹3,820.

## Market Context
- Regime: Broadening (score 62) — mid-cap leadership emerging.
- Environment: Neutral-positive; India VIX 12.3 (low), FII net +₹1,850 Cr MTD.
- Sector: Cyclical bias score 58 (moderately risk-on). Favour Financials / Auto.

## Portfolio Overview
- Total: ₹48,73,000 | Cash: ₹3,05,000 (6.3%)
- Sector mix: Fin 32% / IT 18% / Auto 14% / FMCG 9% / Pharma 8% / Other 19%
- Cap mix: Large 64% / Mid 26% / Small 10%
- Herfindahl: 0.091 (moderate concentration)

## Position Health (Top 5)
| Symbol | Shares | Avg Cost | Last | P&L % | Wt % | Beta | Action | Tax |
|---|---|---|---|---|---|---|---|---|
| HDFCBANK | 420 | 1,495 | 1,680 | +12.4 | 14.2 | 1.05 | TRIM to 10% | LTCG |
| RELIANCE | 180 | 2,950 | 2,820 | -4.4 | 10.5 | 1.12 | HOLD | STCG |
| TCS | 85 | 3,620 | 3,910 | +8.0 | 6.8 | 0.82 | ADD | N/A |
| INFY | 120 | 1,480 | 1,530 | +3.4 | 3.8 | 0.91 | HOLD | LTCG |
| BAJAJFINSV | 40 | 1,620 | 1,805 | +11.4 | 1.5 | 1.25 | HOLD | LTCG |

... [full body] ...

## Rebalancing Plan
1. SELL 85 HDFCBANK @ ~₹1,680 → frees ₹1,42,800 (LTCG, tax drag ~₹2,100)
2. ADD 20 TCS @ pullback to ₹3,820 stop ₹3,600 → uses ₹76,400
3. Hold cash float from step 1 minus step 2 → cash rises to 7.7%.

## Next review: 2026-05-19 (30-day cadence)
```

## Core Principles

1. **Live Kite-sourced by default; CSV as fallback** — never block the
   workflow on missing credentials, but prefer live data when available.
2. **INR throughout** — all numbers in ₹ using Indian grouping where natural.
3. **Tax-aware** — always tag STCG vs LTCG before suggesting sells; rely
   on `portfolios/buy_dates.json` overlay when buying via Kite.
4. **Graceful degradation** — if one skill fails, continue with others
   and mark the degraded section in the report.
5. **Single consolidated report** — do not force the user to read seven
   separate files.
6. **No recommendation without rationale** — every action cell must have
   a one-line reason in the table.
7. **Human-in-the-loop for dividend triggers** — T3/T4 distress checks
   require web verification; never auto-sell on unconfirmed news flag.

## Related

- **Generating new trade ideas**: `indian-investment-advisor`
- **Deep-dive on a single stock**: `indian-stock-analysis`
- **Chart-only technical read**: `indian-technical-analyst`
- **Strategy validation**: `backtest-expert`
