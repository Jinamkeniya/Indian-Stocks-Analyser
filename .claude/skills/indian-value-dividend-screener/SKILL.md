---
name: indian-value-dividend-screener
description: Screen NSE-listed Indian stocks (default Nifty 500 universe) for high-quality dividend + value opportunities using a two-stage framework. Stage 1 filters on fundamental thresholds (P/E, P/B, dividend yield, debt/equity, RoE, dividend growth). Stage 2 scores candidates on a composite of dividend growth, quality, value, and technical quality. Produces a ranked list for long-term portfolio additions. Use for long-term investment ideas, dividend income focus, value tilts, or when the user asks about dividend-paying Indian stocks.
---

# Indian Value-Dividend Screener

## Overview

Screen NSE-listed equities (default Nifty 500 universe) for stocks that combine **above-average dividend yield**, **reasonable valuation**, **growing dividends**, **quality balance sheet**, and **constructive technicals**. Two-stage funnel:

1. **Stage 1 — Fundamental filter**: P/E < 25, P/B < 3, dividend yield ≥ 1.5%, debt/equity ≤ 1.0 (non-banks), RoE ≥ 12%, 3-year dividend growth ≥ 5%
2. **Stage 2 — Composite scoring** (0-100): Dividend Growth (35%) + Quality/RoE (30%) + Value (20%) + Technicals (15%)

Ranked results are written to `reports/value_dividend_screen_YYYY-MM-DD.md` and optional JSON.

## When to Use

Invoke this skill when the user asks:
- "Show me Indian dividend stocks" / "Dividend screener"
- "Value stocks in India" / "Indian value picks"
- "Long-term portfolio additions" / "Income investments"
- Phase 4 (Long-term Trade Ideas) of the `indian-investment-advisor` workflow
- Portfolio construction for conservative / balanced postures per `indian-portfolio-manager`

## Prerequisites

- Python 3.10+: `openchart`, `yfinance`, `pandas`, `numpy`, `requests`
- No API keys required
- Network access for NSE index constituents, openchart/yfinance OHLCV, and web-sourced fundamentals (yfinance `ticker.info` is primary; Screener.in / Tickertape / moneycontrol are manual fallbacks)

## Universe

**Default**: Nifty 500 (500 largest NSE-listed equities by market cap). This captures the majority of liquid dividend-paying names.

**Optional**:
- `--universe "NIFTY 100"` — narrower, all large-caps
- `--universe "NIFTY MIDCAP 150"` — mid-cap yield opportunities
- `--universe RELIANCE,TCS,ITC,HDFCBANK,...` — custom symbol list

## Universal Exclusions

- **Banks & NBFCs** (excluded by default; capital structures make debt/equity ratios uninformative). Override with `--include-financials` if the user explicitly wants banking yield names like SBI, PSU banks.
- **Recent IPOs** (< 3 years listed) — dividend history insufficient
- **Stocks under SEBI surveillance** (GSM / ASM) — illiquid or under investigation

## Workflow

### Step 1: Run the Screener

```bash
python3 .claude/skills/indian-value-dividend-screener/scripts/screen_value_dividend.py \
  --universe "NIFTY 500" \
  --output-dir reports/
```

Optional flags:
- `--universe <INDEX|symbols>` — default Nifty 500
- `--min-yield 1.5` — minimum dividend yield % (default 1.5)
- `--max-pe 25` — maximum P/E (default 25)
- `--max-pb 3.0` — maximum P/B (default 3.0)
- `--min-roe 12` — minimum RoE % (default 12)
- `--max-de 1.0` — maximum debt/equity (default 1.0)
- `--min-div-growth 5` — minimum 3-year dividend CAGR % (default 5.0)
- `--top-n 20` — top N candidates to include in the report
- `--include-financials` — include banks/NBFCs in universe
- `--json` — emit JSON alongside Markdown

### Step 2: Stage 1 Filter

For each symbol in the universe, pull fundamentals (preferred: yfinance `ticker.info`):
- `trailingPE`, `priceToBook`, `dividendYield` (× 100 for %)
- `returnOnEquity` (× 100 for %)
- `debtToEquity` (fold /100 if yfinance reports as percentage × 100)
- 3-year dividend growth CAGR — computed from `dividends` series (yfinance `ticker.dividends`) if available

A symbol passes Stage 1 if ALL thresholds are met. The script logs the count and reasons for rejection.

### Step 3: Stage 2 Scoring

For each Stage 1 pass, compute four sub-scores (0-100 each) and weight:

**Dividend Growth Score (35%)**
- 3-year CAGR < 5%: 0
- 5-8%: 40
- 8-12%: 60
- 12-15%: 80
- > 15%: 100
- Additional bonus: consecutive years of non-cut dividend (up to +10)

**Quality Score (30%)**
- RoE < 12%: 0
- 12-15%: 50
- 15-20%: 75
- > 20%: 100
- Debt/equity penalty: subtract 10 if D/E > 0.5, 20 if > 0.75

**Value Score (20%)**
- P/E-based (sector-normalized): stocks in cheaper half of sector get higher score
- P/B-based: similar
- Score = simple average of P/E-percentile-inverse and P/B-percentile-inverse within the same sector

**Technical Score (15%)**
- Above 200-day MA: +50
- Above 50-day MA: +25
- Within 15% of 52-week high: +15
- 10% breakout confirmation: +10

Composite = 0.35 × DivGrowth + 0.30 × Quality + 0.20 × Value + 0.15 × Technical

### Step 4: Ranking and Grading

- **A grade (80-100)**: Strong conviction — high yield + growing + quality + reasonable value + constructive technicals
- **B grade (65-79)**: Good quality — minor flaws in one area (e.g., slightly expensive, or technicals mixed)
- **C grade (50-64)**: Acceptable — multiple weaknesses but passes Stage 1 filters
- **D grade (< 50)**: Marginal — does not make the top report

Report top 20 (default) sorted by composite score.

### Step 5: Report

Markdown report at `reports/value_dividend_screen_YYYY-MM-DD.md`:

1. **Summary**: universe size, Stage 1 pass count, top-N final candidates
2. **Top Candidates Table**: Rank, Symbol, Sector, Price, P/E, P/B, Yield, RoE, D/E, 3Y DivCAGR, Score, Grade
3. **Per-Candidate Brief** (top 5-10): narrative explanation of why this stock scored high
4. **Rejected Stocks (Stage 1)**: symbol + failed threshold(s) (for transparency)
5. **Methodology appendix**: thresholds and weights used

Email via `scripts/send_report_email.py` after saving.

## Conventions

- Currency: INR throughout
- All prices via NSEDataClient; fundamentals via yfinance `ticker.info` with explicit stale-data warnings
- Exclude `SUSPENDED` / `DEBARRED` / `ASM` symbols if NSE session returns such flags
- Language: English

## Limitations

- yfinance `ticker.info` is periodically stale or incomplete for some Indian stocks; the script flags missing fields and uses conservative defaults
- Dividend CAGR calculation assumes non-dilution (bonus / split-adjusted); if user spots a discrepancy, verify via Screener.in manually
- Financial-sector screening (banks/NBFCs) needs specialized metrics (NIM, CRAR, NPA, P/ABV) — deliberately excluded by default; a separate bank-specific screener would be a future enhancement

## Resources

| Resource | Purpose |
|----------|---------|
| `scripts/screen_value_dividend.py` | Main CLI |
| `references/stage1_criteria.md` | Thresholds and rationale for fundamental filters |
| `references/composite_scoring.md` | 4-factor scoring formulas and grade bands |
| `references/indian_dividend_context.md` | Indian dividend taxation, cadence, common patterns |
| `references/sector_adjustments.md` | Sector-specific threshold variations |
