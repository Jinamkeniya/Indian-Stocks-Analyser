---
name: indian-portfolio-manager
description: Comprehensive Indian equity portfolio analysis. Fetches live holdings from Zerodha Kite Connect (default) with automatic CSV fallback, enriches via NSE data client, analyzes asset allocation (NSE sectors, SEBI market-cap tiers), diversification (HHI, correlation), risk metrics (beta vs Nifty 50, max drawdown, VaR), per-position evaluation (HOLD/ADD/TRIM/SELL), and generates STCG/LTCG-aware rebalancing recommendations with INR amounts. Use when user requests Indian portfolio review, holdings analysis, risk assessment, rebalancing, or any portfolio-level question about NSE/BSE stocks.
---

# Indian Portfolio Manager

## Overview

Analyze and manage an Indian equity portfolio. Holdings are sourced live from Zerodha Kite Connect (Personal API, free tier) by default, with an automatic fallback to a CSV snapshot at `portfolios/my_holdings_pm.csv` if Kite is unavailable. The skill performs comprehensive analysis covering asset allocation, diversification, risk metrics, individual position evaluation, and rebalancing recommendations. All calculations and reports use INR; benchmark is Nifty 50 by default.

Pass `--source csv` to bypass Kite, or `--no-portfolio` to refuse the request (this skill requires a portfolio).

## When to Use

Invoke this skill when the user requests:
- "Analyze my portfolio" / "Review my holdings"
- "What's my asset allocation?" / "Check my sector exposure"
- "Is my portfolio concentrated?" / "What's my portfolio beta?"
- "Should I rebalance?" / "What should I trim or add?"
- "How's my portfolio doing?" / "Portfolio performance review"
- Any request involving portfolio-level analysis for Indian (NSE/BSE) stocks

## Prerequisites

- Python 3.10+ with `openchart`, `yfinance`, `pandas`, `numpy`, `requests`, `kiteconnect`, `pyotp`
- Zerodha Kite Connect Personal API credentials in `.env` (default source). One-time setup via `python3 scripts/kite_setup.py`. See repo `CLAUDE.md` for full Kite setup walkthrough.
- Optional buy-date overlay at `portfolios/buy_dates.json` (Kite's API does not return purchase dates). Bootstrap once with `python3 scripts/seed_buy_dates_from_csv.py`.
- Optional CSV snapshot at `portfolios/my_holdings_pm.csv` for offline / fallback use.

### Portfolio Source Modes

The `--source` flag controls where holdings come from:
- `auto` (default) — try Kite Connect; if it fails (token expired, network, missing credentials), fall back to CSV.
- `kite` — Kite only; raise error on failure.
- `csv` — skip Kite entirely; read from `--holdings-csv` or default `portfolios/my_holdings_pm.csv`.

### Holdings Schema (Kite live + CSV fallback)

Both sources are normalized to the same shape:
- `symbol` — NSE/BSE symbol without suffix (e.g., `RELIANCE`, `TCS`, `HDFCBANK`)
- `quantity` — Number of shares held (integer)
- `avg_cost` — Average cost per share in INR

Enriched fields (when available):
- `buy_date` — YYYY-MM-DD (from `portfolios/buy_dates.json` overlay when source is Kite; from CSV column otherwise; used for STCG/LTCG determination)
- `sector` — NSE sector name (auto-filled if blank)
- `account_type` — `demat` (default), or value from CSV/Kite exchange field
- `quantity_long_term` — for tax-tag accuracy on partially aged positions

Account equity can be inferred (`sum(quantity * current_price) + cash`) or provided via `--cash-balance` flag.

## Workflow

### Step 1: Load Holdings and Enrich

Run the analyzer (defaults to Kite Connect with CSV fallback):

```bash
python3 .claude/skills/indian-portfolio-manager/scripts/analyze_portfolio.py \
  --output-dir reports/
```

Force CSV-only mode:

```bash
python3 .claude/skills/indian-portfolio-manager/scripts/analyze_portfolio.py \
  --source csv --holdings-csv portfolios/my_holdings_pm.csv --output-dir reports/
```

Optional flags:
- `--source {auto,kite,csv}` — portfolio source strategy (default `auto`)
- `--holdings-csv path/to/holdings.csv` — explicit CSV path (used with `--source csv` or as fallback)
- `--no-portfolio` — exits cleanly; this skill requires a portfolio (route generic requests to `indian-investment-advisor`)
- `--cash-balance 50000` — include uninvested INR cash
- `--benchmark "NIFTY 50"` — override default benchmark
- `--top-positions 10` — number of positions for detailed per-position analysis (default 10)
- `--json` — also emit structured JSON alongside the Markdown report
- `--risk-free-rate 7.0` — annualized India 91-day T-bill rate in % (default 6.5)

The script fetches current prices, 252-day history, and sector tags for every symbol using `_shared/nse_data_client.py`.

### Step 2: Portfolio-Level Analysis

The script automatically computes and emits:

**Asset Allocation** (see `references/asset_allocation.md`):
- Asset class split (equity vs cash vs alternatives if flagged)
- NSE sector breakdown (Banking, IT, Pharma, FMCG, Auto, Metal, Realty, Energy, Infra, PSU Bank, etc.)
- SEBI market-cap tiers: Large-cap (Top 100), Mid-cap (101-250), Small-cap (251+)
- Top 10 holdings table

**Diversification** (see `references/diversification.md`):
- Herfindahl-Hirschman Index (HHI) for concentration
- Top-5 / Top-10 concentration %
- Pairwise correlation matrix (top 10 positions) via 252-day returns
- Flag if single position >10% or sector >30%

**Risk** (see `references/risk_metrics.md`):
- Portfolio beta vs Nifty 50 (weighted average of position betas)
- Annualized volatility (σ) and Sharpe ratio (using 91-day T-bill as risk-free)
- Max drawdown over 252 days
- Historical VaR (95th percentile)
- High-volatility position flag (β > 1.5)

**Performance** (see `references/performance_review.md`):
- Unrealized P&L (INR + %) per position and aggregate
- Winners vs Losers ratio
- Positions near 52-week highs / lows
- Vs Nifty 50 YTD / 1-year comparison

### Step 3: Per-Position Deep Dive

For the top N positions by portfolio weight, the script produces:
- Current valuation snapshot (price, cost, unrealized %)
- Technical status (MA50 / MA200 position, trend)
- Fundamental snapshot (market cap, P/E if available)
- STCG vs LTCG classification if `buy_date` supplied
- Recommendation: **HOLD / ADD / TRIM / SELL** with rationale (see `references/position_evaluation.md`)

For positions that require deep fundamental review, delegate to the `indian-stock-analysis` skill. Do not duplicate that work here.

### Step 4: Rebalancing Recommendations

Rules (see `references/rebalancing.md`):
- **TRIM** if position >15% of portfolio, or sector >35%, or position unrealized +50% with technical weakness
- **ADD** if position <2% but rated ADD, or sector underweight vs target
- **CASH DEPLOY** if cash > 10% of portfolio
- **Tax impact** per trim: compute STCG (15%) or LTCG (10%, with Rs 1 lakh annual exemption tracked)
- **Priority**: Immediate (risk reduction) → High (major drift) → Medium (moderate drift) → Low (fine-tune)

For each proposed trim/add, the user can chain the `indian-position-sizer` skill to compute precise share counts with ATR-based stops.

### Step 5: Report Generation

The script writes `reports/portfolio_analysis_YYYY-MM-DD.md` (and optionally `.json`) using the template at `assets/report_template.md`. After saving, email the report per repo convention:

```bash
python3 scripts/send_report_email.py reports/portfolio_analysis_YYYY-MM-DD.md
```

## Output Format

The Markdown report follows this structure (see `assets/report_template.md` for the full template):

1. **Executive Summary** (3-5 bullets: health, strengths, risks, recommendations)
2. **Holdings Overview** (summary table, total value, cash %)
3. **Asset Allocation** (sector breakdown, market-cap tiers, top 10 holdings)
4. **Diversification Analysis** (HHI, concentration flags, correlation highlights)
5. **Risk Assessment** (beta, drawdown, VaR, risk zones)
6. **Performance Review** (absolute + benchmark-relative, winners/losers)
7. **Position Analysis** (top 10 positions with HOLD/ADD/TRIM/SELL)
8. **Rebalancing Recommendations** (prioritized actions with INR + tax impact)
9. **Action Items** (immediate / medium-term / monitoring)
10. **Appendix** (full holdings table, methodology notes)

## Conventions

- Currency: INR throughout (₹), never USD
- Tickers: NSE symbol display (no `.NS` suffix in report; `.NS` used only internally when calling yfinance)
- Benchmarks: Nifty 50 (`^NSEI`) default; Nifty Next 50, Nifty 500, and Sensex supported
- Tax: STCG 15% (<12 months), LTCG 10% (>12 months, >₹1L exempt); dividend at slab rate
- Market-cap tiers: SEBI/AMFI (Top 100 large, 101-250 mid, 251+ small)
- Language: All analysis and reports in English
- Reports: Saved to `reports/`; emailed via `scripts/send_report_email.py`

## Error Handling

- **Missing holdings CSV**: Ask user for path or offer `assets/sample_portfolio.csv` template
- **Invalid symbol**: Skip row, log warning, continue analysis
- **Price fetch failure**: Use last-available close from CSV; flag in report
- **Empty portfolio**: Offer portfolio construction guidance; suggest `indian-value-dividend-screener` or `indian-vcp-screener`

## Resources

| Resource | Purpose |
|----------|---------|
| `scripts/analyze_portfolio.py` | Main analyzer CLI (reads CSV, fetches data, emits report) |
| `assets/sample_portfolio.csv` | Template for user holdings |
| `assets/report_template.md` | Markdown report structure |
| `references/asset_allocation.md` | NSE sector taxonomy, SEBI tiers, target allocations |
| `references/diversification.md` | HHI computation, concentration thresholds, correlation |
| `references/risk_metrics.md` | Beta, VaR, drawdown, Sharpe formulas for Indian market |
| `references/position_evaluation.md` | HOLD/ADD/TRIM/SELL decision framework |
| `references/rebalancing.md` | Rebalancing rules, STCG/LTCG impact, prioritization |
| `references/performance_review.md` | Benchmark comparison methodology |
