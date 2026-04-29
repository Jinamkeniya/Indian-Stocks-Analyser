# Signal Interpretation Guide

## India VIX

**Source**: NSE (computed from Nifty options implied volatility).
**Daily range**: typically 10 to 30; occasional spikes to 40+ in extreme events.

### Regime characterization
- **< 12**: "Complacency zone". Stable bull trend, low option premiums. Also often precedes a volatility expansion — watch for asymmetric PUT option setups.
- **12 to 15**: "Goldilocks" for Indian equities. Trend-following strategies work; momentum persists.
- **15 to 18**: Normal; no action.
- **18 to 22**: "Alert". Look for early-warning signs — breadth narrowing, large caps starting to lag, defensive rotation.
- **22 to 28**: "Elevated fear". Historical cases: Aug 2015 yuan devaluation, Feb 2018 global VIX spike, Sept 2018 IL&FS, March 2020 COVID, Jan 2022 Russia-Ukraine, Oct-Nov 2022 US inflation.
- **> 28**: "Panic". Often coincides with 5-10% single-session moves on the Nifty.

### Using VIX changes
- **+30% single-day** move in VIX with Nifty down 2%+ — meaningful institutional deleveraging; stay defensive
- **-30% move down** from a spike — "VIX collapse" is a common post-capitulation pattern; often marks tactical bottoms

## GIFT Nifty

**Source**: NSE IX (Gandhinagar International Financial Centre), trading ~20 hours per day (3:30 PM IST to 10:30 AM IST next day approximately).

### Significance
- **6-hour pre-open window** (3:30 AM – 9:15 AM IST) is the most-watched
- Represents institutional hedging and directional positioning ahead of Indian cash market open
- Historically tracks Nifty Futures within ±0.3% of fair value most days

### Interpreting the delta vs prior Nifty close
- **< −1.0%**: large overnight risk-off; expect gap-down of at least 0.5% on cash Nifty open (futures-cash basis and pre-open auction will narrow the difference)
- **−0.5% to −1.0%**: meaningful gap-down; intraday reversal patterns common near this level
- **−0.2% to +0.2%**: flat open; intraday direction driven by news flow
- **+0.5% to +1.0%**: meaningful gap-up; watch for fade near resistance
- **> +1.0%**: large risk-on; often fades early unless backed by sector rotation

## USD/INR

**Source**: Forex market (yfinance `USDINR=X` proxy; MFM rate / RBI reference rate more authoritative).

### Why it matters
- FII equity flows: foreign institutional investors (FPIs) hedge INR exposure. Rapid INR weakness triggers selling.
- IT sector: revenue denominated in USD; INR weakness = EPS tailwind
- Oil import: ~80% of India's crude is imported in USD. Weak INR = higher INR crude price = inflation / OMC margin pressure
- Gold: partly tracks USD strength

### Critical thresholds
- **< 81.5**: INR well-bid; buy-India risk-on regime
- **81.5 – 83.0**: Normal band; no major signal
- **83.0 – 84.5**: Mild INR weakness; watch RBI intervention
- **> 85.0**: Structural concern; INR at life-time lows; FII outflow pressure real

### Intraday patterns
- RBI intervention often visible via sharp reversal at round numbers (83.00, 84.00, 85.00)
- Post-FOMC, USD/INR can move 0.3–0.7% in 24 hours

## FII / DII Flows

**Source**: NSE daily "FII-DII activity" API (`fiidiiActivity` endpoint).

### FII equity flow interpretation
- **> +₹3,000 Cr single day**: exceptionally strong foreign buying; usually sustains 3–5 day bounce
- **+₹1,500 to +₹3,000 Cr**: strong; indicates conviction
- **−₹500 to +₹1,500 Cr**: neutral
- **−₹1,500 to −₹3,000 Cr**: meaningful selling; watch if it persists 3+ days
- **< −₹3,000 Cr single day**: aggressive capitulation; often near tactical bottoms (contrarian buy setup)

### DII (domestic institutional) flow interpretation
- DII flows are smoother due to SIP + insurance + pension mandate
- DII **net buying on FII selling days** is a stabilizer — bullish for the overall trend
- Both FII and DII selling together is **rare and bearish** — post-2008 only a handful of instances

### Cumulative flows
- 5-day trailing net FII: directional conviction
- MTD net FII: month-end rebalancing signal
- Quarter-end FII flows: window-dressing and rebalancing

## Crude Brent

**Source**: yfinance `BZ=F` (Brent front-month futures).

### India-specific impact channels
- **OMCs (IOC, BPCL, HPCL)**: margin squeeze when crude rises (government-regulated retail prices lag)
- **Paints (Asian Paints, Berger)**: crude derivatives are 40%+ of COGS
- **Aviation (IndiGo, Spicejet)**: fuel is 30–40% of cost
- **Tyres, petrochemicals, specialty chems**: input cost pressure
- **Upstream (ONGC, Oil India)**: positive correlation when crude > $80

### Critical thresholds
- **< $60**: Indian macro tailwind; inflation pressure lower
- **$60 – $80**: Normal range
- **$80 – $95**: Mild inflation pressure
- **> $95**: Strong inflation concern; CPI transmission via transport + utilities

## India 10Y G-Sec Yield

**Source**: Yield data from NSE or CCIL (direct feeds); yfinance `^INDG10YR` is partial.

### Levels
- **< 6.50%**: Dovish environment; rate cuts expected; banks / rate-sensitives bid
- **6.50 – 7.00%**: Normal (RBI repo ~6.25–6.50% in 2026)
- **7.00 – 7.50%**: Mild tightness
- **> 7.50%**: Hawkish; bond market pricing in further RBI hikes

### Curve interpretation
- 10Y yield rising faster than 2Y → **steepening** (growth / inflation expectations)
- 10Y yield rising slower than 2Y → **flattening** (tightening cycle, slowdown risk)
- Inverted (10Y < 2Y) → rare in India; very bearish if sustained

## Gold

**Source**: yfinance `GC=F` (COMEX gold) or MCX gold via yfinance `GC=F`.

### Why it matters to Indian markets
- INR gold = (USD gold × USD/INR) + duties — reflects both global risk-off and INR weakness
- Physical gold demand is lumpy (Diwali, wedding season) but investment-grade gold ETF flows are broader signal

### Signals
- Gold rising with S&P falling: global risk-off (flight to safety)
- Gold rising with USD strong: inflation hedge demand
- Gold rising with INR weak: compound inflation signal for Indian investors

## Using All Signals Together

The verdict in the report combines the above into a simple bias (RISK-ON / NEUTRAL / RISK-OFF) with supporting notes. Treat this as a **starting point** — corroborate with:
- `indian-sector-analyst` for current sector rotation
- `indian-market-top-detector` for tactical top risk
- `indian-macro-regime-detector` for structural regime
- `indian-exposure-coach` for final exposure decision
