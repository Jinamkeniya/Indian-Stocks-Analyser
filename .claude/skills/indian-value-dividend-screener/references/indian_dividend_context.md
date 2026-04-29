# Indian Dividend Context

## Dividend Cadence

Most Indian listed companies announce:
- **One final dividend** each fiscal year (typically approved at the AGM, paid in Jul-Aug for FY ending March)
- **One or two interim dividends** through the year (announced with quarterly results)
- **Special dividends** rarely — usually from a divestiture or large cash event

Unlike US S&P 500 names that typically pay quarterly, Indian companies pay 1-3 times per year. This affects dividend growth measurement — use annual aggregates, not trailing-twelve-month rolling.

## Dividend Taxation (since FY21)

- Dividend Distribution Tax (DDT) was abolished April 2020
- Dividends now taxed **in the hands of the recipient** at the recipient's marginal slab rate
- TDS @ 10% if aggregate dividend from one company > ₹5,000 per financial year (for individuals)
- Dividends from listed shares are NOT eligible for Section 80M / 80D exemption for individuals

### Implications
- A 3% dividend yield for a 30% slab investor = 2.1% after-tax yield
- Dividend reinvestment is more efficient than cash dividends for long-term compounders
- Buybacks may be tax-better than dividends (buyback tax @ 23.296% paid by company vs individual slab tax; effective rate can be similar but no cash event for the individual)

## Dividend Stability Patterns

### Consistent payers (20+ years without a cut)
- **ITC**: 40+ years of continuous dividends
- **HUL**: Consistent for decades
- **Nestle India**: Every year since inception
- **Asian Paints**: Steady grower
- **Infosys**: Since IPO, with buyback + dividend combo in recent years
- **TCS**: Since listing in 2004, aggressive payouts
- **HDFC Bank (pre-merger)**: Steady growth
- **Bajaj Holdings**: Classic holding-company payer

### Volatile payers (growth cycle dependent)
- Metal companies (Tata Steel, JSW) — dividend fluctuates with commodity prices
- Cyclicals (Maruti, M&M) — cuts in downturns
- PSU banks (SBI, BOB) — policy-driven

### Notorious dividend cutters
- Some energy PSUs (BPCL, IOC) — subsidies and oil cycle swings
- Many real estate companies
- Aviation (Indigo until recent years paid none)

## Historical Payout Ratios

| Sector | Typical payout ratio |
|--------|---------------------|
| IT | 40-80% (highest) |
| FMCG | 40-70% |
| PSU (energy, power) | 30-50% |
| Banking private | 20-35% |
| Banking PSU | 30-50% |
| Consumer Durables | 15-40% |
| Capital Goods | 10-30% |
| Metal / Cyclical | 15-60% (wide range) |
| Pharma | 10-35% |
| Real Estate | 0-15% |

## Buyback Trends

Buybacks have grown in popularity post-dividend-tax change:
- **TCS**: Regular buyback programs (₹16k-18k Cr each)
- **Infosys**: Regular buybacks
- **Wipro, HCL, Tech Mahindra**: Opportunistic buybacks
- **Bajaj Auto**: Occasional large buybacks

For screener purposes, treat the **dividend + buyback** yield together as "total shareholder yield" if more than casual interest in income.

## Sector Biases in Dividend Screens

A default Nifty 500 run will typically surface these sector clusters:
- **Oil & gas PSUs** (BPCL, IOC, HPCL, ONGC, Coal India) — high yield, cheap, cyclical
- **IT large-caps** (TCS, INFY, WIPRO) — high quality, moderate yield
- **Select FMCG** (ITC primarily — premium yield) — steady payers
- **Power utilities** (NTPC, Power Grid) — stable high-yielders
- **Mining / Metals** (Coal India, Vedanta) — high yield but volatile

This clustering is natural; diversify across sectors in final portfolio construction.

## Dividend Announcements to Watch

From SEBI disclosures (Listing Obligations and Disclosure Requirements, "LODR"):
- Board meeting for dividend recommendation — usually announced 30-45 days in advance
- Record date (ex-dividend) — usually 7-14 days after announcement
- Payment date — usually 15-30 days after record date

Dividend Yield captured by yfinance is typically trailing-twelve-months. Verify via:
- NSE corporate-announcements page for recent declaration
- Screener.in "Actions" tab for multi-year history
- Annual report for payout policy

## Red Flags on Dividend Stocks

1. **Sudden yield spike** (from say 2% to 6%) — check if share price collapsed, not if dividend grew
2. **Payout ratio > 100%** — dividends exceed earnings; unsustainable
3. **Debt funding dividends** — look at cash flow statement; operating cash flow < dividend paid
4. **Audit qualifications / delays** — SEBI disclosures
5. **Promoter pledge** — high pledge % vs promoter holding signals distress
6. **Related-party transactions** on the rise — governance concern

For each, invoke `indian-dividend-review-monitor` for the formal T1-T5 trigger check.
