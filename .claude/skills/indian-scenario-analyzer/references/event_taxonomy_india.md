# Indian Market Event Taxonomy

Classify every headline into one of seven categories. This drives which sub-playbook to load and which primary source to WebFetch.

## 1. Monetary Policy (RBI MPC)

Any decision or signal by the Reserve Bank of India's Monetary Policy Committee.

**Specific events:**
- Repo rate change (±25 / ±50 bps)
- Reverse repo / Standing Deposit Facility (SDF) rate change
- Cash Reserve Ratio (CRR) change
- Statutory Liquidity Ratio (SLR) change
- Open Market Operations (OMO) — bond buying/selling
- Long-Term Repo Operations (LTROs), Targeted Long-Term Repo Operations (TLTROs)
- Stance change (accommodative / neutral / withdrawal of accommodation / calibrated tightening)
- Inflation / GDP forecast revision
- RBI Governor speech signalling new policy bias

**Primary sources:**
- rbi.org.in (press releases, MPC minutes, monetary policy report)
- economictimes.indiatimes.com / livemint.com for expert analysis

**Typical transmission:**
Rate ↑ → bond yields ↑ → equity discount rate ↑ → growth / long-duration names down → banks short-term positive on NIM but medium-term negative on credit growth → rupee strengthens → IT & pharma (export earners) negative → real estate / auto (consumer credit) negative.

## 2. Fiscal / Union Budget / GST

Government-side policy levers.

**Specific events:**
- Union Budget (annual, 1 Feb; interim every 5 years before election)
- GST Council decisions (rate changes, threshold changes, inverted-duty fixes)
- Capital gains tax changes (STCG, LTCG, tax on buybacks)
- Tax slab changes (affecting consumer discretionary)
- Infrastructure capex outlay
- PSU disinvestment announcements (LIC, Air India, BPCL variants)
- Production-Linked Incentive (PLI) scheme announcements / expansions
- Tariff / import duty changes (steel, electronics, gold)
- Export duty changes (iron ore, petroleum products)

**Primary sources:**
- indiabudget.gov.in (budget documents)
- gst.gov.in (GST Council press releases)
- finance ministry press release site (PIB)
- NSE/BSE reaction data same day

**Typical transmission:**
Capex up → infra / cement / capital goods up. Personal tax cut → auto, FMCG, retail, consumer durables up. LTCG hike → broad equity market de-rate short term → FPI re-allocation. Export duty on steel → steel ↓ but downstream (auto, capital goods) ↑.

## 3. Regulation / SEBI / Exchange

Market-structure and listed-entity regulation.

**Specific events:**
- SEBI LODR / Reg 30 amendments (disclosure norms)
- F&O margin / lot-size / new product rules (e.g., 2024 expiry-day change, FPI position limits)
- FPI KYC / ownership cap / sector-specific cap changes
- Mutual-fund regulations (risk-o-meter, scheme categorization)
- Insider-trading rules, buy-back rules
- REIT / InvIT norms
- Stock-broker regulations (account aggregation, settlement cycle)
- Listing obligations (e.g., shift to T+0 settlement)
- New product approvals (weekly expiries, specific derivative instruments)
- Enforcement — SEBI order on specific listed entity

**Primary sources:**
- sebi.gov.in (circulars, orders, board meeting outcomes)
- nseindia.com / bseindia.com (exchange circulars)

**Typical transmission:**
Tightening → speculative / penny-stock universe hit. Loosening → derivatives / brokerages up. Specific-entity enforcement → that entity's price drop and potential sector contagion.

## 4. Geopolitics / Commodities

External shocks that transmit to India primarily via crude oil, rupee, and risk appetite.

**Specific events:**
- Middle East conflict (oil spike risk)
- US-China trade dispute (supply chain, Indian export competitiveness)
- Russia-Ukraine (gas, wheat, gold flows)
- OPEC+ output decisions (crude price)
- Fed policy / DXY moves (USD/INR transmission)
- India-specific: Pakistan border tensions, Myanmar, Bangladesh relations
- China economic stimulus / slowdown (metals demand for India)
- Central bank gold-buying trends

**Primary sources:**
- Reuters, Bloomberg (for speed)
- NSE India sector data for reaction
- Commodity exchange data (MCX India for crude/gold/silver)

**Typical transmission:**
Crude ↑ → OMCs (BPCL/HPCL/IOC) margin squeeze → autos / paints / airlines input cost ↑ → CPI ↑ → RBI hawkish → rupee weakness → IT earners ↑. Risk-off globally → FPI outflow → smallcaps ↓ disproportionately → RBI FX intervention → rupee stabilized.

## 5. Sectoral / Industry Policy

Specific industry signals that don't fit the other buckets.

**Specific events:**
- PLI scheme expansion (auto, pharma, textiles, electronics)
- Semiconductor policy (India Semiconductor Mission)
- Renewable energy targets / tender results
- Defense offset / Make-in-India tenders
- EV policy / FAME subsidy changes
- Real-estate / RERA rule changes
- Telecom spectrum auctions / tariff hikes
- Coal / power sector reform (discom restructuring)
- Drug Price Control Order (DPCO) changes
- Agricultural MSP / fertiliser subsidy

**Primary sources:**
- Respective ministry websites (MoEFCC for renewables, MoCI for telecom, MoRT&H for roads)
- Industry body press releases (SIAM for autos, IPA for pharma)

**Typical transmission:**
Sector-specific; consult `india_sector_sensitivity.md` for mapping.

## 6. Corporate / Earnings / M&A

Single-entity events.

**Specific events:**
- Quarterly results (beat / miss / guidance revision)
- M&A (acquirer / target / merger)
- Demerger / spin-off
- OFS (Offer for Sale), QIP (Qualified Institutional Placement), Rights issue
- Promoter action (pledge increase, promoter sale, insider buying)
- Credit rating action on listed entity
- Large contract win / loss
- Regulatory enforcement on the entity
- Management change (CEO / CFO / CMD)

**Primary sources:**
- NSE / BSE corporate announcements (live feed)
- Company's IR page
- Bloomberg Quint, Moneycontrol for immediate analysis

**Typical transmission:**
Direct single-stock effect; sector peers may be flagged on readthrough (positive or negative). Sector index impact depends on weight.

## 7. Currency / External / FII Flows

Macro flow events that drive the big-picture tide.

**Specific events:**
- USD/INR breakout above 84 / 85 / 86 psychological levels
- Sharp FII outflow days (> ₹5,000 cr single-day equity sell)
- FII debt flows (+/-)
- RBI FX intervention (reserves jump or drop)
- Trade balance / current account deficit prints (monthly)
- JP Morgan / Bloomberg global bond index inclusion
- Sovereign rating action on India (Moody's, S&P, Fitch)
- MSCI index weight change for India

**Primary sources:**
- RBI database (foreign exchange data, FII/DII)
- NSDL (nsdl.co.in — FPI daily data)
- Trading Economics India section for macro

**Typical transmission:**
FPI outflow → broad equity down, IT + pharma (USD earners) relatively insulated, financials + consumption hit. Rupee weakness → IT / pharma up, capital-goods importers down, crude cost up.

## Classification tips

- Most headlines fit exactly one bucket. When overlapping, choose the **dominant driver**.
- Check if the event has a **catalyst date** (e.g., Budget = 1 Feb) or is a **reaction to something else** (e.g., FPI flows responding to Fed).
- For multi-entity earnings days (e.g., Nifty 50 heavyweights reporting in the same week), treat each separately or build a sector-composite scenario.

## India event calendar anchors (reference)

| Event | Rough schedule |
|-------|----------------|
| RBI MPC | 6 times / year (Feb, Apr, Jun, Aug, Oct, Dec) |
| Union Budget | 1 Feb (annual) |
| Interim / Vote-on-account Budget | Every 5 years in election year (Feb) |
| GST Council | Quarterly-ish; dates variable |
| GDP release | End of Feb (Q3), End of May (Q4 + annual) |
| CPI print | 12th of each month |
| WPI print | 14th of each month |
| IIP | Late every month for prior month |
| Trade balance | 15th of month for prior |
| Q1 / Q2 / Q3 / Q4 earnings season | Apr-May / Jul-Aug / Oct-Nov / Jan-Feb |
| F&O expiry | Last Thursday of month (monthly); Tuesday/Thursday for weekly Nifty/BankNifty |
| MSCI / FTSE rebalancing | Feb, May, Aug, Nov |
| Fed meetings (global) | 8 / year |
