---
name: indian-dividend-review-monitor
description: Monitor a dividend-focused Indian portfolio for forced-review triggers. Runs five trigger checks (T1 dividend cut/skip, T2 coverage deterioration, T3 credit stress via CRISIL/ICRA proxies, T4 SEBI Reg 30 regulatory intimations, T5 structural price decline) on each holding and produces an OK/WARN/REVIEW state with action guidance. Use as a weekly/monthly safety net for dividend holdings, or Phase 1 of `indian-portfolio-analyzer` when the portfolio contains significant dividend stocks.
---

# Indian Dividend Review Monitor

## Overview

Watch a dividend-focused Indian equity portfolio for signs of distress. This skill takes a CSV of dividend holdings (or consumes output from `indian-portfolio-manager`) and runs five trigger families (T1 – T5). Each trigger fires at **WARN** (investigate) or **REVIEW** (reduce/exit candidate) level, and the skill produces an OK/WARN/REVIEW state per holding.

Unlike `indian-value-dividend-screener` (which finds new dividend stocks) or `indian-portfolio-manager` (which analyzes the whole book), this skill specializes in **catching a deteriorating dividend payer before the next dividend is cut**.

## When to Use

Invoke this skill when the user asks:
- "Check my dividend stocks for risk" / "Dividend portfolio health check"
- "Is any of my dividend holdings in trouble?"
- "Should I worry about [dividend stock]?"
- Weekly / monthly as part of `indian-portfolio-analyzer` workflow
- After any SEBI adverse disclosure on a held name

## Prerequisites

- Python 3.10+: `openchart`, `yfinance`, `requests`, `kiteconnect`, `pyotp`
- Holdings sourced from Zerodha Kite Connect (default) with CSV fallback. See repo `CLAUDE.md` for one-time Kite setup. CRISIL/ICRA news still uses WebSearch
- Input modes (in priority order): explicit `--symbols`, `--holdings-csv`, `--portfolio-json`, or implicit Kite/CSV via `--source`

## Trigger Framework

Five independent trigger families. Each symbol is evaluated against all five.

### T1 — Dividend Cut / Skip

Detect whether the most recent dividend was **cut, skipped, or materially reduced** vs historical pattern.

- **WARN**: annual dividend lower than prior year by 10-30%
- **REVIEW**: annual dividend cut by > 30%, OR a skipped interim / final dividend for a known regular payer (≥ 3 consecutive prior paying years)

### T2 — Coverage Deterioration

Payout-ratio based. Dividend paid vs earnings or free cash flow.

- **WARN**: payout ratio 75-100% (flirting with unsustainable) OR YoY decline in EPS while maintaining dividend
- **REVIEW**: payout ratio > 100% OR OpCF < Dividends paid for 2+ consecutive years

### T3 — Credit Stress (CRISIL / ICRA / yields)

External indicators of balance-sheet stress.

- **WARN**: CRISIL/ICRA rating downgrade by one notch; negative outlook watch; bond-yield spread widening
- **REVIEW**: Downgrade to below AA, default/restructuring news, promoter pledge increase > 15 percentage points

Because structured rating data requires paid APIs, this skill uses WebSearch/WebFetch queries on CRISIL and ICRA news releases, plus NSE disclosure trends (promoter pledge filings). The script produces search queries and the LLM interprets results.

### T4 — SEBI Regulatory / Reg 30 Intimations

SEBI Listing Obligations (LODR) Regulation 30 requires listed companies to intimate material events (SFIO, ED action, adverse orders, auditor resignations, CEO exits, large contract losses, etc.). These are disclosed on NSE's Corporate Announcements page.

- **WARN**: Any Reg 30 disclosure in the trailing 30 days that is not routine (board meeting, dividend, etc.)
- **REVIEW**: Auditor resignation, SFIO / CBI / ED investigation, promoter exit, adverse regulatory order, material contract loss

This is the SEBI equivalent of US SEC 8-K filings. The skill guides the user to check NSE disclosures; automated parsing is best-effort.

### T5 — Structural Price Decline

Technical confirmation that the market sees distress.

- **WARN**: Price below MA200 AND down 15-25% from 52-week high
- **REVIEW**: Price below MA200 AND MA50 below MA200 (death cross) AND down > 30% from 52-week high

This is a lagging indicator but valuable confirmation of T1-T4 signals.

## Workflow

### Step 1: Supply Holdings

In priority order (first match wins):
- `--no-portfolio --symbols ITC,COALINDIA,POWERGRID` — explicit symbol list, no portfolio loaded
- `--holdings-csv path/to/holdings.csv` — explicit CSV (same format as `indian-portfolio-manager`)
- `--symbols ITC,COALINDIA,POWERGRID,NTPC,TCS` — comma-separated override
- `--portfolio-json reports/portfolio_analysis_YYYY-MM-DD.json` — consume `indian-portfolio-manager` output
- (default) `--source auto` — load from Zerodha Kite Connect, fall back to `portfolios/my_holdings_pm.csv`

### Step 2: Run Monitor

Default — Kite-sourced (with CSV fallback):

```bash
python3 .claude/skills/indian-dividend-review-monitor/scripts/monitor_dividends.py \
  --output-dir reports/
```

Force CSV-only:

```bash
python3 .claude/skills/indian-dividend-review-monitor/scripts/monitor_dividends.py \
  --source csv --holdings-csv portfolios/my_holdings_pm.csv \
  --output-dir reports/
```

Generic mode (no portfolio):

```bash
python3 .claude/skills/indian-dividend-review-monitor/scripts/monitor_dividends.py \
  --no-portfolio --symbols ITC,COALINDIA,POWERGRID --output-dir reports/
```

Optional flags:
- `--source {auto,kite,csv}` — portfolio source strategy when no explicit input given (default `auto`)
- `--no-portfolio` — skip portfolio loading entirely; requires `--symbols`
- `--lookback-days 365` — dividend history window
- `--web-search` — emit suggested WebSearch queries for T3 (CRISIL/ICRA) and T4 (SEBI) manual verification
- `--json` — emit JSON alongside Markdown

### Step 3: Interpret Report

Each holding is flagged with one of:
- **OK** — no triggers fired
- **WARN** — at least one trigger at WARN level; monitor closely
- **REVIEW** — at least one trigger at REVIEW level; reduce or exit candidate

The report lists per-holding:
- All trigger states (T1 – T5) with values / evidence
- Overall state (worst of the five)
- Recommended action (MAINTAIN / REDUCE / EXIT)

### Step 4: Manual Verification (T3 / T4)

For WARN or REVIEW trigger on T3 or T4, the skill emits WebSearch queries for the user (or the LLM) to run:
- `CRISIL rating action [SYMBOL] [current year]`
- `ICRA downgrade [SYMBOL]`
- `[SYMBOL] SEBI disclosure [last 30 days] site:nseindia.com`

The output report includes these queries in the "Manual Verification Queue" section.

## Output Format

Markdown report at `reports/dividend_review_YYYY-MM-DD.md`:

1. **Summary**: # holdings evaluated, # OK / WARN / REVIEW
2. **REVIEW-flagged Holdings**: each with full trigger detail and recommended action
3. **WARN-flagged Holdings**: trigger detail, lighter action
4. **OK Holdings**: brief summary line each
5. **Manual Verification Queue**: WebSearch queries needed for T3 / T4 interpretation
6. **Methodology Notes**: trigger definitions

## Conventions

- Currency: INR throughout
- Review cadence: weekly for WARN-flagged, monthly baseline for all holdings
- All tickers: NSE symbols (no suffix in display)
- Reports saved to `reports/` and emailed via `scripts/send_report_email.py`

## Resources

| Resource | Purpose |
|----------|---------|
| `scripts/monitor_dividends.py` | Main CLI |
| `references/trigger_framework.md` | Full T1-T5 definitions, thresholds |
| `references/sebi_reg30_guide.md` | What counts as material under LODR Reg 30 |
| `references/credit_stress_signals.md` | CRISIL/ICRA rating scales, Indian bond-yield proxies |
| `references/dividend_cadence_patterns.md` | Common Indian dividend patterns and red flags |
