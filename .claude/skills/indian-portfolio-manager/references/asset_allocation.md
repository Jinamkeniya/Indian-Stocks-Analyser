# Asset Allocation Framework — Indian Market

## Asset Classes

For Indian retail equity portfolios:
- **Equity (direct NSE/BSE stocks)** — primary focus of this skill
- **Cash / liquid funds** — INR cash balance
- Other asset classes (mutual funds, ETFs, bonds, gold, REITs, InvITs) — out of scope for the holdings CSV but can be flagged separately

## NSE Sector Taxonomy

The NSE publishes sectoral indices that serve as the canonical sector map for Indian equities:

| Sector | NSE Index | Typical Constituents |
|--------|-----------|----------------------|
| Banking | NIFTY BANK | HDFCBANK, ICICIBANK, SBIN, KOTAKBANK, AXISBANK |
| Financials | NIFTY FIN SERVICE | BAJFINANCE, BAJAJFINSV, HDFCLIFE, SBILIFE |
| IT | NIFTY IT | TCS, INFY, WIPRO, HCLTECH, TECHM, LTIM |
| Pharma | NIFTY PHARMA | SUNPHARMA, DRREDDY, CIPLA, DIVISLAB, LUPIN |
| FMCG | NIFTY FMCG | HINDUNILVR, ITC, NESTLEIND, BRITANNIA |
| Auto | NIFTY AUTO | MARUTI, TATAMOTORS, M&M, BAJAJ-AUTO |
| Metal | NIFTY METAL | TATASTEEL, JSWSTEEL, HINDALCO, VEDL, COALINDIA |
| Energy | NIFTY ENERGY | RELIANCE, ONGC, BPCL, IOC, GAIL |
| Power | NIFTY ENERGY | NTPC, POWERGRID, TATAPOWER, ADANIPOWER |
| Realty | NIFTY REALTY | DLF, GODREJPROP, OBEROIRLTY |
| Infra | NIFTY INFRA | LT, ADANIPORTS, ADANIENT |
| Consumer Durables | NIFTY CONSUMPTION | TITAN, HAVELLS, ASIANPAINT, BERGEPAINT |
| Telecom | NIFTY IT / broader | BHARTIARTL, IDEA |
| Cement | NIFTY METAL / broader | ULTRACEMCO, SHREECEM, GRASIM, AMBUJACEM |
| Healthcare | NIFTY HEALTHCARE | APOLLOHOSP, MAXHEALTH |
| PSU Bank | NIFTY PSU BANK | SBIN, PNB, BANKBARODA, CANBK |

When the holdings CSV does not provide a sector, the analyzer falls back to a best-effort symbol→sector map. Users may override by populating the `sector` column.

## SEBI / AMFI Market-Cap Tiers

AMFI publishes market-cap classifications every six months (H1 / H2). The three SEBI-mandated tiers are:

| Tier | Definition |
|------|-----------|
| **Large-cap** | Top 100 companies by market cap |
| **Mid-cap** | Companies ranked 101–250 |
| **Small-cap** | Companies ranked 251 and below |

Rough market-cap thresholds (vary over time):
- Large-cap floor: ~₹67,000 Cr
- Mid-cap floor: ~₹22,000 Cr
- Below mid-cap floor is small-cap

Micro-cap is an informal label for very small companies below ~₹500 Cr; these are usually excluded from most mainstream portfolios.

## Target Allocations (Guidelines, Not Rules)

These are defensible defaults for different risk postures — users should calibrate to their own risk tolerance.

### Aggressive (long horizon, high risk tolerance)
- Equity 85-95% / Cash 5-15%
- Large-cap 40-55% / Mid-cap 25-35% / Small-cap 10-20%
- Max single position: 10%
- Max single sector: 25-30%

### Balanced (standard retail)
- Equity 70-85% / Cash 15-30%
- Large-cap 55-65% / Mid-cap 20-30% / Small-cap 5-15%
- Max single position: 8%
- Max single sector: 25%

### Conservative (capital preservation bias)
- Equity 50-70% / Cash 30-50%
- Large-cap 70-85% / Mid-cap 10-20% / Small-cap 0-10%
- Max single position: 6%
- Max single sector: 20%

## Hard Thresholds (flagged as HIGH priority)

- Any **single position > 15%** → TRIM to 10%
- Any **single sector > 35%** → TRIM to 30%
- **Cash > 20%** of portfolio (unless tactically warranted by `indian-exposure-coach` CASH_PRIORITY)
- **Small-cap tier > 25%** for conservative posture (structural concentration risk)
