---
name: indian-market-news-analyst
description: This skill should be used when analyzing recent market-moving news events and their impact on Indian equity markets (NSE/BSE) and commodities (MCX). Use this skill when the user requests analysis of major financial news from the past 10 days, wants to understand market reactions to RBI MPC decisions, needs assessment of geopolitical events' impact on Indian markets and commodities, or requires comprehensive review of earnings announcements from Nifty 50 heavyweights. The skill automatically collects news using WebSearch/WebFetch tools and produces impact-ranked analysis reports. All analysis thinking and output are conducted in English.
---

# Indian Market News Analyst

## Overview

This skill enables comprehensive analysis of market-moving news events from the past 10 days, focusing on their impact on Indian equity markets (NSE/BSE) and commodities (MCX). The skill automatically collects news from trusted Indian and global sources using WebSearch and WebFetch tools, evaluates market impact magnitude, analyzes actual market reactions, and produces structured English reports ranked by market impact significance.

## Prerequisites

- **Tools:** WebSearch and WebFetch tools must be available for news collection
- **API Keys:** None required (uses built-in web search capabilities)
- **Knowledge:** Familiarity with Indian financial markets terminology is helpful but not required

## Output

This skill produces **conversational guidance** during the analysis session. When the full workflow is executed, Claude generates a comprehensive Markdown report (see Step 6 for format) that can be saved to the `reports/` directory upon user request. No files are generated automatically; output is presented in the conversation.

## When to Use This Skill

Use this skill when:
- User requests analysis of recent major Indian market news (past 10 days)
- User wants to understand market reactions to specific events (RBI MPC decisions, earnings, geopolitical)
- User needs comprehensive Indian market news summary with impact assessment
- User asks about correlations between news events and commodity price movements on MCX
- User requests analysis of how RBI policy announcements or global events affected Indian markets
- User wants to understand FII/DII flow trends and their market impact

Example user requests:
- "Analyze the major Indian market news from the past 10 days"
- "How did the latest RBI MPC decision impact Nifty and Bank Nifty?"
- "What were the most important market-moving events for Indian markets this week?"
- "Analyze recent geopolitical news and their impact on Indian commodities"
- "Review Reliance and TCS earnings and their market impact"
- "What's driving FII selling in Indian markets recently?"

## Analysis Workflow

Follow this structured 6-step workflow when analyzing Indian market news:

### Step 1: News Collection via WebSearch/WebFetch

**Objective:** Gather comprehensive news from the past 10 days covering major events impacting Indian markets.

**Search Strategy:**

Execute parallel WebSearch queries covering different news categories:

**RBI Monetary Policy:**
- Search: "RBI MPC meeting past 10 days", "RBI repo rate decision", "RBI monetary policy", "RBI liquidity measures"
- Target: MPC decisions, repo rate changes, CRR/SLR adjustments, OMO operations, forward guidance, inflation commentary

**Inflation/Economic Data:**
- Search: "India CPI inflation [current month]", "India WPI data", "India GDP growth", "India PMI manufacturing services", "GST collection [current month]", "India IIP data", "India trade deficit"
- Target: Major economic data releases and surprises vs consensus

**Mega-Cap Earnings:**
- Search: "Reliance Industries earnings [current quarter]", "TCS quarterly results", "HDFC Bank results", "Infosys earnings", "ICICI Bank results", "HUL quarterly results", "ITC results", "L&T earnings", "Bharti Airtel results", "SBI quarterly results"
- Target: Results, guidance, market reactions for Nifty 50 heavyweights

**FII/DII Flows:**
- Search: "FII selling India [current month]", "DII buying India", "foreign portfolio investor India", "FPI flows India"
- Target: Significant flow trends, reasons for FII selling/buying, DII support levels

**Geopolitical Events:**
- Search: "India Pakistan tensions", "India China border", "Middle East conflict oil India", "US tariffs India", "China plus one India"
- Target: Conflicts, sanctions, trade disputes affecting Indian markets

**Commodity Markets:**
- Search: "MCX gold price India", "crude oil India import", "MCX crude oil", "OPEC meeting India impact", "gold import India"
- Target: Oil import costs, gold demand, MCX price movements

**SEBI/Regulatory News:**
- Search: "SEBI regulation [current month]", "SEBI F&O rules", "India IPO news", "SEBI circular"
- Target: Regulatory changes, F&O margin rules, IPO listings, compliance changes

**Corporate News:**
- Search: "India M&A announcement", "Nifty 50 company news", "India block deal", "India corporate governance"
- Target: Large corporate events, block deals, promoter transactions, governance issues

**Global Events Impacting India:**
- Search: "FOMC decision India impact", "US recession India", "global risk sentiment emerging markets"
- Target: Fed decisions, global risk-off events, EM contagion affecting India

**Recommended News Sources (Priority Order):**
1. Official sources: RBI.org.in, SEBI.gov.in, NSEIndia.com, BSEIndia.com, MoSPI (mospi.gov.in), PIB
2. Tier 1 Indian financial news: Moneycontrol, Economic Times, LiveMint, Business Standard, CNBC-TV18
3. Tier 2 Indian: BQ Prime (BloombergQuint), Financial Express, NDTV Profit
4. Global: Bloomberg, Reuters, Financial Times (for international events impacting India)

**Search Execution:**
- Use WebSearch for broad topic searches
- Use WebFetch for specific URLs from official sources (RBI circulars, SEBI orders) or major Indian news outlets
- Collect publication dates to ensure news is within 10-day window
- Capture: Event date, source, headline, key details, market context (pre-market, trading hours, post-market)

**Filtering Criteria:**
- Focus on Tier 1 market-moving events (see references/market_event_patterns.md)
- Prioritize news with clear impact on Nifty/Sensex, Bank Nifty, or sectoral indices
- Include FII/DII flow data as a standalone category
- Exclude: Stock-specific small-cap news, minor product updates, routine filings

Think in English throughout collection process. Document each significant news item with:
- Date and time (IST)
- Event type (monetary policy, earnings, geopolitical, FII/DII flows, etc.)
- Source reliability tier
- Initial market reaction (if observable)

### Step 2: Load Knowledge Base References

**Objective:** Access domain expertise to inform impact assessment.

Load relevant reference files based on collected news types:

**Always Load:**
- `references/market_event_patterns.md` - Comprehensive patterns for all major event types
- `references/trusted_news_sources.md` - Source credibility assessment

**Conditionally Load (Based on News Collected):**

If **RBI monetary policy news** found:
- Focus on: market_event_patterns.md → RBI MPC section
- Key frameworks: Repo rate hike/cut reactions, CRR/SLR impacts, hawkish/dovish tone, liquidity stance

If **geopolitical events** found:
- Load: `references/geopolitical_commodity_correlations.md`
- Focus on: Oil import dependency, India-Pakistan/China tensions, Middle East impact on India

If **mega-cap earnings** found:
- Load: `references/corporate_news_impact.md`
- Focus on: Specific company sections, sectoral index contagion patterns

If **commodity news** found:
- Load: `references/geopolitical_commodity_correlations.md`
- Focus on: Oil (India import dependency), Gold (India consumption), MCX-traded commodities

**Knowledge Integration:**
Compare collected news against historical patterns to:
- Predict expected market reactions for Indian indices
- Identify anomalies (market reacted differently than historical pattern)
- Assess whether reaction was typical magnitude or outsized
- Determine if FII/DII flow patterns amplified or dampened the reaction

### Step 3: Impact Magnitude Assessment

**Objective:** Rank each news event by market impact significance for Indian markets.

**Impact Assessment Framework:**

For each news item, evaluate across three dimensions:

**1. Asset Price Impact (Primary Factor):**

Measure actual or estimated price movements:

**Equity Markets (Indian Indices):**
- Nifty 50 / Sensex:
  - Severe: ±2%+ in day
  - Major: ±1-2%
  - Moderate: ±0.5-1%
  - Minor: ±0.2-0.5%
  - Negligible: <0.2%

- Sectoral Indices (Bank Nifty, Nifty IT, Nifty Pharma, Nifty Auto):
  - Severe: ±4%+
  - Major: ±2-4%
  - Moderate: ±1-2%
  - Minor: <1%

- Stock-specific (Nifty 50 heavyweights):
  - Severe: ±8%+ (and index weight causes Nifty move)
  - Major: ±4-8%
  - Moderate: ±2-4%

**Commodity Markets (MCX):**
- Crude Oil (MCX):
  - Severe: ±5%+
  - Major: ±3-5%
  - Moderate: ±1-3%

- Gold (MCX):
  - Severe: ±3%+
  - Major: ±1.5-3%
  - Moderate: ±0.5-1.5%

- Base Metals (Copper, Aluminum on MCX):
  - Severe: ±4%+
  - Major: ±2-4%
  - Moderate: ±1-2%

**Bond Markets (Indian G-Secs):**
- 10-Year G-Sec Yield:
  - Severe: ±15bps+ in day
  - Major: ±8-15bps
  - Moderate: ±3-8bps

**Currency Markets:**
- USD/INR:
  - Severe: ±1.5%+ (INR ±1 rupee+ move)
  - Major: ±0.75-1.5%
  - Moderate: ±0.3-0.75%

**FII/DII Flows:**
- Single-day FII flow:
  - Severe: ±₹5,000 Cr+ in single day
  - Major: ±₹3,000-5,000 Cr
  - Moderate: ±₹1,000-3,000 Cr

**2. Breadth of Impact (Multiplier):**

Assess how many markets/sectors affected:

- **Systemic (3x multiplier):** Multiple asset classes, global and Indian markets
  - Examples: RBI surprise rate action, global risk-off event, banking crisis, major geopolitical shock

- **Cross-Asset (2x multiplier):** Equities + commodities, or equities + currency
  - Examples: Inflation surprise, crude oil shock, major FII selling wave

- **Sector-Wide (1.5x multiplier):** Entire sector or related sectors
  - Examples: IT earnings cluster, banking results season, auto sales data, SEBI regulatory action

- **Stock-Specific (1x multiplier):** Single company (unless Nifty heavyweight with index impact)
  - Examples: Individual company earnings, M&A, promoter transactions

**3. Forward-Looking Significance (Modifier):**

Consider future implications:

- **Regime Change (+50%):** Fundamental market structure shift
  - Examples: RBI pivot from tightening to easing, major FDI policy change, new PLI scheme announcement

- **Trend Confirmation (+25%):** Reinforces existing trajectory
  - Examples: Consecutive elevated CPI prints, sustained FII selling, IT sector guidance downgrades

- **Isolated Event (0%):** One-off with limited forward signal
  - Examples: Single data point within range, company-specific issue, one-off block deal

- **Contrary Signal (-25%):** Contradicts prevailing narrative
  - Examples: Good news ignored by market, bad news rallied, FII selling absorbed by DII buying

**Impact Score Calculation:**

```
Impact Score = (Price Impact Score × Breadth Multiplier) + Forward-Looking Modifier

Price Impact Score:
- Severe: 10 points
- Major: 7 points
- Moderate: 4 points
- Minor: 2 points
- Negligible: 1 point
```

**Example Calculations:**

**RBI MPC Surprise 50bps Rate Hike (hawkish tone):**
- Price Impact: Nifty 50 -2.2% (Severe = 10 points)
- Breadth: Systemic (equities, bonds, INR, commodities all moved) = 3x
- Forward: Trend confirmation (ongoing tightening) = +25%
- **Score: (10 × 3) × 1.25 = 37.5**

**TCS Earnings Beat with Strong Guidance:**
- Price Impact: TCS +6%, Nifty IT +3% (Major = 7 points)
- Breadth: Sector-wide (IT services broadly) = 1.5x
- Forward: Trend confirmation (demand resilience) = +25%
- **Score: (7 × 1.5) × 1.25 = 13.13**

**Crude Oil Spike on Middle East Tensions:**
- Price Impact: MCX Crude +8%, Nifty -1.5% (Severe = 10 points)
- Breadth: Cross-asset (oil, equities, INR) = 2x
- Forward: Isolated event (no sustained escalation) = 0%
- **Score: (10 × 2) × 1.0 = 20**

**FII Selling ₹8,000 Cr in Single Day:**
- Price Impact: Nifty -1.8% (Major = 7 points)
- Breadth: Cross-asset (equities, INR weakened) = 2x
- Forward: Trend confirmation (sustained FII exit) = +25%
- **Score: (7 × 2) × 1.25 = 17.5**

**Ranking:**
After scoring all news items, rank from highest to lowest impact score. This determines report ordering.

### Step 4: Market Reaction Analysis

**Objective:** Analyze how Indian markets actually responded to each event.

For each significant news item (Impact Score >5), conduct detailed reaction analysis:

**Immediate Reaction (Intraday):**
- Direction: Positive, negative, mixed
- Magnitude: Align with price impact categories
- Timing: Pre-market (SGX Nifty), opening bell, during trading (9:15 AM - 3:30 PM IST), post-market
- Volatility: India VIX movement

**Multi-Asset Response:**

**Equities:**
- Index performance (Nifty 50, Sensex, Bank Nifty, Nifty Midcap 100, Nifty Smallcap 100)
- Sectoral rotation (Nifty IT, Nifty Bank, Nifty Pharma, Nifty Auto, Nifty FMCG, Nifty Realty, Nifty Metal)
- Individual stock moves (Nifty 50 heavyweights, relevant companies)
- Large-cap vs Mid-cap vs Small-cap divergences
- Advance-decline ratio on NSE

**Fixed Income:**
- G-Sec yields (10-Year benchmark, 5-Year, short-term T-Bills)
- Yield curve shape (steepening, flattening)
- Corporate bond spreads (AAA, AA)
- SDL spreads (State Development Loans)

**Commodities (MCX):**
- Energy: MCX Crude Oil, MCX Natural Gas
- Precious Metals: MCX Gold, MCX Silver
- Base Metals: MCX Copper, MCX Aluminum, MCX Zinc (if relevant)
- Agricultural: NCDEX commodities (if relevant)

**Currency:**
- USD/INR (primary)
- INR vs other EM currencies (relative performance)
- RBI intervention signals (reserves data, NDF market activity)

**Derivatives:**
- India VIX (volatility index)
- Nifty options activity (put/call ratio, max pain, unusual OI build-up)
- FII derivative positions (index futures long/short ratio)

**FII/DII Flow Analysis:**
- Cash market: FII net buy/sell, DII net buy/sell
- Derivative market: FII index futures position changes
- Cumulative flow trends (weekly/monthly)

**Pattern Comparison:**

Compare observed reaction against expected pattern from knowledge base:

- **Consistent:** Reaction matched historical pattern
  - Example: RBI rate hike → Bank Nifty down, bond yields up (as expected)

- **Amplified:** Reaction exceeded typical pattern
  - Example: CPI print +0.3% above consensus → Selloff 2x typical (FII selling amplified)

- **Dampened:** Reaction less than historical pattern
  - Example: Geopolitical event → Nifty barely moved (DII buying absorbed selling)

- **Inverse:** Reaction opposite of historical pattern
  - Example: Hawkish RBI but market rallied (already priced in, forward guidance dovish)

**Anomaly Identification:**

Flag reactions that deviate significantly from patterns:
- Market shrugged off typically market-moving news
- Overreaction to typically minor news
- FII/DII flow divergence (FII selling but market up on DII support)
- Safe havens didn't work (gold down despite risk-off)
- SGX Nifty divergence from actual opening

**Sentiment Indicators:**
- Risk-On vs Risk-Off: Which regime dominated
- FII positioning: Net long/short in derivatives
- India VIX levels and trend
- Retail participation: Demat account additions, SIP flow trends

### Step 5: Correlation and Causation Assessment

**Objective:** Distinguish direct impacts from coincidental timing.

**Multi-Event Analysis:**

When multiple significant events occurred in the 10-day period, assess interactions:

**Reinforcing Events:**
- Same directional impact
- Example: Hawkish RBI MPC + hot CPI + FII selling → Triple negative for equities, amplified move
- Combined impact often non-linear (greater than sum of parts)

**Offsetting Events:**
- Opposite directional impacts
- Example: Strong TCS earnings (positive) + crude oil spike (negative) → Muted net reaction
- Identify which factor dominated

**Sequential Events:**
- One event set up reaction to next
- Example: Global risk-off first, then domestic data miss → Cumulative selling pressure
- Path dependence matters

**Coincidental Timing:**
- Events unrelated but occurred simultaneously
- Difficult to isolate individual impacts
- Note uncertainty in attribution

**India-Specific Correlation Factors:**

**FII/DII Flow Dynamics:**
- FII selling often coincides with EM-wide risk-off (USD strength, US yields rising)
- DII buying (mutual fund SIP flows) provides floor support
- Net flow determines short-term direction; analyze both sides

**Global-to-India Transmission:**
- US market close → SGX Nifty → Indian market open
- Fed decisions → Dollar strength → INR weakness → FII outflows → Nifty pressure
- China economic data → Commodity prices → Metal/mining stocks → Nifty

**Crude Oil-India Nexus:**
- Crude spike → INR weakness → Current account deficit worry → FII selling → Nifty down
- Crude decline → INR support → Inflation easing → Rate cut hopes → Nifty up

**Monsoon-Market Linkage:**
- Good monsoon → Rural demand → FMCG, Auto, Agri stocks benefit
- Poor monsoon → Food inflation → RBI hawkish → Rate-sensitive stocks negative

**Transmission Mechanisms:**

**Direct Channel:**
- News → Immediate asset price reaction
- Example: RBI rate cut → Bank Nifty rallies immediately

**Indirect Channels:**
- News → Economic impact → Asset prices
- Example: Crude spike → Import bill up → CAD worry → INR weakens → IT stocks benefit (export earners)

**Sentiment Channel:**
- News → Risk appetite shift → Broad asset reallocation
- Example: Global banking crisis → FII pull out from EM → Indian equities sell off

**Feedback Loops:**
- Initial reaction creates secondary effects
- Example: FII selling → INR weakens → More FII selling (currency loss adds to equity loss) → Deeper selloff

### Step 6: Report Generation

**Objective:** Create structured English Markdown report ranked by market impact.

**Report Structure:**

```markdown
# Indian Market News Analysis Report - [Date Range]

## Executive Summary

[3-4 sentences covering:]
- Period analyzed (specific dates)
- Number of significant events identified
- Dominant market theme/regime (risk-on/risk-off, FII/DII dynamics, sectoral rotation)
- Top 1-2 highest-impact events

## Market Impact Rankings

[Table format, sorted by Impact Score descending]

| Rank | Event | Date | Impact Score | Asset Classes Affected | Market Reaction |
|------|-------|------|--------------|------------------------|-----------------|
| 1 | [Event] | [Date] | [Score] | [Nifty, Bank Nifty, INR, etc.] | [Brief reaction] |
| 2 | ... | ... | ... | ... | ... |

---

## Detailed Event Analysis

[For each event in rank order, provide comprehensive analysis]

### [Rank]. [Event Name] (Impact Score: [X])

**Event Date:** [Date, Time IST]
**Event Type:** [RBI Policy / Earnings / Geopolitical / Economic Data / FII-DII / SEBI Regulatory / Corporate]
**News Source:** [Source, with credibility tier]

#### Event Summary
[3-4 sentences describing what happened]
- Key details (e.g., rate decision, earnings beat/miss magnitude, FII flow quantum)
- Context (was this expected, surprise factor, consensus estimates)
- Forward guidance or implications stated

#### Market Reaction

**Immediate (Day-of):**
- **Equities:** Nifty 50 [+/-X%], Sensex [+/-X%], Bank Nifty [+/-X%], Sectoral rotation [details]
- **Bonds:** 10Y G-Sec yield [change in bps], corporate spreads [movement]
- **Commodities:** MCX Gold [+/-X%], MCX Crude [+/-X%] (if relevant)
- **Currency:** USD/INR [+/- paise], RBI intervention [if any]
- **Volatility:** India VIX [level/change]
- **Flows:** FII [+/- ₹X Cr], DII [+/- ₹X Cr]

**Follow-Through (Subsequent Sessions):**
- [Direction: sustained, reversed, or consolidated]
- [FII/DII flow continuation or reversal]
- [Additional price action details if significant]

**Pattern Comparison:**
- **Expected Reaction:** [Based on historical patterns from knowledge base]
- **Actual vs Expected:** [Consistent / Amplified / Dampened / Inverse]
- **Explanation of Deviation:** [If applicable, why reaction differed; role of FII/DII flows]

#### Impact Assessment Detail

**Asset Price Impact:** [Severe/Major/Moderate/Minor] - [Justification]
**Breadth:** [Systemic/Cross-Asset/Sector/Stock-Specific] - [Affected markets]
**Forward Significance:** [Regime Change/Trend Confirmation/Isolated/Contrary] - [Rationale]

**Calculated Score:** ([Price Score] × [Breadth Multiplier]) × [Forward Modifier] = [Total]

#### Sector-Specific Impacts

[If relevant, detail which Nifty sectors were most affected]
- [Sector 1]: [Impact and reason]
- [Sector 2]: [Impact and reason]
- [Example: Bank Nifty -3% (NIM compression fears), Nifty IT +2% (INR depreciation benefit)]

#### Geopolitical-Commodity-India Correlation Analysis

[Include this section only for geopolitical or commodity events]
- [Specific commodity affected]: [MCX price movement]
- [India import/consumption impact]: [CAD, inflation, fiscal deficit implications]
- [Historical precedent]: [Comparison to similar past events in India]
- [Expected duration]: [Temporary shock vs sustained impact on Indian economy]

[Repeat detailed analysis for each ranked event]

---

## Thematic Synthesis

### Dominant Market Narrative
[Identify overarching theme across the 10-day period for Indian markets]
- [E.g., "FII selling dominated despite strong DII support, driven by US dollar strength"]
- [E.g., "Banking sector resilience drove Nifty higher despite global headwinds"]

### Interconnected Events
[Analyze how events related or compounded for Indian markets]
- [Event A] + [Event B] → [Combined impact analysis]
- [Global-to-India transmission chains]

### Market Regime Assessment
**Risk Appetite:** [Risk-On / Risk-Off / Mixed]
**Evidence:**
- [Supporting indicators: FII/DII flows, India VIX, sectoral performance, advance-decline ratio]

**Sectoral Rotation Trends:**
- [Large-cap vs Mid-cap vs Small-cap]
- [Cyclicals vs Defensives]
- [Export-oriented (IT, Pharma) vs Domestic (Banks, FMCG, Auto)]
- [Outperformers and underperformers with Nifty sectoral index data]

### FII/DII Flow Analysis
**FII Net Flow (Period):** [₹X Cr net buy/sell]
**DII Net Flow (Period):** [₹X Cr net buy/sell]
**Key Observations:**
- [Flow drivers: US yields, dollar index, EM allocation, India-specific factors]
- [DII support sustainability: SIP flows, insurance/pension fund buying]

### Anomalies and Surprises
[Highlight unexpected market reactions in Indian context]
1. [Event]: Market reacted [unexpectedly] because [explanation]
2. [Continue for significant anomalies]

---

## Commodity Market Deep Dive (India Focus)

[Dedicated section for commodity movements relevant to India]

### Energy
- **Crude Oil (MCX / Brent):** [Price level in ₹ and $, % change over period, India import bill impact]
- **Natural Gas (MCX):** [If significant movement]
- **Key Events:** [OPEC decisions, geopolitical, India fuel price revisions]
- **India Impact:** [CAD implications, OMC profitability, fuel subsidy burden]

### Precious Metals
- **Gold (MCX):** [Price in ₹/10g, % change, wedding/festival demand context]
- **Silver (MCX):** [If significant divergence from gold]
- **Drivers:** [Global safe-haven flows, INR movement, import duty changes, RBI gold purchases]

### Base Metals
- **Copper (MCX):** [As economic barometer - China demand, India infra spending]
- **Aluminum, Zinc (MCX):** [If relevant supply/demand news]
- **India Factor:** [PLI scheme for metals, domestic demand trends]

### Agricultural (If Relevant)
- **NCDEX commodities:** [Monsoon impact, MSP changes, export bans]
- **Food Inflation:** [Vegetable prices, pulses, edible oil - impact on CPI]

---

## Forward-Looking Implications

### Market Positioning Insights
[What the news suggests for Indian market positioning]
- [Nifty valuation context: PE ratio, earnings growth trajectory]
- [FII flow outlook: Global factors, India relative attractiveness]
- [Sector positioning: Which sectors likely to outperform/underperform]

### Upcoming Catalysts (India-Specific)
[Events on horizon that may be set up by recent news]
- [Next RBI MPC meeting date and expectations]
- [Upcoming earnings season: Key companies reporting]
- [Economic data releases: CPI, GDP, PMI dates]
- [Global events: FOMC, ECB meetings and India transmission]
- [India-specific: Budget, monsoon progress, election cycle]

### Risk Scenarios
[Based on recent news, identify key risks for Indian markets]
1. **[Risk Name]:** [Description, probability, Nifty/INR impact estimate]
2. **[Risk Name]:** [Description, probability, sector impact]
3. [Continue for 3-5 key risks]

---

## Data Sources and Methodology

### News Sources Consulted
[List primary sources used, organized by tier]
- **Official Sources:** [e.g., RBI.org.in, SEBI.gov.in, NSEIndia.com, MoSPI]
- **Tier 1 Indian Financial News:** [e.g., Moneycontrol, Economic Times, LiveMint]
- **Global Sources:** [e.g., Bloomberg, Reuters (for international events)]

### Analysis Period
- **Start Date:** [Specific date]
- **End Date:** [Specific date]
- **Total Days:** 10

### Market Data
- Equity indices: NSE, BSE data
- Commodity prices: MCX
- FII/DII flows: NSDL, CDSL, NSE daily data
- Economic data: RBI, MoSPI, CMIE

### Knowledge Base References
- `market_event_patterns.md` - Historical reaction patterns for Indian markets
- `geopolitical_commodity_correlations.md` - India-centric geopolitical-commodity frameworks
- `corporate_news_impact.md` - Indian mega-cap impact analysis
- `trusted_news_sources.md` - Indian source credibility assessment

---

*Analysis Date: [Date report generated]*
*Language: English*
*Analysis Thinking: English*

```

**File Naming Convention:**
`indian_market_news_analysis_[START_DATE]_to_[END_DATE].md`

Example: `indian_market_news_analysis_2024-10-25_to_2024-11-03.md`

**Report Quality Standards:**
- Objective, fact-based analysis (no speculation beyond probability-weighted scenarios)
- Quantify price movements with specific percentages and ₹ amounts for flows
- Cite sources for major claims
- Distinguish between correlation and causation
- Acknowledge uncertainty when attributing market moves to specific news
- Use proper Indian financial terminology (Nifty, Sensex, G-Sec, FII/DII, MCX)
- Include FII/DII flow data alongside price action for complete picture
- Maintain consistent English throughout

### Step 7: Email Report to Recipients

After saving the report to `reports/`, email it to configured recipients:

```bash
python3 scripts/send_report_email.py reports/<report_filename>.md
```

Skip this step silently if `email_config.json` has no recipients configured or the script exits non-zero.

## Key Analysis Principles

When conducting Indian market news analysis:

1. **Impact Over Noise:** Focus on truly market-moving news for Indian equities, filter out minor events
2. **Multi-Asset Perspective:** Analyze across Indian equities, G-Secs, MCX commodities, INR to understand full impact
3. **FII/DII Flow Context:** Always consider institutional flow data; FII/DII dynamics are critical drivers of Indian market direction
4. **Pattern Recognition:** Compare against historical Indian market precedents while noting unique aspects
5. **Global-to-India Transmission:** Trace how global events (Fed, crude oil, EM sentiment) transmit to Indian markets
6. **Causation Discipline:** Be rigorous about attributing market moves to specific news vs coincidental timing or flow-driven moves
7. **Forward-Looking:** Emphasize implications for future Indian market behavior, not just backward-looking description
8. **Objectivity:** Separate market reaction (what happened) from personal market view (what should happen)
9. **Quantification:** Use specific numbers (%, bps, ₹ Cr for flows) rather than vague terms
10. **Source Credibility:** Weight official Indian sources (RBI, SEBI, NSE) and Tier 1 Indian news over rumors
11. **India VIX Context:** Reference volatility regime for understanding reaction magnitudes
12. **English Consistency:** All thinking, analysis, and output in English for consistency

## Common Pitfalls to Avoid

**Over-Attribution:**
- Not every Nifty move is news-driven (FII/DII flows, options expiry, month-end rebalancing exist)
- Acknowledge when attribution is uncertain

**FII Flow Tunnel Vision:**
- Don't attribute every down day to FII selling; DII activity, retail participation, and derivatives positioning matter
- Look at net flows, not just one side

**Global Copy-Paste:**
- Don't assume Indian market will react identically to US/global pattern
- India has unique dynamics: DII cushion, retail SIP flows, regulatory framework

**Recency Bias:**
- Latest news isn't always most important
- Rank by actual impact, not chronological order

**Ignoring Magnitude:**
- A CPI print 0.1% above consensus is different from 0.5% above
- ₹1,000 Cr FII selling is different from ₹5,000 Cr
- Quantify surprise factor

**Single-Factor Analysis:**
- Indian markets respond to both global and domestic factors simultaneously
- Acknowledge interaction effects between global risk sentiment and domestic fundamentals

## Resources

### references/

**market_event_patterns.md** - Comprehensive knowledge base covering:
- RBI MPC events (repo rate, CRR, SLR, liquidity stance)
- India inflation data (CPI, WPI, core inflation)
- India employment data (CMIE, EPFO)
- India GDP reports (GVA basis, quarterly)
- India-specific data (GST collections, IIP, PMI, auto sales, fiscal deficit)
- FII/DII flow patterns and market impact
- SEBI regulatory actions
- Corporate earnings (Nifty 50 heavyweights)
- Geopolitical events impacting India
- Historical case studies (demonetization, IL&FS, COVID India, Adani-Hindenburg)
- Pattern recognition framework and sentiment analysis

**geopolitical_commodity_correlations.md** - India-centric correlations covering:
- Crude oil import dependency and CAD impact
- Gold consumption patterns and import duty sensitivity
- India-Pakistan tensions and defense sector impact
- India-China border tensions and supply chain shifts
- Monsoon as macro-equivalent event (agriculture, food inflation, rural demand)
- Middle East instability and Indian diaspora/remittance impact
- Global trade wars and India's China+1 positioning
- Commodity correlation tables from India's perspective

**corporate_news_impact.md** - Indian mega-cap analysis framework:
- Nifty 50 heavyweights (Reliance, HDFC Bank, TCS, Infosys, ICICI Bank)
- IT sector (TCS, Infosys, Wipro, HCL Tech) - USD/INR sensitivity, deal flow
- Banking sector (HDFC Bank, ICICI, SBI, Kotak, Axis) - NPA cycles, NIM
- FMCG sector (HUL, ITC, Nestle, Dabur) - rural demand, input costs
- Auto sector (M&M, Tata Motors, Maruti) - monthly sales data impact
- Pharma sector (Sun Pharma, Dr Reddy's, Cipla) - USFDA, API supply
- Capital Goods (L&T, ABB, Siemens) - order book, infra spending
- Sector contagion patterns (Nifty sectoral indices)
- Nifty 50 weight concentration and index impact framework

**trusted_news_sources.md** - Indian source credibility guide:
- Tier 1 primary sources (RBI, SEBI, NSE, BSE, MoSPI, PIB)
- Tier 2 major Indian financial news (Moneycontrol, ET, LiveMint, Business Standard, CNBC-TV18)
- Tier 3 specialized sources (Trendlyne, Screener.in, MCX, NCDEX, Capitalmind)
- Tier 4 analysis and research (CRISIL, ICRA, institutional brokerages)
- Global sources for international events (Bloomberg, Reuters, FT)
- Source quality assessment criteria
- Recommended search strategies for 10-day Indian market analysis

## Important Notes

- All analysis thinking must be conducted in English
- All output Markdown files must be in English
- Use WebSearch and WebFetch tools to collect news automatically
- Focus on trusted Indian news sources as defined in references
- Rank events by impact score (price impact × breadth × forward significance)
- Target analysis period: Past 10 days from current date
- Emphasize Indian equity markets (NSE/BSE), FII/DII flows, and MCX commodities as primary analysis subjects
- RBI MPC decisions and FII/DII flow trends receive highest priority analysis
- Always include FII/DII flow context alongside price action
- Global events must be analyzed through India-impact lens (crude oil, USD/INR, EM sentiment)
- Distinguish between correlation and causation rigorously
- Quantify all market reactions with specific percentages and ₹ amounts
- Load appropriate reference files based on news types collected
- Generate comprehensive reports ranked by market impact (highest impact first)
