# Stock Analysis Report Template

## Report Structure (Deep Dive — 15 sections)

The Deep Dive report has 15 sections, in this order. Sections marked NEW are added by the deep-dive workflow's chained skills (Phase B / Phase E / Phase F.2-3); they do not appear in the legacy comprehensive report. Quick mode produces only sections 1, 2, 3 (truncated), 5 (truncated), 8 (truncated), 13, 15.

| # | Section | Source |
|---|---------|--------|
| 1 | Executive Summary | Synthesis |
| 2 | Company Overview | Web search |
| 3 | Macro & Sector Context (NEW) | indian-macro-regime, sector-analyst, market-environment, top-detector |
| 4 | Investment Thesis | Synthesis |
| 5 | Fundamental Analysis | Web search |
| 6 | Promoter & Institutional Holdings | Web search |
| 7 | Valuation Analysis | Web search + peer comparison |
| 8 | Technical Analysis | indian-technical-analyst (chart) OR computed from NSEDataClient |
| 9 | Risk Assessment (incl. Backtest Sanity sub-section, NEW) | Synthesis + backtest-expert |
| 10 | Catalysts and Timeline | Web search |
| 11 | Dividend Distress Check (NEW; only if dividend-paying) | indian-dividend-review-monitor |
| 12 | 18-Month Scenario View (NEW; only if major catalyst) | indian-scenario-analyzer |
| 13 | Recommendation | Synthesis |
| 14 | Position Sizing & Tracking (NEW; replaces old sizing stub) | indian-position-sizer + indian-trader-memory |
| 15 | Conclusion | Synthesis |

---

### 1. Executive Summary
Brief 2-3 paragraph overview that can stand alone:
- Company overview (1 sentence)
- Investment thesis (bull case in 2-3 sentences)
- Key risks (1-2 sentences)
- Valuation summary (current vs fair value estimate)
- Recommendation (Buy/Hold/Sell) with conviction level

### 2. Company Overview
- **Business Description**: What the company does, main products/services
- **Industry**: Sector classification and industry dynamics
- **Market Position**: Market cap, rank in industry
- **Promoter Group**: Promoter name/group and background
- **Key Statistics**: Quick reference table
  - Ticker, Exchange (NSE/BSE)
  - Market Cap (₹Cr)
  - Current Price (₹)
  - 52-Week Range (₹)
  - Average Volume
  - Face Value (₹)
- **User Holding Context** (only if symbol is in the user's Kite portfolio — loaded via `_shared/kite_client.load_portfolio()`; skipped in generic mode)
  - Current weight % of book
  - Average cost (₹) and unrealised P&L (₹ and %)
  - Holding period (days) and STCG / LTCG status
  - Cite as: "User holds NN shares at ₹X avg, currently at ₹Y (P&L Z%); A days held → STCG"

### 3. Macro & Sector Context (NEW — Deep Dive only)

Single short table answering "is this stock fighting or supported by the broader environment?":

| Layer | Reading | Stance for this stock |
|-------|---------|------------------------|
| Macro regime (12-24 mo) | e.g., "Broadening" | Tailwind / Neutral / Headwind |
| Sector trend (1-3 mo) | e.g., "Nifty IT — uptrend, +5.4% 1m" | Tailwind / Neutral / Headwind |
| Top-risk score (tactical) | e.g., "44.6 / Elevated" | Raises bar / Neutral / Lowers bar |
| India VIX | e.g., "18.6 (20d avg 21.9)" | Risk-on / Mixed / Risk-off |
| FII / DII flows (last 5d) | e.g., "FII -₹8,500 Cr / DII +₹7,800 Cr" | DII supportive / Neutral / Both selling |

Add 1-paragraph synthesis: "The macro regime is X; the sector is in a Y phase; the tactical top risk is Z; combined, the environment is {tailwind / neutral / headwind} for this stock over the next 3-12 months."

If any chained skill output is stale or unavailable, mark the row as "(based on data through {date})" and proceed without fabrication.

### 4. Investment Thesis
**Bull Case** (Why to invest):
- 3-5 strongest positive factors
- Support each with data/evidence
- Quantify when possible

**Bear Case** (Risks and concerns):
- 3-5 main risk factors
- Alternative scenarios where investment doesn't work
- Probability assessment when possible

### 5. Fundamental Analysis

**Business Quality**
- Competitive advantages/moats
- Management and promoter quality assessment
- Business model sustainability

**Financial Performance** (Use tables for clarity)
- Revenue trends (3-5 years)
- Profitability metrics trends (EBITDA margin, PAT margin, ROE, ROCE)
- Balance sheet strength
- Cash flow analysis
- Key ratios

**Growth Analysis**
- Historical growth rates
- Growth drivers
- Future growth prospects
- Market opportunity size
- Government policy tailwinds (PLI, Make in India, etc.)

### 6. Promoter and Institutional Holdings

**Promoter Analysis** (Table format - last 4-8 quarters)
- Promoter holding % and trend
- Promoter pledging % and trend
- Recent promoter buying/selling (SAST disclosures)
- Promoter group entities and structure

**Institutional Holdings** (Table format - last 4 quarters)
- FII holding % and trend
- DII holding % and trend
- Mutual fund holding % and trend
- Notable institutional investors (if known)

**Interpretation**
- Assessment of promoter commitment
- Institutional confidence signal
- Any concerning trends

### 7. Valuation Analysis

**Current Valuation Metrics** (Table format)
- P/E (current, forward, 5-year avg)
- PEG
- P/B
- P/S
- EV/EBITDA
- EV/Sales
- Dividend Yield (if applicable)

**Peer Comparison** (Table format)
Compare key metrics against 3-5 direct competitors

**Fair Value Estimate**
- Valuation methodology used
- Key assumptions
- Fair value range (conservative to optimistic)
- Margin of safety vs current price
- Target price with timeframe

### 8. Technical Analysis

**Trend Analysis**
- Current trend direction
- Key support/resistance levels
- Moving average positions
- Performance relative to Nifty 50 / Sensex

**Indicator Summary**
- RSI reading and interpretation
- MACD status
- Volume trends
- Other relevant indicators

**Chart Patterns**
- Notable patterns forming or completed
- Breakout/breakdown levels to watch

**Technical Outlook**
- Short-term (1-3 months)
- Medium-term (3-6 months)

### 9. Risk Assessment

**Company-Specific Risks** (Prioritized)
1. [Highest risk with impact and probability]
2. [Second risk]
3. [Third risk]

**Promoter Risks**
- Pledging concerns
- Governance issues
- Related party transactions

**Market/Macro Risks**
- Economic sensitivity (GDP, inflation)
- RBI monetary policy impact
- Rupee movement exposure
- Regulatory changes (SEBI, sector regulators)
- Global macro contagion (FII flows)

**Risk Mitigation**
- Company's risk management
- Diversification considerations
- Position sizing recommendations

**Backtest Sanity (NEW — Deep Dive only)**

A best-effort robustness check on the proposed entry rule using `backtest-expert`. Disclose explicitly that this is a sanity check, not a rigorous historical study.

| Field | Value |
|-------|-------|
| Entry rule | (e.g., "buy on 50-DMA pullback with 1×ATR stop") |
| Total trades (estimate) | NN |
| Win rate (estimate) | NN% |
| Avg win / loss | +X.X% / -X.X% |
| Max drawdown | NN% |
| Years tested | N |
| Per-dimension scores | (sample-size, expectancy, risk-mgmt, robustness, execution) |
| **Verdict** | **Deploy / Refine / Abandon** |
| Caveat | Best-effort estimates; not a back-tested study |

If verdict is Refine or Abandon, downgrade conviction by one tier in section 13.

### 10. Catalysts and Timeline

**Positive Catalysts** (with expected timing)
- Upcoming events that could drive price up
- Quarterly results, order wins, capacity expansion
- Government policy announcements, regulatory approvals
- Sector-specific events

**Negative Risks** (with timing)
- Events that could drive price down
- Regulatory actions, policy changes
- Debt maturities, promoter share sales

### 11. Dividend Distress Check (NEW — Deep Dive only; skip if no dividend history)

T1-T5 status from `indian-dividend-review-monitor`:

| Trigger | Status | Evidence |
|---------|--------|----------|
| T1 — Dividend cut/skip | OK / WARN / REVIEW | (e.g., "FY26 final 18% lower YoY") |
| T2 — Coverage deterioration | OK / WARN / REVIEW | (e.g., "Payout 78% — tight") |
| T3 — Credit stress (CRISIL/ICRA) | OK / WARN / REVIEW | (web search, manual verify) |
| T4 — SEBI Reg 30 disclosure | OK / WARN / REVIEW | (e.g., "Auditor resignation 2026-02-14") |
| T5 — Structural price decline | OK / WARN / REVIEW | (e.g., "Below MA200 + 22% off 52w high") |
| **Overall** | **OK / WARN / REVIEW** | (worst of the five) |

If overall WARN / REVIEW, the recommendation in section 13 cannot be a clean BUY without explicit disclosure of the risk.

If the stock has paid no dividend in the last 3 years, write "N/A — no dividend history" and skip the table.

### 12. 18-Month Scenario View (NEW — Deep Dive only; skip if no major catalyst event)

Triggered by a major news event in the last 30 days affecting the stock or sector (regulatory change, M&A, sector PLI, geopolitical exposure, earnings shock). Sourced from `indian-scenario-analyzer`.

| Scenario | Probability | 0-6 mo | 6-12 mo | 12-18 mo | Stock-specific implication |
|----------|------------:|--------|---------|----------|----------------------------|
| Base | 50% | (consensus path) | (follow-through) | (structural) | (e.g., "Continues current trajectory; modest upside to ₹X") |
| Bull | 30% | (better than expected) | (...) | (...) | (e.g., "Re-rating to ₹Y on regime tailwind") |
| Bear | 20% | (worse than expected) | (...) | (...) | (e.g., "De-rating to ₹Z on Q3 miss") |

Sources cited at the end of the section (Web links).

If no major event: "No 18-month scenario triggered; standard valuation framework applies".

### 13. Recommendation

**Rating**: Buy / Hold / Sell
**Conviction Level**: High / Medium / Low
**Target Price**: ₹XX (timeframe: X months)
**Upside/Downside**: +/-XX%

**For Buy Recommendations**:
- Entry strategy (all at once, SIP/DCA, wait for pullback)
- Position sizing suggestion
- Stop-loss consideration
- Target prices (multiple levels)

**For Hold Recommendations**:
- Conditions to upgrade to Buy
- Conditions to downgrade to Sell
- Monitoring priorities

**For Sell Recommendations**:
- Exit strategy (immediate, gradual)
- Alternative investments to consider

### 14. Position Sizing & Tracking (NEW — replaces the old "position sizing suggestion" stub)

Computed by `indian-position-sizer`. Required for every BUY / ADD recommendation; optional for HOLD / TRIM / SELL.

| Field | Value |
|-------|-------|
| Account size assumed | ₹NN,NN,NNN |
| Risk per trade | NN% (₹X risked) |
| Entry | ₹XXX |
| Stop-loss | ₹XXX (-Y%) |
| Take-profit | ₹XXX (+Y%) |
| Shares | NN |
| Position value | ₹XX,XXX |
| Position % of account | XX% |
| Sector exposure cap | XX% (within Y% limit) |
| Brokerage + STT + stamp + GST | ₹XXX (estimated round-trip) |
| Tax classification at exit | STCG / LTCG (based on planned hold horizon) |
| **Trader-memory thesis ID** | `th_<ticker>_<type>_<YYYYMMDD>_<hash>` |

Thesis registration block (copy verbatim from `thesis_ingest.py` output):

```
Registered: th_reliance_grw_20260427_a3f1
  ticker: RELIANCE
  type: growth_momentum
  status: IDEA
  state-dir: state/theses/
  next review: 2026-05-27 (30 days)
```

Track via:
```bash
python3 .claude/skills/indian-trader-memory/scripts/thesis_review.py \
  --state-dir state/theses review-due
```

If `--no-memory` was specified, skip the thesis registration block (just show sizing).

If the recommendation is HOLD / TRIM / SELL on an existing holding, do NOT register a new thesis. Instead append a `link_report` to the existing thesis (if one exists) and note the linked thesis ID here.

### 15. Conclusion
- Summarize key points (3-4 bullets)
- Reiterate recommendation
- Next review date or monitoring triggers (e.g., next quarterly results)

---

## Formatting Guidelines

**Use Tables for:**
- Financial data comparisons
- Peer comparisons
- Key statistics
- Valuation metrics
- Shareholding pattern trends

**Use Bullet Points for:**
- Lists of factors/risks
- Key highlights
- Qualitative assessments

**Use Headers to:**
- Clearly separate sections
- Make report scannable
- Enable quick navigation

**Data Presentation:**
- Always include timeframe context
- Show trends (arrows, YoY%)
- Cite sources for all data
- Use consistent formatting (₹Cr for crores, ₹L Cr for lakh crores)
- Use Indian number system (lakhs and crores, not millions and billions)

**Writing Style:**
- Be direct and concise
- Quantify when possible
- Avoid jargon unless necessary
- Support opinions with evidence
- Balance bullish and bearish perspectives

## Comparison Report Structure

For "Compare Stock A vs Stock B" requests. Each side is run through Phases A-F of the Deep Dive workflow; the report renders the results side-by-side.

### 1. Side-by-Side Overview Table
Company metrics in columns for easy comparison.

| Metric | Stock A | Stock B |
|--------|---------|---------|
| Current price (₹) | | |
| Market cap (₹Cr) | | |
| Sector | | |
| 1Y / 3Y return | | |
| P/E (TTM) | | |
| P/B | | |
| Dividend yield | | |
| ROE | | |
| Debt/Equity | | |
| Promoter holding % | | |
| FII / DII holding % | | |

### 2. Macro & Sector Context Comparison (NEW)
- Same regime / different sector? Same sector / different size? Note any structural divergence.
- Tailwind / neutral / headwind for each (from Phase B for each stock).

### 3. Relative Strengths Analysis
- Where each company excels
- Quantified advantages

### 4. Fundamental Head-to-Head
- Revenue / earnings growth (3-5y)
- Margin trend (gross / EBITDA / net)
- FCF generation
- Balance sheet strength (D/E, interest coverage, net debt / EBITDA)

### 5. Promoter and Institutional Comparison
- Promoter holding and pledging comparison
- FII / DII holding comparison
- Governance quality comparison

### 6. Valuation Comparison
- Metrics comparison table
- Which appears cheaper and why
- Sector-relative percentile (P/E and P/B)

### 7. Technical Comparison
- Relative strength analysis (vs each other and vs Nifty 50)
- Chart pattern comparison
- 20w / 50w / 200w MA structure for each

### 8. Forward Risk Comparison (NEW)
- 18-month scenario probabilities for each (if applicable)
- Dividend distress check side-by-side (if either pays a dividend)
- Backtest sanity verdict for each proposed entry rule

### 9. Position Sizing — Allocation if Both Are Buys (NEW)
- Suggested ₹ allocation per stock if user wants exposure to both
- Sector-cap considerations (if same sector)
- Combined risk %

### 10. Recommendation
- Which to buy / prefer and why (commit to a winner; don't equivocate)
- If neither: explain why and what would change the call
- Portfolio allocation suggestion (e.g., "70% A / 30% B" or "100% A; skip B")
- Risk-adjusted return assessment
