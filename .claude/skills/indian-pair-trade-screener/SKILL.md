---
name: indian-pair-trade-screener
description: Statistical arbitrage pair-trade screener for Indian equity markets (NSE/BSE). Detects cointegrated stock pairs within NSE sectors, computes z-scores, and generates market-neutral long/short entry-exit signals. Default universes — Nifty Bank (HDFCBANK/ICICIBANK, SBIN/BANKBARODA), Nifty IT (TCS/INFY, HCLTECH/WIPRO), Nifty Auto (MARUTI/TATAMOTORS, M&M/BAJAJ-AUTO), Nifty FMCG (HINDUNILVR/ITC, DABUR/MARICO), Nifty Metal (TATASTEEL/JSWSTEEL, HINDALCO/VEDL). Use when user asks for pair trading, stat arb, mean-reversion, or market-neutral strategies on NSE. Handles India-specific shorting constraints via stock-futures (preferred) or intraday cash shorts.
---

# Indian Pair Trade Screener

## Overview

Identifies market-neutral long/short opportunities between two cointegrated NSE-listed equities (e.g., HDFCBANK vs ICICIBANK). The short leg is executed via **stock futures on NSE F&O** (preferred, carry-forward allowed) or **intraday cash short** (must square off same day — SEBI rules prohibit overnight cash shorts for retail).

**Methodology (adapted from US):**
1. Form pair universe from NSE sectoral index constituents
2. Fetch 2-year OHLCV via `NSEDataClient` (no FMP needed)
3. Compute Pearson correlation and OLS hedge ratio (beta)
4. Test cointegration with Augmented Dickey-Fuller (ADF) on the spread
5. Compute current z-score; signal when |z| >= entry threshold
6. Present entry/exit rules and position sizing, with India-specific execution notes

## When to Use

- "Find pair trades in Nifty Bank / Nifty IT / Nifty Auto"
- "Is HDFCBANK vs ICICIBANK cointegrated right now?"
- "Stat arb ideas for Indian markets"
- "Market-neutral NSE ideas"
- User requests mean-reversion setups on NSE

## Prerequisites

- Python 3.9+, with: `numpy`, `pandas`, `statsmodels`, `openchart` or `yfinance`
- `NSEDataClient` in `_shared/` (already available)
- No paid API key required

## Workflow

### Step 1 — Pair universe
Three ways to define the universe:

**Option A (recommended)** — NSE sector key. The script resolves to the curated pair list:
- `BANK` → HDFCBANK/ICICIBANK, KOTAKBANK/AXISBANK, SBIN/BANKBARODA, HDFCBANK/KOTAKBANK
- `IT` → TCS/INFY, HCLTECH/WIPRO, TECHM/INFY, LTIM/MPHASIS
- `AUTO` → MARUTI/TATAMOTORS, M&M/BAJAJ-AUTO, HEROMOTOCO/TVSMOTOR, ASHOKLEY/EICHERMOT
- `FMCG` → HINDUNILVR/ITC, DABUR/MARICO, BRITANNIA/NESTLEIND, COLPAL/EMAMILTD
- `METAL` → TATASTEEL/JSWSTEEL, HINDALCO/VEDL, COALINDIA/NMDC, JINDALSTEL/SAIL
- `OIL` → RELIANCE/ONGC, BPCL/HPCL, IOC/BPCL
- `PHARMA` → SUNPHARMA/DRREDDY, CIPLA/LUPIN, DIVISLAB/BIOCON

**Option B** — Comma-separated symbol list for all-pairs screen: `--symbols HDFCBANK,ICICIBANK,AXISBANK,KOTAKBANK`

**Option C** — Single pair explicit: `--pair HDFCBANK,ICICIBANK`

### Step 2 — Data fetch
Pulls 2 years (default 504 trading days) of daily closes via `NSEDataClient`. If a symbol is unavailable, the script logs a warning and skips.

### Step 3 — Correlation + beta
For each candidate pair:
- Pearson correlation on log-returns (ρ)
- Hedge ratio β from OLS of log(Price_A) on log(Price_B)

Correlation filter (default ρ ≥ 0.70). Pairs below threshold are dropped.

### Step 4 — Cointegration test
Run ADF on the residual series `log(A) − β · log(B)`:
- `p < 0.01` — strong cointegration
- `p < 0.05` — moderate
- `p ≥ 0.05` — rejected (excluded)

Also compute half-life using OLS on the differenced spread:
- half-life < 30 days: fast mean-reversion
- 30–60 days: moderate
- > 60 days: slow (not ideal for short-term pairs trade)

### Step 5 — Z-score
```
z = (spread_today − mean_90d) / std_90d
```

### Step 6 — Signal and India-specific execution

| z-score | Signal |
|---------|--------|
| z > +2.0 | Short A, Long B (via futures for short leg) |
| +1.5 < z <= +2.0 | Monitor (watch) |
| −1.5 <= z <= +1.5 | No trade |
| −2.0 <= z < −1.5 | Monitor (watch) |
| z < −2.0 | Long A, Short B (via futures for short leg) |

**India-specific execution notes emitted in the report:**
- The short leg should be executed via **NSE stock futures** (lot size varies; 1-month / 2-month / 3-month expiry). This is essential for positional pair trades because SEBI rules **do not allow overnight cash short selling for retail**.
- If the short-leg symbol is **not in F&O (no stock futures available)**, restrict the pair trade to **intraday** only (buy+short both squared off before 3:20 PM IST), or swap the legs if symmetry is acceptable.
- Stamp duty (0.003% for equity delivery, 0.002% for futures buy-side) and STT (0.1% delivery / 0.01% futures sell) apply — factor into round-trip cost (~0.15–0.25% per leg).
- Respect the **NSE circuit filters** (daily ±5/10/20%) which can halt a leg mid-trade and break the hedge.

### Step 7 — Report
Markdown report saved to `reports/pair_trade_{sector}_{date}.md` with:
- Top N cointegrated pairs
- Current z-scores
- Entry/exit recommendations
- India-specific execution notes (F&O availability, lot size if known)
- Half-life ranking
- Warnings (decaying correlation, extreme z > |3|, structural break)

## Output Format

```
reports/pair_trade_{BANK|IT|AUTO|…}_YYYY-MM-DD.md
```

Optional JSON alongside: `reports/pair_trade_{sector}_YYYY-MM-DD.json`.

## Running

```bash
# Sector key
python3 .claude/skills/indian-pair-trade-screener/scripts/screen_pairs.py \
  --sector BANK --output-dir reports/

# Custom universe (all pairs)
python3 .claude/skills/indian-pair-trade-screener/scripts/screen_pairs.py \
  --symbols HDFCBANK,ICICIBANK,AXISBANK,KOTAKBANK --output-dir reports/

# Single pair
python3 .claude/skills/indian-pair-trade-screener/scripts/screen_pairs.py \
  --pair HDFCBANK,ICICIBANK --output-dir reports/

# Tune thresholds
python3 .claude/skills/indian-pair-trade-screener/scripts/screen_pairs.py \
  --sector IT --min-correlation 0.75 --entry-z 2.0 --output-dir reports/
```

## Conventions

- **Currency:** INR. All report numbers in ₹.
- **Short leg execution:** prefer NSE stock futures. Intraday cash short only if F&O not available.
- **Data source:** `NSEDataClient` (openchart primary, yfinance fallback).
- **Timezone:** all dates in IST.
- **No FMP or FINVIZ dependency.**
- **Transaction cost assumption:** 0.25% round-trip per leg (combines brokerage + STT + stamp duty + GST + SEBI turnover fees).

## Limitations

- Does not automatically fetch F&O lot size (must be verified manually on NSE F&O page); the report lists pairs where the short leg is likely in F&O based on a static allowlist (updated periodically).
- Cointegration test has limited statistical power with less than 2 years of data; sparsely traded mid-caps may fail ADF even when truly cointegrated.
- Regime changes (M&A, corporate restructuring, sector deregulation) can break a historical pair — user must overlay fundamental awareness.
- Does not account for corporate actions (splits, bonuses); `NSEDataClient` returns adjusted closes, but stock futures have discrete expiry contracts with roll risk.

## Resources

- `scripts/screen_pairs.py` — main screener
- `references/indian_pair_universe.md` — curated list of NSE sector pairs
- `references/shorting_in_india.md` — detailed notes on cash short vs stock futures execution
- `references/cointegration_primer.md` — primer on ADF and mean-reversion for Indian markets
