# Rebalancing Framework — Indian Portfolio

## Philosophy

Rebalancing is **risk management first, return enhancement second**. The goal is to keep the portfolio within its stated risk budget (weight caps, sector caps, cash thresholds). Return enhancement comes from trimming into strength and redeploying into emerging leaders.

## Priority Tiers

### HIGH Priority (act this week)
- Single position > 15%
- Single sector > 35%
- Confirmed thesis breaks (SELL-rated)
- Credit / governance flags raised by `indian-dividend-review-monitor`

### MEDIUM Priority (act this month)
- Allocation drift: large-cap / mid-cap / small-cap deviation > 10% from target
- Cash > 10% with `indian-exposure-coach` = NEW_ENTRY_ALLOWED
- Sector between 25–35% and `indian-sector-analyst` flags unfavorable rotation

### LOW Priority (act opportunistically)
- Position weight 10–15% (monitor, not yet binding)
- Sector 20–25%
- Fine-tuning the market-cap mix

## Tax-Aware Execution

Indian capital gains tax on listed equities (cash market):

| Holding period | Regime | Tax | Exemption |
|----------------|--------|-----|-----------|
| < 12 months | STCG | 15% on gains | None |
| ≥ 12 months | LTCG | 10% on gains > ₹1 lakh | ₹1L per financial year (aggregate) |

**Dividends** are taxed at slab rate (post-FY21 dividend distribution tax abolition). TDS @ 10% if dividend > ₹5,000 per company.

**STT** (Securities Transaction Tax): 0.001% on sell (delivery); higher on intraday/F&O. Small but non-zero.

### Tax Optimization Rules

1. **Whenever possible, trim LTCG before STCG** if both options exist (10% vs 15%, plus the ₹1L exemption)
2. **Harvest losses** in the same financial year to offset gains (STCG losses can offset STCG or LTCG gains; LTCG losses only offset LTCG)
3. **Stage exits across fiscal year boundaries** (Apr 1 cutoff) to spread LTCG exemption usage across years
4. **Avoid bed-and-breakfasting**: India has no wash-sale rule, but selling and repurchasing same-day is not allowed on delivery (use "BTST" with caution)

### STCG vs LTCG Tax Impact (per ₹1 lakh gain, illustrative)

- STCG: pay ₹15,000 tax
- LTCG (within ₹1L exemption): pay ₹0
- LTCG (above ₹1L): pay ₹10,000 on the taxable portion

For two otherwise-identical trim candidates, **defer the STCG trim or choose the LTCG alternative** — saves 5% of the gain.

## Rebalancing Workflow

```
1. Identify drift
     ↓
2. Categorize by priority (HIGH/MEDIUM/LOW)
     ↓
3. Compute INR amount to trim/add
     ↓
4. Check tax impact (STCG vs LTCG, LTCG exemption remaining)
     ↓
5. Stage the trades:
     - TRIM: harvest LTCG first, STCG after
     - SELL: execute immediately if thesis broken (ignore tax)
     - ADD: use `indian-position-sizer` to compute share count w/ stop
     - CASH_DEPLOY: subject to `indian-exposure-coach` approval
```

## Rebalancing Frequency

- **Continuous monitoring**: automatic weekly / daily via `indian-portfolio-analyzer` workflow
- **Rebalance actions**: execute monthly OR on any HIGH priority trigger
- **Annual deep review** (post March 31 fiscal year): full tax-loss harvesting review, LTCG exemption usage, threshold re-calibration

## Frictional Cost Awareness

Per round-trip on a typical mid-cap:
- **STT + exchange + stamp duty**: ~0.1% – 0.15%
- **Brokerage**: 0.03% – 0.50% depending on broker
- **Slippage**: 0.05% – 0.30% on mid-caps; can be higher on small-caps
- **Total**: roughly 0.20–1.00% round-trip friction

Only rebalance if the drift correction is meaningful (> 2% of portfolio weight), otherwise the friction outweighs the benefit.
