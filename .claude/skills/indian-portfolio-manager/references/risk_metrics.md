# Risk Metrics — Indian Equity Portfolios

## Portfolio Beta (vs Nifty 50)

Beta measures systematic risk relative to the Nifty 50 benchmark.

**Computation:** For each position, compute β = Cov(stock_returns, nifty_returns) / Var(nifty_returns) using 252 trading days of log returns. Portfolio β = weighted average of position betas by market value.

| Beta Range | Posture |
|------------|---------|
| β < 0.7 | Strongly defensive (FMCG-heavy, healthcare, utilities) |
| 0.7 ≤ β < 0.9 | Mildly defensive |
| 0.9 ≤ β ≤ 1.1 | Market-like |
| 1.1 < β ≤ 1.3 | Mildly aggressive (growth tilt) |
| β > 1.3 | Aggressive (small-cap / high-growth heavy) |

- Portfolio β > 1.5: flag as **HIGH volatility** posture
- Individual position β > 1.8: flag as high-vol position

## Annualized Volatility (σ)

σ_annual = σ_daily × √252

Historical guidance for Indian equities:
- Nifty 50 annual vol: ~16-18% in normal regimes, 22-28% during stress
- Mid-cap stocks: ~22-28%
- Small-cap stocks: ~30-40%
- Individual large-cap: 20-30%; individual small-cap: 40-60%

If portfolio σ > 25%: heightened volatility; consider defensive ballast.

## Sharpe Ratio

Sharpe = (annualized_return − risk_free_rate) / annualized_vol

- Risk-free rate: use current **India 91-day T-bill** yield (typically 6.25–7.00%)
- Interpretation:
  - Sharpe < 0: portfolio underperforming risk-free
  - 0–0.5: weak risk-adjusted return
  - 0.5–1.0: acceptable
  - 1.0–2.0: good
  - > 2.0: excellent (but verify; rare over long horizons)

## Maximum Drawdown (MDD)

MDD over rolling 252 days on the reconstructed equity curve. For Indian equities:
- Nifty 50: peak-to-trough drawdowns of 8-12% in mild corrections, 20-35% in bear markets (2008, March 2020, Oct-Nov 2021 mini, 2022)
- Mid / small caps: typically 1.5-2× Nifty drawdown

Flags:
- Portfolio MDD > 25% vs Nifty MDD of <10%: concentration or high-beta problem
- Portfolio MDD consistently > 2× Nifty MDD: systematic drag

## Historical Value at Risk (VaR 95%)

VaR 95% = 5th-percentile of daily log returns (converted to %). It represents the worst 5% daily outcome.

Typical Indian portfolio VaR 95%: −1.5% to −2.5% (a well-diversified Nifty-correlated book).

- VaR 95% more negative than −3.5%: elevated single-day tail risk
- VaR 95% more negative than −5%: very aggressive / concentrated posture

## India-Specific Considerations

### Lower circuit / upper circuit
Individual NSE stocks have circuit limits (2%, 5%, 10%, or 20% depending on derivatives eligibility and prior volatility). Small- and micro-caps with 5% or 10% circuit can have extended one-way moves that break daily-VaR assumptions. Positions in such names should be stress-tested with wider stops.

### F&O / stock-futures volatility
Nifty 50 and Bank Nifty constituents with stock-futures tend to have tighter circuits (20%) and deeper liquidity; non-F&O stocks are more prone to volatility spikes.

### INR currency risk (for FII-exposed portfolios)
For portfolios concentrated in USD-revenue names (IT, pharma), USD/INR weakness hurts. Conversely, importers (oil marketing, aviation) suffer when USD/INR rises.

### RBI policy rate transmission
The 10-year G-Sec yield tracks RBI repo (currently ~6.50%). Banking and rate-sensitive positions (auto, realty, capital goods) respond to rate changes with a 1-3 quarter lag.

## Hedging Considerations (not computed by this skill, but flag)

If portfolio β > 1.3 and MDD concerns are raised by `indian-market-top-detector`, consider:
- Nifty PUT options (long-dated, OTM)
- Reducing equity exposure per `indian-exposure-coach` CASH_PRIORITY signal
- Rotating to defensives (FMCG / Pharma / Large PSU banks)
