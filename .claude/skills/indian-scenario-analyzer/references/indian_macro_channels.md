# Indian Macro Transmission Channels

How macro events propagate to Indian equities. Use this to build the "3rd-order effects" section of a scenario report.

## The five primary channels

1. **RBI policy / G-Sec yield**
2. **USD/INR and FX reserves**
3. **FII / DII flows**
4. **Crude oil and inflation**
5. **Fiscal / credit / capex cycle**

Each channel has a typical transmission time and several lagged effects on different sectors.

## Channel 1 — RBI policy / G-Sec yield

**Key data points:**
- 10-year G-Sec yield (benchmark)
- 2-year G-Sec (policy expectations)
- 10Y–2Y spread (curve steepness)
- Corporate bond spreads over G-Sec (AA, AAA)

**Transmission:**
```
RBI rate hike (say +25 bps)
 → Overnight call rate + 25 bps
 → 2-year G-Sec + 20-25 bps
 → 10-year G-Sec + 10-20 bps (depending on fwd guidance)
 → Corporate bonds + 15-25 bps
 → MCLR / repo-linked lending rates + 25 bps (for banks)
 → Deposit rates + 20-30 bps (with lag)
 → Credit growth slows 50-100 bps over 12 months
```

**Equity sensitivity (hike scenario):**

| Timeframe | Sector | Typical response |
|-----------|--------|------------------|
| T+0 to T+1 week | Nifty Bank | + (NIM expansion) |
| T+1 week | Rate-sensitive: realty, auto, NBFC | − |
| T+1 month | IT / pharma | + (typically USD/INR up in tandem) |
| T+3 months | Consumer discretionary | − (loan EMI pressure) |
| T+6 months | Banks | 0 / − (credit growth slowing) |
| T+12 months | All rate-sensitive | 0 (new equilibrium) |

**Watch for:**
- Yield-curve inversion (2Y > 10Y) — historically 2019 and 2022; predicts slowdown.
- Widening corporate spreads — indicates credit stress.
- RBI OMO calendar changes.

## Channel 2 — USD/INR and FX reserves

**Key data points:**
- USD/INR spot
- 1M NDF (offshore forward)
- RBI FX reserves (weekly release)
- REER and NEER trade-weighted indices

**Transmission:**
```
Global risk-off (e.g., Fed hawkish, DXY up)
 → USD/INR ↑ 1-2%
 → RBI FX intervention (sells USD, buys INR)
 → FX reserves drop
 → If intervention insufficient → USD/INR breaks higher
 → Imported inflation picks up (crude, capital goods)
 → CPI + 30-60 bps
 → RBI hawkish tilt (domestic response)
```

**Equity sensitivity (INR weakness):**

| Sector | Sensitivity |
|--------|-------------|
| IT services | Positive (USD revenue) |
| Pharma (USFDA biz) | Positive |
| Gems / jewellery exporters | Positive |
| Auto ancillary exporters | Positive |
| Oil / OMC | Negative (crude cost up) |
| Capital goods importers | Negative |
| Metals | Mixed (exporters +, importers −) |
| FMCG | Slightly negative (palm oil, crude-linked inputs) |
| Consumer durables | Negative |

**Rule of thumb:** 1% INR depreciation ≈ 0.5% rise in CPI over 3-6 months.

## Channel 3 — FII / DII flows

**Key data points:**
- FII daily equity flow (NSDL / BSE)
- FII daily debt flow
- DII daily flow (split between MF and insurance)
- SIP monthly inflow (AMFI)
- Proprietary vs client split (NSE)

**Transmission:**
```
Global risk-off or India-specific concern
 → FPIs sell Indian equities (can be ₹5-20k cr in a bad week)
 → Nifty -1 to -3% in a day
 → Smallcap/midcap -3 to -6% (they have higher FPI weight relative to free float)
 → DII (domestic MF + insurance) absorbs selling via SIPs + fresh allocations
 → If DII buying sustained, large-cap stabilizes
 → If DII also pulls back (e.g., redemption pressure), drawdown extends
```

**Key thresholds:**
- Daily FPI equity sell > ₹5,000 cr — notable stress
- Cumulative monthly sell > ₹25,000 cr — broad market drawdown risk
- SIP inflow > ₹15,000 cr / mo — strong domestic underpinning
- SIP inflow dropping below ₹12,000 cr / mo — caution signal

**Stock-level sensitivity:**
- FPI-heavy names (HDFC Bank, Reliance, Infosys, TCS) — larger drawdowns in FPI outflow
- DII-heavy names (PSU banks, large-cap FMCG) — more resilient
- Smallcap Nifty — highly sensitive to FPI flow changes

## Channel 4 — Crude oil and inflation

**Key data points:**
- Brent / WTI price
- India crude basket (RBI publishes)
- Petrol/diesel retail price revision
- Fuel inflation in CPI
- LPG import price / subsidy burden

**Transmission:**
```
Brent spikes 20% ($75 → $90)
 → Import bill ↑ ~$40-50 bn p.a.
 → CAD widens 0.3-0.5% of GDP
 → USD/INR pressure (INR weakens 1-2%)
 → OMC margin squeeze (BPCL, HPCL, IOC can't raise retail prices due to political constraint)
 → Raw-material cost up for: paints, auto ancillary, FMCG (palm oil chain)
 → CPI ↑ 40-70 bps over 6 months (fuel direct + 2nd order)
 → RBI hawkish tilt
```

**Equity channel (crude up):**

Positive: Upstream (ONGC, OIL), gas distribution (GAIL), oil trading (MRPL).
Negative: OMCs, airlines, auto, paints, tyre, logistics (road transport), FMCG (palm oil, edible oil).

**Petchem (RIL)** is usually mixed — higher input cost but higher product realisation.

## Channel 5 — Fiscal / credit / capex cycle

**Key data points:**
- Fiscal deficit % of GDP (budgeted vs actual)
- Gross market borrowing (monthly auction calendar)
- Central capex (monthly — under CGA website)
- Bank credit growth (y-o-y)
- Capex announcements (CMIE data)

**Transmission:**
```
Govt raises capex outlay 10-15% in Budget
 → Contract awards accelerate Q1 next FY
 → Order-book build in L&T, BHEL, Siemens, ABB
 → Cement / steel demand picks up
 → Bank working-capital loans rise
 → Second-tier contractors get tender orders
 → Jobs in construction, steel mills, cement plants
 → Rural income picks up (construction is labour-intensive)
 → FMCG rural demand recovers
```

**Equity channel:**
- Capex cycle up → infra > capital goods > cement > steel > banks (credit growth) > FMCG (rural income) > auto (commercial vehicles first)
- Capex cycle down → reverse rotation: consumer defensive > FMCG > pharma > then IT (neutral)

## Cross-channel interactions

The channels rarely move in isolation. Common combined regimes for India:

| Regime | Channel posture | Equity leadership |
|--------|-----------------|-------------------|
| **Goldilocks** | G-Sec yields stable, rupee strong, FPI inflow, crude moderate, capex rising | Banks + infra + consumer discretionary lead; smallcap outperform |
| **Risk-off / dollar surge** | Yields up, rupee weak, FPI selling, crude neutral | Defensive (FMCG, pharma); USD-earners (IT); metals mixed |
| **Stagflation** | Yields up, rupee weak, FPI selling, crude surging, capex slowing | Energy upstream (ONGC); pharma; gold plays; everything else down |
| **Disinflation / easy** | Yields falling, rupee stable, FPI inflow, crude low, RBI cutting | Broad-based rally; rate-sensitive (NBFCs, realty) lead; IT / pharma lag |

## Using this reference in a scenario report

In each scenario (Base / Bull / Bear), explicitly state the posture of these 5 channels:

```
Base Case (55%)
- RBI policy: hawkish pause for 6 months, then cut.
- USD/INR: range 83.5-85.5; gradual depreciation.
- FII/DII flows: FII neutral, DII adds ₹2L cr net over 12 months.
- Crude: $75-85 range.
- Capex cycle: sustained 15-20% YoY growth; private capex begins to tick up by Q3 FY26.
```

A scenario report that explicitly addresses each channel is more rigorous than one that hand-waves about "market conditions".
