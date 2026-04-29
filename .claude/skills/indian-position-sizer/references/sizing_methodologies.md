# Position Sizing Methodologies for Indian Markets

## Fixed Fractional Method

Risk a fixed percentage of account per trade (default: 1%).

**Formula**: `shares = (account_size × risk_pct%) / (entry_price - stop_price)`

**Example**: Account ₹10L, entry ₹2,450, stop ₹2,380, risk 1%
- Risk per share = ₹70
- INR risk = ₹10,000
- Shares = 142

## ATR-Based Method

Uses Average True Range to set stop distance dynamically.

**Formula**: `stop = entry - (ATR × multiplier)`, then apply fixed fractional.

Recommended ATR multipliers for Indian stocks:
- Large-cap (Nifty 50): 1.5-2.0x ATR
- Mid-cap: 2.0-2.5x ATR
- Small-cap: 2.5-3.0x ATR

## Kelly Criterion

Optimal bet sizing based on edge.

**Formula**: `Kelly% = W - (1-W)/R` where W = win rate, R = avg_win/avg_loss

**Half-Kelly recommended** to account for estimation error.

Budget mode returns % allocation; shares mode divides budget by risk-per-share.

## Portfolio Constraints

- **Max position %**: Prevents single-stock concentration (recommended: 5-10% for Indian mid/small-caps, 10-15% for large-caps)
- **Max sector %**: Prevents sector concentration (recommended: 20-30%)
- **F&O lot size**: When trading derivatives, shares are rounded down to lot multiples

## Indian Market Considerations

- NSE F&O lot sizes vary by stock (check NSE circulars)
- Circuit limits (5%/10%/20%) can prevent stop-loss execution in small-caps
- Higher impact cost in mid/small-caps — factor slippage into risk-per-share
- T+1 settlement means capital is blocked next day
