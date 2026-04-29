# Cointegration Primer for Indian Equity Pair Trading

This reference explains the statistics the screener uses, with India-specific notes.

## What is cointegration?

Two time series are **cointegrated** if a linear combination of them is stationary (mean-reverting), even though each series individually has a unit root (i.e., is non-stationary).

Formally: `log(A_t) − β · log(B_t) = u_t` where `u_t` is stationary.

Intuition: two stocks that share underlying business dynamics (same sector, similar customer base) tend to have prices that drift together, even if each price is trending upward. Their *spread* is stable.

## Correlation vs cointegration

| Property | Correlation | Cointegration |
|----------|-------------|---------------|
| Measures | Short-term co-movement of returns | Long-term equilibrium of price levels |
| Required for pair trading | Necessary but not sufficient | Necessary and sufficient |
| Test | Pearson's ρ on log-returns | Augmented Dickey-Fuller (ADF) on spread |
| Timescale | Days to weeks | Weeks to years |

## ADF test step by step

For spread `s_t = log(A_t) − β · log(B_t)`:

1. Regress Δs_t on s_{t-1} and lagged differences.
2. Test statistic: coefficient of `s_{t-1}`, divided by its standard error.
3. Null hypothesis: spread has a unit root (non-stationary).
4. Reject if p-value < 0.05.

### Interpreting the p-value

| p-value | Interpretation | Action |
|---------|----------------|--------|
| < 0.01 | Strongly cointegrated | Trade with confidence |
| 0.01–0.05 | Moderately cointegrated | Trade with modest sizing |
| 0.05–0.10 | Weak evidence | Watch list; small size |
| > 0.10 | No cointegration | Skip |

### ADF caveats for Indian data

- **Stock splits / bonuses:** `NSEDataClient` adjusts closes, but older NSE data pre-2007 may have gaps.
- **Illiquidity:** penny stocks or mid-caps with low volume can produce misleading ADF stats.
- **Corporate events:** a merger/demerger creates a level shift the ADF will interpret as non-stationarity.
- **Index inclusion / deletion:** one-off passive flows create structural breaks.

## Half-life of mean-reversion

Once cointegration is established, estimate how quickly the spread returns to its mean:

Fit the Ornstein-Uhlenbeck-equivalent discrete AR(1) model:
`Δs_t = φ · s_{t-1} + ε_t`

Half-life in days: `T_{1/2} = −ln(2) / ln(1 + φ)`

| Half-life | Interpretation |
|-----------|----------------|
| < 20 days | Fast mean-reversion; high turnover pair |
| 20–60 days | Normal range; typical NSE sector pair |
| 60–120 days | Slow; large-cap pair with fundamental trend |
| > 120 days | Too slow; spread may be drifting |

For **Indian pairs**, most reliable NSE sector pairs (e.g., HDFCBANK/ICICIBANK) cluster around **30–60 days** half-life. Mid-cap pairs have more noise and often fail the 120-day threshold.

## z-score trade thresholds

After confirming cointegration, the current z-score tells you the deviation magnitude:

`z_t = (s_t − μ_{rolling_90}) / σ_{rolling_90}`

| |z| range | Signal | Position |
|---|--------|--------|----------|
| 0–1.0 | No trade | Flat |
| 1.0–1.5 | Edge inadequate | Flat |
| 1.5–2.0 | Watch list | Prepare orders |
| 2.0–2.5 | Entry | Open half-size |
| 2.5–3.0 | Strong entry | Full size |
| > 3.0 | Likely regime break | Stop-loss / re-evaluate |

## Why not just use correlation?

Two stocks can have 95% correlation (returns move together) while having cointegration p-value = 0.30 (prices diverging slowly over years). Trading solely on correlation will eventually bleed as the spread drifts — you cover the short at a big loss because "relative" kept getting more relative. Cointegration is the hedge against this.

## Common pitfalls specific to Indian markets

1. **Post-merger pairs** — HDFC + HDFCBANK merger (July 2023) killed that pair. PVR + INOX merger (2023) killed the entertainment pair.
2. **Nifty/Sensex rebalancing** — a stock entering Nifty 50 gets a passive flow bump (~1.5% of free-float adjusted mcap). This can push its spread out of equilibrium for weeks.
3. **Promoter pledge surge** — a sudden pledge increase (see Adani Group 2023) can destroy cointegration with any related name.
4. **Budget Day (early February) and RBI MPC days** — intra-day vol spikes break short-term ADF; avoid running fresh screens the afternoon of a policy event.
5. **Q4 results concentration (April–May)** — stocks report earnings on different days. A pair where one reports early and the other late can see temporary z-score extremes that do *not* represent cointegration violations.

## When to re-test the pair

- **Weekly:** refresh z-score and correlation check
- **Monthly:** re-run ADF with latest 2-year window
- **After any major event** (earnings, rating action, corporate action): manual review

## Further reading

- Engle & Granger (1987) — Co-Integration and Error Correction
- NSE India: Trading and Clearing Circulars on F&O and SLBM
- SEBI (Investor Awareness) — Guidelines on Short Selling Rules in Indian Securities Market
