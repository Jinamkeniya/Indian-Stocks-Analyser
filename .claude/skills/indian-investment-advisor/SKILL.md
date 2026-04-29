---
name: indian-investment-advisor
description: Master orchestrator for Indian market investment advice across all horizons in a single run. Use when the user says "what should I buy", "investment advice", "trade ideas today", "recommend Indian stocks", "intraday + swing + long-term picks", or "what to invest in NSE/BSE". Chains context, risk, exposure, idea generation, technical, and sizing skills across five phases to produce one consolidated report with intraday, short-term (1-4 weeks), and long-term (months-years) candidates — each with entry/stop/target, ₹ position size, and STCG/LTCG horizon.
---

# Indian Investment Advisor (Workflow Orchestrator)

## Overview

This workflow produces a single consolidated advice report for Indian
markets covering three horizons in one run:

- **Intraday / Daily** (0-5 days) — earnings momentum, gap-ups, PEAD
- **Short-term** (1-4 weeks) — VCP breakouts, trend pullbacks
- **Long-term** (months to years) — value + dividend, scenario-driven

Output includes market context, macro regime, top/FTD risk signals, an
exposure gate (go / reduce-only / cash), ranked candidates per horizon,
per-idea technical setup, position size in ₹, and optional auto-
registration into **Indian Trader Memory** as IDEA theses.

This workflow is **idea generation** for capital not yet deployed. For
evaluating an existing portfolio, use `indian-portfolio-analyzer`.

## When to Use

- "What should I buy today?"
- "Recommend Indian stocks"
- "Give me trade ideas"
- "Intraday picks"
- "Short-term swing ideas"
- "Long-term investment picks"
- "Complete market advice for today"
- "Investment advice for Indian market"

## When NOT to Use

- Existing portfolio review → `indian-portfolio-analyzer`
- Single-stock research → `indian-stock-analysis`
- News analysis only → `indian-market-news-analyst`
- F&O / derivatives / futures-only strategy advice — out of scope

## Prerequisites

- **Account size** in ₹ (required for position sizing)
- **Risk per trade %** (default 1%)
- **Max position %** of account (default 10%)
- **Max sector %** (default 25%)
- **Cash available** in ₹ (optional, defaults to 100% of account size)
- **Horizon preference** (default: all three; user can pick subset)
- **Python packages**: `openchart`, `yfinance`, `requests`, `numpy`,
  `pandas`, `pyyaml`, `jsonschema`, `statsmodels`, `beautifulsoup4`
- **FMP API key** (optional — used only if economic calendar is needed;
  falls back to web-search)

## Five-Phase Workflow

### Phase 1 — Context (~5 min, mostly parallel)

1. **`economic-calendar-fetcher`** — today's and this-week's high-impact
   Indian events (RBI MPC, CPI, GDP, IIP, PMI). Flag any event within
   24 hours as a market risk.
2. **`earnings-calendar`** — companies reporting quarterly results in
   the next 5 trading days (mid-cap+).
3. **`indian-market-news-analyst`** — overnight and 10-day news
   synthesis; top 3 headlines and their suspected sector impact.
4. **`indian-market-environment`** — today's pre-market snapshot:
   GIFT Nifty, SGX cues, USD-INR, India VIX, FII-DII yesterday.
5. **`breadth-chart-analyst`** — Nifty breadth posture (strategic +
   tactical flags).

Write a 6-8-bullet "Context" section at the top of the report.

### Phase 2 — Risk & Regime (~3 min)

Run in parallel:

1. **`indian-sector-analyst`** — current sector rotation + cyclical-
   defensive score.
2. **`indian-macro-regime-detector`** — 1-2-year structural regime.
3. **`indian-market-top-detector`** — 0-100 score for Nifty + Bank Nifty
   top risk.
4. **`indian-ftd-detector`** — bottom-confirmation only if market is in
   correction (as flagged by top-detector).

Combine into a 2-paragraph **Market Risk Profile**.

### Phase 3 — Exposure Gate (~1 min)

Run **`indian-exposure-coach`** with outputs from Phases 1-2. It produces
one of:

- **NEW_ENTRY_ALLOWED** — continue to Phase 4
- **REDUCE_ONLY** — skip intraday + short-term; keep long-term only if
  dividend/value bias signals
- **CASH_PRIORITY** — stop here; produce a report that explicitly
  recommends NO new entries today

Show the exposure ceiling %, bias (Growth / Value / Defensive), and
participation breadth verdict.

### Phase 4 — Multi-Horizon Idea Generation (~10 min, parallel)

Only if Phase 3 allows. Run the horizon-appropriate screeners in parallel:

#### Intraday / Daily (0-5 days)
- **`indian-earnings-trade-analyzer`** — grade A/B candidates within
  ≤ 5 trading days of earnings.
- **`indian-pead-screener`** — SIGNAL_READY or BREAKOUT stages only.

#### Short-term (1-4 weeks)
- **`indian-vcp-screener`** — tight-base, near-pivot Nifty 200
  candidates.
- **`indian-pair-trade-screener`** — z-score signals with ADF p-value
  ≤ 0.05 (optional; advanced users).
- **`indian-pead-screener`** — all non-expired stages.

#### Long-term (months-years)
- **`indian-value-dividend-screener`** — Nifty 500 two-stage filter +
  composite-scored A/B candidates.
- **`indian-scenario-analyzer`** — if a major news event is active
  (from Phase 1), pick top positive-watchlist names.

Aggregate candidates into three buckets. Deduplicate across buckets —
a single symbol should appear in the highest-fit horizon only; note
the secondary horizon in parenthesis.

### Phase 5 — Technical + Sizing + Memory (~5 min)

For each candidate (capped at 5 intraday + 5 short-term + 5 long-term =
15 maximum):

1. **`indian-technical-analyst`** — if a chart image is available,
   produce a brief weekly scenario write-up. If no chart, use the
   screener's technical snapshot.
2. **`indian-position-sizer`** — compute shares and ₹ allocation using
   user-supplied account size, risk %, max-position %, max-sector %.
3. Horizon-specific time-stop guidance:
   - Intraday: 1-5 days
   - Short-term: 20-45 days
   - Long-term: 180-540 days
4. Tag expected tax classification (STCG for < 12 months plan, LTCG
   otherwise).

Optionally, if the user opted-in, register each surviving candidate as
an IDEA thesis via **`indian-trader-memory`**:

```bash
python3 .claude/skills/indian-trader-memory/scripts/thesis_ingest.py \
  --source <screener_name> --input reports/<screener_json> \
  --state-dir state/theses
```

The returned thesis IDs are noted in the final report for later tracking.

### Phase 6 — Consolidated Advice Report

Produce `reports/investment_advice_[YYYY-MM-DD].md`.

Required sections:

1. **Executive Summary** — one-paragraph: regime, exposure ceiling,
   number of ideas per horizon, headline event risk (if any).
2. **Market Context** (from Phase 1)
3. **Risk & Regime Profile** (from Phase 2)
4. **Exposure Gate Verdict** (from Phase 3) — with exposure ceiling %,
   bias, participation breadth
5. **Intraday / Daily Ideas** — table: symbol, setup, entry ₹, stop ₹,
   target ₹, R:R, shares, ₹ allocation, horizon, tax tag, screener
6. **Short-term (1-4 weeks) Ideas** — same table structure
7. **Long-term (months-years) Ideas** — same + dividend yield if known
8. **Trader Memory IDs** (if opted in) — thesis IDs to track
9. **Caveats & Caveats-specific-to-India** — F&O expiry this week,
   circuit-filter risk, illiquid names, STCG vs LTCG implications
10. **Next Check-in** — "Re-run after market close / next morning /
    after RBI MPC / after earnings week"

After saving, email via:

```bash
python3 scripts/send_report_email.py reports/investment_advice_<date>.md
```

(silently skip on non-zero exit / unconfigured recipients).

## Degraded / Partial-Run Behaviour

| User opts out of | Effect |
|------------------|--------|
| Intraday horizon | Skip earnings-trade-analyzer + PEAD BREAKOUT; keep PEAD SIGNAL_READY in short-term |
| Short-term | Skip VCP, pair-trade |
| Long-term | Skip value-dividend, scenario |
| Exposure gate = CASH_PRIORITY | Report is Context + Risk + "No entries today — here's why", no Phase 4/5 |
| Exposure gate = REDUCE_ONLY | Drop intraday + short-term; keep only long-term Value/Dividend (investor-grade) |
| No screener data for a horizon | Note "no candidates passed filters today" — do not fabricate |

## Skills Chained

| Phase | Skill | Purpose |
|-------|-------|---------|
| 1 | `economic-calendar-fetcher` | High-impact Indian events today/this week |
| 1 | `earnings-calendar` | Companies reporting in next 5 trading days |
| 1 | `indian-market-news-analyst` | Overnight + 10-day news synthesis |
| 1 | `indian-market-environment` | Pre-market snapshot (indices, VIX, USD-INR, FII/DII) |
| 1 | `breadth-chart-analyst` | Nifty breadth strategic + tactical |
| 2 | `indian-sector-analyst` | Sector rotation + cyclical-defensive score |
| 2 | `indian-macro-regime-detector` | 1-2-year structural regime |
| 2 | `indian-market-top-detector` | Tactical top risk 0-100 |
| 2 | `indian-ftd-detector` | Follow-through day for bottom confirmation (corrections only) |
| 3 | `indian-exposure-coach` | Exposure ceiling + bias verdict |
| 4 | `indian-earnings-trade-analyzer` | Post-earnings momentum (intraday) |
| 4 | `indian-pead-screener` | Post-earnings drift setups (intraday + short-term) |
| 4 | `indian-vcp-screener` | VCP breakout candidates (short-term) |
| 4 | `indian-pair-trade-screener` | Cointegrated pair signals (short-term, optional) |
| 4 | `indian-value-dividend-screener` | Value + dividend compounding (long-term) |
| 4 | `indian-scenario-analyzer` | Event-driven positive watchlist (long-term) |
| 5 | `indian-technical-analyst` | Weekly technical scenario (optional, chart required) |
| 5 | `indian-position-sizer` | ₹ position size with STT / stamp duty / GST / brokerage |
| 5 | `indian-trader-memory` | Optional IDEA thesis registration |

## Horizon Definitions & Conventions

| Horizon | Duration | Expected tax | Stop-loss basis | Position-size % of account |
|---------|----------|--------------|-----------------|-----------------------------|
| Intraday | 0-5 days | STCG (if held overnight) or intraday (no CG) | 1× ATR or 1-3% price | 1-2% risk → small ₹ per trade |
| Short-term | 1-4 weeks (up to 90 days) | STCG | Structure-based (MA / swing low) | 1-1.5% risk |
| Long-term | 6-36 months | LTCG (usually) | Wide, thesis-based | 0.5-1% risk (lower sizing for longer horizon) |

## India-specific Considerations

- **RBI MPC weeks** — reduce intraday sizing; MPC is usually first
  Friday of a rate-decision month.
- **Union Budget (Feb 1)** — avoid new intraday entries 3 days before/
  after; sector-specific volatility.
- **Quarterly earnings** — peak Apr/Jul/Oct/Jan weeks. Intraday ideas
  should reference `earnings-calendar`.
- **F&O expiry (last Thursday)** — be cautious around stop levels for
  F&O names.
- **Circuit filters** — 5%, 10%, or 20% daily bands. Report warns if
  proposed stop is outside the circuit range (rare but worth flagging
  for small-caps).
- **STT + stamp duty + GST + brokerage** — `indian-position-sizer`
  already models these; the report surfaces the expected transaction
  cost per idea.
- **Delivery vs intraday** — intraday picks use intraday margin; short-
  term and long-term expect delivery (full cash).

## Core Principles

1. **One run = one report** covering all requested horizons.
2. **Exposure gate first** — never publish an idea list if the gate says
   CASH_PRIORITY.
3. **Every idea has entry, stop, target, ₹ size, and horizon** — no
   "hot pick without levels".
4. **Tax-aware horizon tagging** — STCG vs LTCG is visible on every row.
5. **Dedupe across horizons** — one symbol in one bucket only.
6. **No fabrication** — if a screener returns 0 candidates, say so.
7. **Time-boxed** — total wall-clock target 20-25 minutes before
   market open.
8. **Opt-in persistence** — Indian Trader Memory registration is only
   on user confirmation; default off.

## Related

- **Existing portfolio review**: `indian-portfolio-analyzer`
- **Single-stock research**: `indian-stock-analysis`
- **Technical chart read**: `indian-technical-analyst`
- **Strategy validation / backtest**: `backtest-expert`
- **Morning-only scan (same approach, more orchestration)**: `daily-morning-scan`
