---
name: indian-market-environment
description: India-anchored global market environment snapshot — Nifty/Sensex primary plus overnight GIFT Nifty cue, US/Asia overnight moves, USD/INR, India VIX, crude, gold, 10Y G-Sec, and FII/DII flows. Surfaces pre-open trading signals (GIFT Nifty vs prior close), identifies imported tailwinds/headwinds, and produces a 7-day RBI MPC / India CPI / IIP / Budget / Quarterly results calendar with impact scoring. Use as the primary "market open" context skill before generating daily or short-term investment ideas.
---

# Indian Market Environment

## Overview

Produce a comprehensive, India-anchored environment snapshot that gives the user a "pre-market briefing" before generating trade ideas or reviewing the portfolio. Unlike `indian-market-news-analyst` (which narrates news events) and `economic-calendar-fetcher` (which lists upcoming data), this skill stitches together the **numerical state of the market right now** plus overnight cues plus the upcoming calendar into one actionable report.

## When to Use

Invoke this skill when the user asks:
- "How is the market looking today?" / "Give me a market snapshot"
- "What happened overnight?" / "Pre-market update"
- "What should I watch today?" / "India market environment"
- As Phase 1 (Context) of the `indian-investment-advisor` workflow
- As a quick check before any new-position decision

Keep the output concise. This is a briefing, not a deep research document.

## Prerequisites

- `_shared/nse_data_client.py`
- Optional: `yfinance` for global indices (S&P 500, Nasdaq, Nikkei, Hang Seng, Europe)
- Optional: `requests` + WebFetch for GIFT Nifty overnight price (check common sources)
- No API keys required

## Workflow

### Step 1: Fetch Market Data

Run the snapshot script. It fetches:
- Indian indices: Nifty 50, Sensex, Bank Nifty, Nifty Next 50, Nifty Midcap 150, Nifty Smallcap 250, India VIX
- Currency: USD/INR
- Commodities: Crude Brent, Gold (MCX proxy)
- Interest rates: India 10Y G-Sec yield proxy
- FII/DII: daily flows (yesterday)
- Global overnight: S&P 500, Nasdaq, Dow, Stoxx 600, Nikkei, Hang Seng, KOSPI (last close + % change)
- Pre-open cue: GIFT Nifty (SGX Nifty was rebranded to GIFT Nifty in July 2023)

```bash
python3 .claude/skills/indian-market-environment/scripts/market_environment.py \
  --output-dir reports/
```

Optional flags:
- `--skip-gift` — omit GIFT Nifty fetch if the site is unreachable
- `--json` — also emit JSON alongside Markdown
- `--calendar-days 7` — days of upcoming India events to include

### Step 2: Interpret Signals

The report surfaces:

**India Headline**
- Nifty 50 close, daily %, 5-day %, YTD %
- Bank Nifty vs Nifty (relative strength today)
- India VIX level and 20-day average
- Advance-Decline ratio (from NSE API)

**Overnight & Pre-Open**
- GIFT Nifty delta vs prior Nifty close (+/- points and %)
- US close (S&P, Nasdaq) — after Indian close so affects tomorrow's open
- Asian markets (Nikkei, Hang Seng, KOSPI) — trading during / just before Indian open
- Europe prior close (trades overlapping Indian afternoon)

**Currency & Commodity**
- USD/INR with trend comment
- Brent Crude (₹ impact on OMCs, paints, aviation)
- Gold (safe-haven / INR weakness signal)

**Rates & Flows**
- India 10Y G-Sec yield
- FII net buy/sell (yesterday), trailing 5-day
- DII net buy/sell (yesterday), trailing 5-day
- Cumulative MTD FII/DII

**Calendar (next 7 days)**
- RBI MPC (if scheduled)
- India CPI / WPI / IIP releases
- Quarterly results day list (first 10)
- Union Budget / GST council (if in window)

### Step 3: Summary Verdict

The script concludes with a 2-3 sentence verdict:
- Overall bias (risk-on / risk-off / mixed) based on VIX, GIFT Nifty, USD/INR, and FII flows
- Key catalysts for today / this week
- Any red-flag items (VIX spike, INR > 85, Brent > $95, FII heavy selling > ₹2,000 Cr)

## Output Format

Markdown report at `reports/market_environment_YYYY-MM-DD.md`:

1. **Header & Verdict** (2-3 sentence summary, signed)
2. **India Snapshot** (key indices, VIX, breadth)
3. **Overnight & Pre-Open** (GIFT Nifty, US, Asia, Europe)
4. **Currency & Commodity** (USD/INR, crude, gold)
5. **Rates & Institutional Flows** (10Y G-Sec, FII, DII)
6. **Upcoming Calendar** (next 7 days, India-anchored)
7. **Key Levels to Watch** (Nifty/Bank Nifty support/resistance, USD/INR threshold)
8. **Appendix** (raw data snapshot)

## Conventions

- **Time basis**: IST; all prices as of most recent available close or overnight session
- **Currency**: INR throughout (₹)
- **Priority**: India first, then Asia, then US/Europe (reverse of US-centric environment skills)
- **No API keys** required — all fetches from NSE / openchart / yfinance
- Reports saved to `reports/` and emailed via `scripts/send_report_email.py`

## Relationship to Other Skills

- Complements `indian-market-news-analyst` — environment = numbers; news analyst = narrative
- Complements `economic-calendar-fetcher` — environment includes a 7-day calendar slice; calendar fetcher pulls a deeper / API-sourced list
- Feeds `indian-exposure-coach` as a data input
- Phase 1 input of `indian-investment-advisor` workflow

## Resources

| Resource | Purpose |
|----------|---------|
| `scripts/market_environment.py` | Main CLI |
| `references/india_anchored_framework.md` | India-first analytical framework |
| `references/signal_interpretation.md` | How to read VIX, GIFT Nifty deltas, USD/INR, FII/DII |
| `references/calendar_priorities.md` | India event taxonomy and impact scoring |
