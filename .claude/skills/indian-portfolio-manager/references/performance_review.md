# Performance Review Methodology

## Benchmark Selection

Default benchmark: **Nifty 50** (`^NSEI`).

Alternative benchmarks depending on portfolio tilt:
- **Nifty 500**: broader cap coverage (500 stocks); better benchmark for a diversified 30+ position portfolio
- **Nifty Next 50**: if portfolio is mid-cap-heavy
- **Nifty Midcap 150 / Nifty Smallcap 250**: if portfolio is entirely mid/small-cap
- **Nifty 50 Equal Weight**: useful to gauge concentration bias in cap-weighted Nifty

## Return Calculation

- **Unrealized return**: simple sum of (current − cost) / cost across all open positions, weighted by cost
- **Time-weighted return (TWR)**: preferred for comparing across portfolios with different cashflow timing; requires tracked inflows/outflows (not supported in the MVP CSV — assumed 0 cashflows after initial purchase)
- **Money-weighted return (MWR / IRR)**: requires cashflow history; same caveat

For the MVP CSV (no cashflow log), the script reports **unrealized P&L %** as the headline return and compares to the benchmark's **trailing 252-day return** as a rough point-in-time benchmark.

## Alpha vs Benchmark

Alpha = portfolio return − benchmark return (over same window). The skill reports this as `alpha_pct`.

Interpretation:
- |Alpha| < 2%: within noise — portfolio is tracking the benchmark
- +2% to +10%: outperforming; verify it's not from a single-lucky pick
- +10%+: significant outperformance — check concentration and beta before celebrating
- −2% to −10%: underperforming; check sector tilt and position-level P&L
- −10%+ or worse: significant underperformance; requires a thorough review

## Winners vs Losers

- **Win rate**: winners / total positions
- Healthy portfolios: 55–75% winners in a bull market, can drop to 35–50% in corrections
- A low win rate + high absolute return is fine — means 2–3 big winners are carrying the book
- A high win rate + low return means many small winners but no large ones — consider concentrating capital

## Best / Worst Position Analysis

- Top 5 gainers: celebrate, but flag any > +100% unrealized for TRIM candidacy (profit-taking)
- Top 5 losers: each needs thesis review
  - Down 5–15%: normal drawdown, likely HOLD
  - Down 15–30%: thesis check required; invoke `indian-stock-analysis` for deep review
  - Down > 30%: likely SELL or ADD (double-down), but only with refreshed thesis — no in-between

## Market Context (qualitative overlay)

Always interpret portfolio returns in context of the broader market:
- **Strong bull market** (Nifty +20% YoY): portfolio should be up 15–30% to not lag badly
- **Sideways market** (Nifty ±5%): +5-10% alpha is excellent; flat is acceptable
- **Correction** (Nifty −10% or more): preservation of capital is the goal; beating the index downward by 5% is outperformance
- **Bear market** (Nifty −20%+): cash preservation and defensive positioning dominate

Check these context skills before interpreting returns:
- `indian-macro-regime-detector` — 1-2 year structural posture
- `indian-sector-analyst` — sector leadership
- `indian-market-top-detector` / `indian-ftd-detector` — tactical regime

## Benchmarking Caveats

- The trailing 252-day benchmark return is **point-in-time**; it is not dividend-reinvested (TR basis is ~1-2% higher than PR). The Nifty 50 TR Index (`^NSEITR` if available) is a better benchmark for mature portfolios.
- A concentrated 10-position portfolio may diverge from benchmark in both directions — this is the cost of active selection.
- Multi-year benchmarking (3-yr / 5-yr rolling) is more diagnostic than a single 252-day snapshot.
