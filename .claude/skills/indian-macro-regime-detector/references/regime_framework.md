# Five Macro Regimes — Indian Market

The Indian macro regime detector classifies the market into one of five structural regimes. Regimes typically last 6–24 months.

## 1. Concentration Regime

**Definition:** A narrow subset of mega-caps (typically the top 10 by weight — Reliance, HDFC Bank, ICICI Bank, Infosys, TCS, Bharti Airtel, ITC, SBI, LT, HUL) drives the majority of Nifty 50 returns. Mid and small-caps underperform. Breadth is weak even if the index is flat or up.

**Signatures:**
- Nifty 50 equal-weight / cap-weight ratio declining
- Smallcap 250 / Nifty 50 ratio declining or flat
- Cyclical sectors (Auto, Metal, Capital Goods) underperforming defensives
- Number of stocks above their 200-day MA declining despite stable index

**Historical examples:**
- 2011–2013: Post-crisis deleveraging; quality compounders (HDFC, Infosys) outperformed
- 2018–2019: Credit crisis contagion hurt mid/small-caps; top 10 Nifty names carried the index
- 2019–early 2020: Pre-COVID; narrow leadership by financials and IT

**Positioning bias:**
- Equity 50–70%
- Overweight quality large-caps (Top 20 by market cap)
- Avoid broad small-cap exposure; pick individual compounders only
- Watch for breakouts in mid/smalls as a regime-change precursor

## 2. Broadening Regime

**Definition:** Risk-on rally with participation spreading across market-cap tiers. Mid and small-caps outperform large-caps. Cyclicals lead defensives. Breadth indicators (percentage of stocks above 200DMA, advance-decline) at strong healthy levels.

**Signatures:**
- Smallcap 250 / Nifty 50 ratio making new highs
- Cyclical/defensive ratio (Auto+Consumption / FMCG) rising
- Equal-weight / cap-weight ratio rising
- Credit spreads stable or tightening
- Healthy earnings revisions across sectors

**Historical examples:**
- 2014 (post-election rally): Small / mid-caps led 80%+ one-year gains
- 2017 (pre-IL&FS): Broad mid-cap bull market
- 2020 Q3 – 2021: Post-COVID reopening; every sector participated
- 2023-mid-2024: Manufacturing + PSU + capex theme broadening

**Positioning bias:**
- Equity 80–95%
- Aggressive mid and small-cap exposure
- Cyclicals overweight
- Keep 5–10% cash for opportunistic adds on pullbacks

## 3. Contraction Regime

**Definition:** Bear market or late-cycle conditions. Breadth declining, credit stress rising, defensives outperforming. Signs of recession or growth scare; investors rotating to safety.

**Signatures:**
- India VIX sustained > 20
- Smallcap 250 dropping faster than Nifty
- Cyclicals underperforming FMCG / Pharma for months
- Yield curve flat or inverted (10Y-2Y G-Sec ≤ 0)
- Dollar-INR weakening (FII outflows)

**Historical examples:**
- 2008 (GFC contagion): Nifty −50%+, small-caps −70%+
- 2018 H2: IL&FS + NBFC crisis
- March 2020 (COVID crash): Intense bear
- Oct 2021 – June 2022: Tech derating, Fed tightening spillover
- 2022–early 2023: FII outflows, global risk-off

**Positioning bias:**
- Equity 30–50%
- Overweight large-cap defensives (FMCG, Pharma, PSU banks for yield)
- Cash 20–40%; consider gold 5–10%
- Wait for FTD (Follow-Through Day) signal before re-entering

## 4. Inflationary Regime

**Definition:** Commodity prices rising, INR weakening, RBI tightening or holding rates high, stocks and bonds moving together (positive correlation) as both get re-rated on duration.

**Signatures:**
- Equity-bond correlation > +0.3 (90-day)
- Energy + metals leading
- Interest-rate-sensitive sectors (auto, realty, capital goods) under pressure
- 10Y G-Sec yield rising (bond prices falling)
- INR/USD at multi-year lows
- Crude Brent > $90/bbl

**Historical examples:**
- 2011 (commodity super-cycle): Coal India, Reliance, ONGC outperformed; FMCG expensive
- 2021–early 2022: Post-COVID supply-chain-driven inflation; energy/metals rallied
- 2022: Russia-Ukraine spike; commodities led

**Positioning bias:**
- Equity 60–75%
- Overweight energy (Reliance, ONGC), metals (Tata Steel, JSW), select pricing-power FMCG (HUL, Nestle — able to pass through inflation)
- Underweight duration (IT, growth with negative FCF)
- Consider gold / commodity ETFs as hedges

## 5. Transitional Regime

**Definition:** Mixed signals across components. The current regime is ending but the next has not clearly established. Often precedes a major turn (bull-to-bear, bear-to-bull, or concentration-to-broadening). High uncertainty.

**Signatures:**
- Component scores split 3-3 or otherwise inconclusive
- Short-term moves in both directions
- Earnings outlook uncertain
- Macro data conflicting (growth strong but inflation also rising, etc.)

**Historical examples:**
- Early 2014 (pre-election): Concentration regime weakening, awaiting Budget
- Mid-2019: Post-budget uncertainty
- Post March 2020: Bear-bottom but unclear regime until April FTD
- Late 2021: Bull market aging; concentration building

**Positioning bias:**
- Equity 50–70% (baseline posture)
- Balanced sector mix; no heavy tilts
- Raise cash 5–10% above baseline
- Let the next regime signal confirm before committing
- Use this period to harvest tax losses and tidy the portfolio

## Regime Transitions

Regime changes are rarely clean; they usually take 30–90 days to confirm. Key transition signals:

| From → To | Key Trigger |
|-----------|-------------|
| Concentration → Broadening | Smallcap 250 / Nifty 50 ratio breakout above 200DMA; VIX < 15 sustained |
| Broadening → Contraction | India VIX spike > 20 with volume; smallcap leadership reversal; credit stress rising |
| Contraction → Broadening | Follow-Through Day (`indian-ftd-detector`); VIX back below 18; breadth thrust |
| Concentration → Inflationary | Equity-bond correlation flipping positive; commodity leadership strengthening |
| Inflationary → Concentration | INR stabilizing; commodity rollover; growth scare (cyclicals fading) |

## Relationship to Other Skills

- **`indian-sector-analyst`** — short-term (weeks) sector rotation; complementary tactical lens
- **`indian-market-top-detector`** — tactical top-risk score (weeks); rises sharply late in Broadening or early Contraction
- **`indian-ftd-detector`** — confirms Contraction → Broadening transitions
- **`indian-exposure-coach`** — synthesizes all of the above into a single exposure number
