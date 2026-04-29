# Indian Pair-Trade Universe — Curated NSE Pairs

Pair trading works best when the two legs share common economic drivers (same industry, similar capital structure, similar regulation). Below are curated Indian pairs with rationale.

## Nifty Bank — financials with similar regulation and deposit base

| Pair | Rationale | Notes |
|------|-----------|-------|
| HDFCBANK / ICICIBANK | Two largest private banks; similar retail + corporate mix | Post-HDFC merger, dynamics shifting |
| KOTAKBANK / AXISBANK | Mid-large private banks; NIM and asset quality similar | Kotak ownership cap removed — structural |
| SBIN / BANKBARODA | Largest public sector banks; common RBI policy sensitivity | Beta high; hedge ratio often > 1 |
| HDFCBANK / KOTAKBANK | Premium private-bank pair | Both "quality" banks; spread quite tight |
| ICICIBANK / AXISBANK | Both aggressive private banks | Moderate correlation |
| PNB / CANBK | Second-tier PSU banks | Wider spreads |

## Nifty IT — export-oriented USD revenue

| Pair | Rationale | Notes |
|------|-----------|-------|
| TCS / INFY | Top 2 Indian IT services; shared USD/INR sensitivity | Reference "index" pair for Indian IT |
| HCLTECH / WIPRO | Similar revenue scale; product mix different | Watch Wipro consulting strategy |
| TECHM / INFY | Telecom-heavy Tech M vs broad Infy | Requires larger hedge ratio adjustment |
| LTIM / MPHASIS | Mid-cap IT pair | Both consulting-heavy |
| TCS / HCLTECH | Top 2 by margin tier | Cointegration historically strong |

## Nifty Auto — cyclical auto and 2W

| Pair | Rationale | Notes |
|------|-----------|-------|
| MARUTI / TATAMOTORS | Passenger-car leaders; different customer segments | M&A distorted historical spread |
| M&M / BAJAJ-AUTO | 2W + SUV vs pure 2W | Long history of cointegration |
| HEROMOTOCO / TVSMOTOR | Two-wheeler market duopoly | Rural sensitivity common |
| ASHOKLEY / EICHERMOT | CV pair (Ashok Leyland vs VECV / Royal Enfield) | Different segments but CV cycle links them |
| MARUTI / M&M | Passenger-vehicle competitors | Good for long-only skew plays |

## Nifty FMCG — defensive / rural consumption

| Pair | Rationale | Notes |
|------|-----------|-------|
| HINDUNILVR / ITC | HUL (diversified) vs ITC (cigarettes + FMCG) | Classic long-HUL short-ITC / reverse |
| DABUR / MARICO | Ayurveda + personal care mid-cap | Rural exposure similar |
| BRITANNIA / NESTLEIND | Packaged food giants | Low volatility pair |
| COLPAL / EMAMILTD | Personal care | Smaller, less liquid |
| TATACONSUM / HINDUNILVR | Tea + salt + coffee (Tata) vs broad HUL | Newer pair (post Tata Consumer rename) |

## Nifty Metal — commodity cyclicals

| Pair | Rationale | Notes |
|------|-----------|-------|
| TATASTEEL / JSWSTEEL | Top 2 steel players | Very high correlation |
| HINDALCO / VEDL | Aluminium + diversified base metals | Cointegration moderate |
| COALINDIA / NMDC | PSU mineral producers | Dividend-heavy; low correlation with equity markets broadly |
| JINDALSTEL / SAIL | Steel mid-caps | SAIL PSU, JSPL private |

## Nifty Energy & Oil — refining + upstream

| Pair | Rationale | Notes |
|------|-----------|-------|
| RELIANCE / ONGC | Downstream + upstream | Reliance dominates; not a tight pair but historical mean-reverting |
| BPCL / HPCL | OMC duopsony | High correlation |
| IOC / BPCL | OMC pair | Similar fundamentals |

## Nifty Pharma — API + formulations

| Pair | Rationale | Notes |
|------|-----------|-------|
| SUNPHARMA / DRREDDY | Top 2 Indian pharma | USFDA exposure similar |
| CIPLA / LUPIN | Mid-large pharma with US + India generics | Moderate correlation |
| DIVISLAB / BIOCON | API + biosimilars | Specialty-led |
| SUNPHARMA / CIPLA | Both US-generic heavy | Good pair |

## Quality checklist for any Indian pair

Before trading any pair:
1. **Corporate actions imminent?** M&A, spin-off, OFS, stake sale will break cointegration (e.g., HDFC+HDFCBANK merger, Vedanta demerger).
2. **Index inclusion change?** Nifty reshuffles (twice yearly) cause passive inflow/outflow skew.
3. **F&O for short leg?** Short-only symbols restrict to intraday cash.
4. **Liquidity of short leg?** Stock-futures ADV must support position size.
5. **Regulatory change?** GST rate changes (textiles, autos), export duty (steel), fuel price deregulation — can break historical relationship.
6. **Promoter action?** Pledge increase, OFS, insider selling affects one leg disproportionately.

## Additions to consider (not yet curated)

- CEMENT: ULTRACEMCO / ACC, SHREECEM / AMBUJACEM
- REAL ESTATE: DLF / GODREJPROP, OBEROIRLTY / PRESTIGE
- ASSET MANAGERS: HDFCAMC / NIPPONIFE
- BROKERAGE / EXCHANGES: BSE / ANGELONE
- MEDIA: ZEEL / PVR (now PVRINOX after merger — broken pair)

Add to `CURATED_SECTOR_PAIRS` in `screen_pairs.py` as new keys (CEMENT, REALTY, etc.) after validating at least 2 years of clean data.
