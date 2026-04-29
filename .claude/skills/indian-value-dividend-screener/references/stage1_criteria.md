# Stage 1 Fundamental Filter — Criteria

## Purpose

The Stage 1 filter is a gate; it removes stocks that clearly do NOT meet the definition of a high-quality dividend-paying value stock, before spending compute on scoring. A symbol must pass ALL thresholds to reach Stage 2.

## Thresholds (Defaults)

| Criterion | Default | Rationale for Indian market |
|-----------|---------|----------------------------|
| **P/E (trailing)** | ≤ 25 | Indian large-caps trade at 22-30x; anything > 25 is premium-priced and limits upside for value-tilted entries |
| **P/B** | ≤ 3.0 | Asset-heavy sectors (cement, metal, capital goods) rarely trade above 3x P/B; consumption/pharma can be pricier but filtered out by this |
| **Dividend yield** | ≥ 1.5% | Nifty 50 yield averages ~1.2-1.8%; a meaningful yield premium is required to be a "dividend stock" vs a growth stock |
| **RoE** | ≥ 12% | RoE must exceed the risk-free rate + reasonable equity premium; 12% is a fair floor for "high quality" |
| **D/E** | ≤ 1.0 | Non-financial companies; banks/NBFCs have inherently high leverage and are excluded separately |
| **3-year dividend CAGR** | ≥ 5% | Stagnant dividends (0-5% growth) are usually from sunset businesses; growing dividends indicate a healthy capital allocation |

## Indian Context Adjustments

### IT sector
IT companies (TCS, Infosys, Wipro, HCL) trade at P/E 20-30 and have yields 1.5-3% with strong dividend growth. The default thresholds work well.

### FMCG / Consumer
HUL, Nestle, Britannia trade at P/E 50+ with yields 1-1.5%. They will NOT pass the default filter — this is intentional. These are quality growth stocks, not dividend-value stocks. Use a different screener for "quality compounders".

### Banks / NBFCs (excluded by default)
Capital-intensive; D/E is structurally high. Use specialized metrics:
- Price/Adjusted Book Value (P/ABV) instead of P/B
- RoA instead of RoE for comparison across leverage
- NIM (net interest margin), GNPA/NNPA for quality
- CRAR (capital adequacy ratio)

A future `indian-bank-screener` skill is the right home for these.

### Cyclicals (auto, metal, cement)
P/E swings wildly across the cycle — looking cheap at peak earnings is a classic value trap. The default filter will occasionally surface cyclicals at peak; cross-check with `indian-sector-analyst` cycle phase before buying.

### PSU companies (Coal India, NTPC, Power Grid, ONGC, BPCL, IOC)
Many pass this filter naturally — high yield, low P/E, reasonable RoE. They dominate screens in recent years. Cross-check:
- Government ownership > 51% → watch for ad-hoc policy / taxation surprises
- Dividend stability (most pay consistently but can cut in stress years)
- Capex guidance — often dilutive

## Rationale for Each Threshold

### Why P/E ≤ 25?
Earnings yield ≥ 4% is the classic value threshold. 1/25 = 4%. For Indian 10Y G-Sec ~6.5-7%, equity earnings yield of 4% is below risk-free, so we're accepting some premium for growth — but a P/E > 25 means < 4% earnings yield, too expensive for value buyers.

### Why P/B ≤ 3?
Historical return on book ~15-20% for quality Indian companies. P/B = 3 implies the market values the franchise at 3x net asset value — beyond which future cashflow growth has to justify the premium.

### Why Yield ≥ 1.5%?
Nifty 50 TR index yield ~1.5-2%. Anything below that and you're paying for growth, not yield. This filter ensures the stock "earns" its label as a dividend stock.

### Why RoE ≥ 12%?
India 10Y G-Sec ~6.5-7% + ~5-6% equity risk premium = 12% cost of equity. RoE below cost of equity means the company is destroying economic value — a classic value trap.

### Why D/E ≤ 1.0?
Heavily levered balance sheets in non-financial sectors suggest operational distress or a capex-heavy business (infrastructure, power). Debt amplifies losses. Excluding D/E > 1.0 removes the most fragile names.

### Why 3-Year Div CAGR ≥ 5%?
Dividend growth ≥ inflation is the minimum for maintaining real income. Indian CPI typically 4-6%; 5% CAGR keeps the dividend real-stable.

## Tuning the Filter

To tighten (more quality, fewer candidates):
- P/E ≤ 20
- P/B ≤ 2.5
- Yield ≥ 2.5%
- RoE ≥ 15%
- D/E ≤ 0.5
- Div CAGR ≥ 8%

To loosen (more candidates, more due diligence required):
- P/E ≤ 30
- P/B ≤ 4.0
- Yield ≥ 1.0%
- RoE ≥ 10%
- D/E ≤ 1.5
- Div CAGR ≥ 3%
