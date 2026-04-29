# Positioning Playbook — By Regime

## Concentration Regime

**Theme**: Narrow market; a few mega-caps holding up the index while breadth weakens.

### Equity Allocation
- Equity 50–70% of liquid net worth
- Large-cap 70–85%
- Mid-cap 10–20%
- Small-cap 5–10%

### Sector Tilts
- Overweight: Quality large-cap financials (HDFC Bank, ICICI Bank), IT leaders (TCS, Infosys), Reliance, Bharti Airtel, HUL
- Underweight: Mid and small-cap cyclicals (capital goods mids, mid-cap financials)
- Avoid: Highly leveraged small-caps, thematic chase trades

### Style
- Quality > Value > Growth > Momentum
- Favor dividend-paying, ROE > 15%, net-debt-free names

### Hedging / Risk
- Set trailing stops at 12–15% on large-cap winners
- Consider small Nifty PUT positions on any >3% one-day gain into resistance
- Keep 10% cash as dry powder

### Screeners to prioritize
- `indian-value-dividend-screener` (quality large-cap lean)
- `indian-stock-analysis` (deep-dive top 10 Nifty names)
- **Skip**: VCP / PEAD screeners (breadth too narrow for breakout setups to work consistently)

## Broadening Regime

**Theme**: Participation across cap tiers and sectors; risk-on.

### Equity Allocation
- Equity 80–95%
- Large-cap 45–55%
- Mid-cap 25–35%
- Small-cap 15–25%

### Sector Tilts
- Overweight: Cyclicals (Auto, Capital Goods, Infra, Private Banks, Realty, Metals)
- Neutral: Pharma, Consumer
- Underweight: Pure defensives (pure FMCG, utilities) — unless pricing-power names like HUL / Nestle are rerating

### Style
- Growth > Momentum > Quality > Value
- Favor earnings-revisions winners, new 52w highs with volume

### Hedging / Risk
- Minimal hedging — let trends run
- 5% cash for opportunistic adds on 5–10% pullbacks
- Trailing stops at 15–20% on high-momentum mid/smalls

### Screeners to prioritize
- `indian-vcp-screener` (breakout candidates thrive here)
- `indian-earnings-trade-analyzer` + `indian-pead-screener` (gap-up continuation works)
- `indian-sector-analyst` to rotate into leading sectors monthly

## Contraction Regime

**Theme**: Bear market or late-cycle; capital preservation.

### Equity Allocation
- Equity 30–50%
- Large-cap 85–95%
- Mid-cap 5–10%
- Small-cap 0–5%

### Sector Tilts
- Overweight: Defensives — FMCG, Pharma, select PSU large banks (SBI, BOB), utilities (NTPC, Power Grid)
- Underweight: Cyclicals (Auto, Realty, Metals, Capital Goods)
- Cash 20–40%; consider adding gold (5–10%) and G-Sec (5–10%) as equity substitutes

### Style
- Quality + Yield
- Avoid: Deep-value traps in falling-knife sectors; momentum stocks

### Hedging / Risk
- Nifty PUT options (longer-dated, OTM) at 3–5% of portfolio notional
- Staged exits on breakdowns; raise cash aggressively
- Defer new longs until `indian-ftd-detector` signals Follow-Through Day

### Screeners to prioritize
- `indian-value-dividend-screener` (income-paying blue-chips for yield)
- `indian-dividend-review-monitor` (catch dividend cuts and credit stress)
- **Skip**: VCP / PEAD (breakouts fail; catching falling knives)

## Inflationary Regime

**Theme**: Commodity and real-asset leadership; rate-sensitive names de-rate.

### Equity Allocation
- Equity 60–75%
- Large-cap 55–65%
- Mid-cap 20–30%
- Small-cap 10–20%

### Sector Tilts
- Overweight: Energy (Reliance, ONGC, BPCL), Metals (Tata Steel, JSW, Hindalco, Vedanta), Select Pricing-power FMCG (HUL, Nestle, Britannia), Coal India
- Neutral: Private banks (benefit from rate hikes but also credit cost risk)
- Underweight: IT (USD-revenue exposure), Auto (demand sensitivity), Realty (rate-sensitive)

### Style
- Value > Quality > Growth
- Real assets (gold, commodity ETFs) as equity substitutes

### Hedging / Risk
- Watch crude and INR closely — reversals signal regime change
- Reduce IT and growth exposure early
- Consider USD hedges if running significant import-dependent names

### Screeners to prioritize
- `indian-value-dividend-screener` (commodity names often screen cheap with high yield)
- `indian-stock-analysis` focused on commodity cycles
- **Skip**: Growth screeners

## Transitional Regime

**Theme**: Unclear direction; regime change in progress.

### Equity Allocation
- Equity 50–70% (stay at your personal baseline)
- Large-cap 65–75%
- Mid-cap 15–25%
- Small-cap 5–15%

### Sector Tilts
- Balanced mix across defensives + cyclicals + commodities
- No heavy tilts

### Style
- Stay diversified; do not chase the last winning style
- Trim last-cycle leaders (they often have most room to correct)

### Hedging / Risk
- Raise 5–10% cash vs baseline
- Defer large new positions; scale only into highest-conviction names
- Use the quiet period to harvest tax losses (if fiscal year end is approaching) and tidy the portfolio

### Screeners to prioritize
- Minimal active screening; run weekly checks only
- `indian-stock-analysis` deep dives on existing holdings to refresh thesis
- Recheck this macro skill + `indian-sector-analyst` weekly for convergence signals

## Cross-Regime Universal Rules

Regardless of regime:
- Never exceed 15% in a single position
- Never exceed 35% in a single sector
- Keep at least 5% cash for liquidity
- Stop-losses on individual positions are non-negotiable
- Tax-aware exits when the alternative (losing capital) is worse than the tax (it usually is)
