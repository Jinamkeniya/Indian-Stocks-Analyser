---
name: indian-technical-analyst
description: Analyze weekly price charts of Indian equities, NSE/BSE indices, or INR-quoted instruments using pure chart-based methodology. Use when the user provides chart images of Indian stocks (e.g., RELIANCE, HDFCBANK, TCS, Nifty 50, Bank Nifty, Nifty IT, Midcap 100) and requests technical analysis, trend identification, support/resistance levels, scenario planning, or probability assessments based purely on chart data.
---

# Indian Technical Analyst

## Overview

This skill conducts objective, chart-based technical analysis of weekly price
charts for Indian equities and indices. It uses the same rigorous framework
as the upstream US port but with examples and conventions retuned for the
Indian market — INR pricing, NSE/BSE tickers (no `.NS` suffix in outputs),
Indian indices (Nifty 50, Bank Nifty, Nifty Midcap 100, sectoral indices),
and awareness of India-specific timing (pre-open, F&O expiry).

No external data is fetched. The analyst works **only** from the chart
image(s) supplied by the user.

## When to Use

- User provides weekly chart images of NSE/BSE equities or Indian indices
- Needs trend direction, strength, and potential reversal assessment
- Wants support/resistance levels, MA structure, and volume commentary
- Needs 2-4 probabilistic scenarios with entry, target, and invalidation
- Requires a pure chart-only read-through (no news, no fundamentals)

## Prerequisites

- **Chart images** (weekly timeframe) — required
- **No API keys** — this skill analyses user-provided images only

## Core Principles

1. **Pure Chart Analysis** — Ignore news, fundamentals, macro commentary.
2. **Weekly Timeframe** — Default for medium-to-long-term positioning.
3. **INR Levels** — Always quote support/resistance/targets in ₹.
4. **Objective Tone** — No "I think / I feel"; stick to observable facts.
5. **Probabilistic Scenarios** — Future outcomes are probabilities, not
   predictions. All scenario probabilities must sum to 100%.

## Analysis Workflow

### Step 1: Receive Chart Images

1. Confirm receipt of all chart images and count them
2. Identify the instrument (equity symbol, index, sector index)
3. Ask for clarification only if the ticker cannot be inferred from the
   image or user message
4. Analyse one chart at a time, start to finish, before moving to the next

### Step 2: Load the Analysis Framework

Read `references/technical_analysis_framework_india.md`. It contains the
full methodology:
- Trend classification
- Support/resistance identification
- Moving average interpretation (weekly)
- Volume analysis (delivery vs total, if visible)
- Chart and candlestick pattern recognition
- Scenario development and probability assignment
- Indian-market caveats (F&O expiry, circuit filters, corporate actions)

### Step 3: Systematic Chart Analysis

For each chart, execute in order:

#### 3.1 Trend Analysis
- Direction: Uptrend / Downtrend / Sideways
- Strength: Strong / Moderate / Weak
- Duration: how many weeks/months
- Higher highs/lows vs lower highs/lows

#### 3.2 Support & Resistance
- Horizontal S/R from prior swings (in ₹, rounded to sensible tick)
- Trendline S/R
- Note any role-reversal zones (broken S becomes R, etc.)
- Highlight confluence with round numbers (₹100, ₹500, ₹1,000 levels)

#### 3.3 Moving Averages (Weekly)
- Price vs **20-week MA** (short-term, ~5 months)
- Price vs **50-week MA** (medium-term, ~1 year)
- Price vs **200-week MA** (long-term, ~4 years)
- Alignment and slope
- Golden/death cross status

#### 3.4 Volume
- Trend of volume over last 10-20 weeks
- Volume confirmation of moves
- Spikes at breakouts/breakdowns
- Volume divergences

#### 3.5 Chart & Candlestick Patterns
- Reversal patterns (hammer, engulfing, morning/evening star, double-top)
- Continuation patterns (bull/bear flag, triangles, pennant)
- Note if pattern is near a key S/R level

#### 3.6 Synthesis
- Summarise most important factors
- Call out any conflicting signals
- Identify critical levels that define direction

### Step 4: Build 2-4 Probabilistic Scenarios

Each scenario must include:

1. **Name** — e.g., "Breakout Above ₹2,900 Resistance"
2. **Probability %** — totalling 100% across all scenarios
3. **Description** — how it unfolds
4. **Supporting Factors** — 2-3 technical reasons
5. **Target Levels** — specific ₹ levels
6. **Invalidation Level** — specific ₹ level that kills the thesis
7. **Indicative Horizon** — "2-4 weeks", "4-8 weeks", "2-4 months"

Typical distribution:
- Base Case (40-60%)
- Bull Case (20-40%)
- Bear Case (20-40%)
- Alternative/tail case (5-15%, optional)

### Step 5: Write the Report

Use `assets/analysis_template_india.md` as structure.

**File naming:** `[SYMBOL]_technical_analysis_[YYYY-MM-DD].md`

Examples:
- `RELIANCE_technical_analysis_2026-04-19.md`
- `NIFTY50_technical_analysis_2026-04-19.md`
- `BANKNIFTY_technical_analysis_2026-04-19.md`
- `NIFTYIT_technical_analysis_2026-04-19.md`

Save into `reports/` (create if needed). After saving, optionally email
via `scripts/send_report_email.py <report-path>`.

### Step 6: Repeat for Each Chart

Do **not** batch multiple chart analyses into one report. Generate one
clean file per chart so the user can distribute them separately.

## India-specific Annotations

When writing observations and scenarios, prefer Indian conventions:

- Prices in **₹** (rupee symbol). Use Indian digit grouping where
  natural — "₹1,25,000" vs "₹125,000" is both acceptable; match the user's
  style.
- Tickers: use NSE symbol without suffix (e.g., `RELIANCE`, `HDFCBANK`).
  If the chart is BSE-only, note that (e.g., `^SENSEX`, `BSE 500`).
- For indices, use common Indian names: Nifty 50, Bank Nifty, Nifty Next 50,
  Nifty Midcap 100, Nifty Smallcap 250, Nifty IT, Nifty Auto, Nifty Pharma,
  Nifty FMCG, Nifty Metal, Nifty Energy, etc.
- Call out when a scenario's invalidation lands near **F&O expiry** (last
  Thursday for monthly, weekly Thursdays for Nifty/Bank Nifty) — these
  weeks see elevated noise.
- If a move is near a **circuit filter** (20% daily for most cash stocks),
  note it so the trader understands liquidity risk.

## Output Format

Every report must contain these sections in this order:

1. Chart Overview
2. Trend Analysis
3. Support & Resistance Levels (in ₹)
4. Moving Average Analysis (20/50/200-week)
5. Volume Analysis
6. Chart Patterns & Price Action
7. Current Market Assessment
8. Scenario Analysis (2-4 probability-weighted scenarios)
9. Summary (most likely outcome, key levels, Indian-market caveats)
10. Disclaimer

## Example Scenarios

**Example 1: Single stock**

> "Analyse this weekly chart of TCS."
> → Read the framework
> → Identify: uptrend, 20w > 50w > 200w, approaching ₹4,250 resistance
> → Build scenarios: 50% continuation, 35% pullback, 15% reversal
> → Save `TCS_technical_analysis_2026-04-19.md`

**Example 2: Index analysis**

> "Analyse Nifty 50 and Bank Nifty weekly charts."
> → Two separate reports
> → For Bank Nifty, flag proximity to monthly F&O expiry
> → For Nifty 50, highlight 200-week MA as long-term reference

**Example 3: Sector chart**

> "Analyse Nifty IT weekly chart."
> → Use sectoral index template — call out the index constituents' broad
>   behaviour is secondary; focus on chart
> → Scenarios reference sector-level targets (e.g., "4 more sessions to
>   hold above 35,500 to confirm breakout")

## Resources

### references/technical_analysis_framework_india.md

Full technical analysis methodology, with Indian-market caveats appended
(F&O expiry behaviour, circuit filters, corporate actions, illiquid
stocks).

### assets/analysis_template_india.md

Structured markdown template with INR placeholders. Copy and populate
for each chart.
