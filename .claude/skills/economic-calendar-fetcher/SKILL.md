---
name: economic-calendar-fetcher
description: "Fetch upcoming Indian economic events and data releases using FMP API. Retrieve scheduled RBI MPC decisions, CPI/WPI inflation data, GDP releases, IIP, PMI, trade balance, and other market-moving Indian economic indicators for specified date ranges (default: next 7 days). The script outputs raw JSON or text filtered to India (country code IN); the assistant assesses impact and generates the Markdown report. When FMP data is unavailable, the assistant falls back to web search for Indian economic calendar data."
---

# Economic Calendar Fetcher (India)

## Overview

Retrieve upcoming Indian economic events and data releases from the Financial Modeling Prep (FMP) Economic Calendar API. This skill fetches scheduled economic indicators including RBI Monetary Policy Committee (MPC) decisions, inflation data (CPI/WPI), GDP releases, Index of Industrial Production (IIP), PMI surveys, trade balance, and other market-moving events that impact Indian financial markets (Nifty 50, Sensex, INR).

The skill uses a Python script to query the FMP API and returns raw JSON or text output filtered to Indian events. The assistant then filters events further, assesses market impact on Indian markets, and generates a chronological Markdown report. No files are generated automatically.

When FMP does not return India-specific events (free tier covers primarily US data), the assistant uses web search to gather Indian economic calendar data from free public sources.

**Key Capabilities:**
- Fetch Indian economic events for specified date ranges (max 90 days)
- Filter by country (default: India), impact level, or event type
- Present filtered results as structured Markdown reports with impact analysis (assistant-generated)
- Default to next 7 days for quick Indian market outlook
- Web search fallback for Indian data when FMP doesn't return India events

**Data Source:**
- FMP Economic Calendar API: `https://financialmodelingprep.com/api/v3/economic_calendar`
  - Free tier: ~250 requests/day, primarily US coverage
  - Ultimate/Global tier: All countries including India (country code: `IN`, currency: `INR`)
- Event types: RBI MPC decisions, CPI, WPI, GDP, IIP, PMI, trade balance, fiscal deficit, forex reserves

## When to Use This Skill

Use this skill when the user requests:

1. **Indian Economic Calendar Queries:**
   - "What Indian economic events are coming up this week?"
   - "Show me the Indian economic calendar for the next two weeks"
   - "When is the next RBI MPC meeting?"
   - "What major Indian economic data is being released next month?"

2. **Market Event Planning (India):**
   - "What should I watch for in the Indian markets this week?"
   - "Are there any high-impact Indian economic releases coming?"
   - "When is the next India CPI release / GDP report / WPI data?"

3. **Specific Date Range Requests:**
   - "Get Indian economic events from January 1 to January 31"
   - "What's on the Indian economic calendar for Q1 2026?"

4. **India-Specific Queries:**
   - "Show me RBI policy announcements scheduled this quarter"
   - "When is India releasing CPI inflation data?"
   - "What PMI data releases are coming for India?"

**DO NOT use this skill for:**
- Past economic events (use market-news-analyst for historical analysis)
- Corporate earnings calendars (this skill excludes earnings)
- Real-time market data or live quotes
- Technical analysis or chart interpretation

## Prerequisites

- **FMP API Key** (required): Sign up at https://financialmodelingprep.com for a free key (250 requests/day). India coverage requires Ultimate/Global plan; free tier returns primarily US events. Set via `FMP_API_KEY` environment variable or pass `--api-key` to the script.
- **Python 3.10+**: Required to run `skills/economic-calendar-fetcher/scripts/get_economic_calendar.py`.
- **No third-party packages**: The script uses only the Python standard library.

## Workflow

Follow these steps to fetch and analyze the Indian economic calendar:

### Step 1: Obtain FMP API Key

**Check for API key availability (in priority order):**

1. **Recommended:** Check if `FMP_API_KEY` environment variable is set — this keeps the key out of session logs
2. **Acceptable:** Use `--api-key` CLI argument for one-off runs
3. **Not recommended:** Asking the user to paste the key into chat — session logs may retain it
4. If user doesn't have an API key, provide instructions:
   - Visit https://financialmodelingprep.com
   - Sign up for free account (250 requests/day limit)
   - Navigate to API dashboard to obtain key
   - Note: Free tier covers primarily US data; for India events, Ultimate/Global plan is needed

**Example user interaction:**
```
User: "Show me Indian economic events for next week"
Assistant: "I'll fetch the Indian economic calendar using FMP. I'll use the FMP_API_KEY environment variable if it's set. If no India events are returned, I'll use web search to gather the data from public sources."
```

### Step 2: Determine Date Range

**Set appropriate date range based on user request:**

**Default (no specific dates):** Today + 7 days
**User specifies period:** Use exact dates (validate format: YYYY-MM-DD)
**Maximum range:** 90 days (FMP API limitation)

**Examples:**
- "Next week" → Today to +7 days
- "Next two weeks" → Today to +14 days
- "January 2026" → 2026-01-01 to 2026-01-31
- "Q1 2026" → 2026-01-01 to 2026-03-31

**Validate date range:**
- Ensure start date ≤ end date
- Ensure range ≤ 90 days
- Warn if querying past dates

### Step 3: Execute API Fetch Script

**Run the get_economic_calendar.py script with appropriate parameters:**

**Basic usage (India events, default 7 days):**
```bash
python3 skills/economic-calendar-fetcher/scripts/get_economic_calendar.py --api-key YOUR_KEY
```

**With specific date range:**
```bash
python3 skills/economic-calendar-fetcher/scripts/get_economic_calendar.py \
  --from 2026-01-01 \
  --to 2026-01-31 \
  --api-key YOUR_KEY \
  --format json
```

**Using environment variable (no --api-key needed):**
```bash
export FMP_API_KEY=your_key_here
python3 skills/economic-calendar-fetcher/scripts/get_economic_calendar.py \
  --from 2026-01-01 \
  --to 2026-01-07
```

**Fetching all countries (not just India):**
```bash
python3 skills/economic-calendar-fetcher/scripts/get_economic_calendar.py \
  --country all \
  --api-key YOUR_KEY
```

**Script parameters:**
- `--from`: Start date (YYYY-MM-DD) - default: today
- `--to`: End date (YYYY-MM-DD) - default: today + 7 days
- `--api-key`: FMP API key (optional if FMP_API_KEY env var set)
- `--country`: Country filter (default: `IN` for India; use `all` for no filter)
- `--format`: Output format (json or text) - default: json
- `--output`: Output file path (optional, default: stdout)

**Handle errors:**
- Invalid API key → Ask user to verify key
- Rate limit exceeded (429) → Suggest waiting or upgrading FMP tier
- Network errors → Check your connection and re-run the script
- Invalid date format → Provide correct format example
- No India events returned → Use web search fallback (see Step 3b)

### Step 3b: Web Search Fallback (When FMP Returns No India Events)

If the FMP API returns no events with `country: "IN"` (common on free tier), use web search to gather Indian economic calendar data from these free public sources:

**Search queries to use:**
- `"India economic calendar [month] [year]"` (e.g., "India economic calendar March 2026")
- `"RBI MPC meeting date [year]"` for monetary policy schedule
- `"India CPI release date [month] [year]"` for inflation data dates
- `"India GDP release date [quarter] [year]"` for growth data

**Reliable free sources to search:**
- **Moneycontrol** (moneycontrol.com/economic-calendar) — Comprehensive Indian economic calendar
- **RBI Website** (rbi.org.in) — Official RBI MPC schedule and policy announcements
- **NSE India** (nseindia.com) — Market holidays and event calendar
- **Economic Times Markets** (economictimes.indiatimes.com/markets) — Indian economic data releases
- **Investing.com India** (in.investing.com/economic-calendar) — Filterable by India
- **TradingView India** (in.tradingview.com/economic-calendar) — Filterable economic calendar

**When using web search fallback:**
1. Search for the specific date range the user requested
2. Extract event name, date/time, previous value, estimate, and impact level
3. Format the results in the same structure as FMP output (see Step 4)
4. Note in the report that data was gathered via web search, not API

### Step 4: Parse and Filter Events

**Process the JSON response from the script:**

1. **Parse event data:** Extract all events (already filtered to India by default)
2. **Apply user filters if specified:**
   - Impact level: "High", "Medium", "Low"
   - Event type: RBI MPC, CPI, WPI, GDP, IIP, PMI, Trade Balance, etc.
   - Currency: INR (default)

**Filter examples:**
- "Show only high-impact events" → Filter impact == "High"
- "RBI decisions only" → Search event name for "Repo Rate", "RBI", "MPC", "Monetary Policy"
- "Inflation data" → Search event name for "CPI", "WPI", "Inflation"
- "Growth indicators" → Search event name for "GDP", "IIP", "Industrial Production"

**Event data structure (FMP format):**
```json
{
  "date": "2026-02-07 04:00:00",
  "country": "IN",
  "event": "RBI Interest Rate Decision",
  "currency": "INR",
  "previous": 6.5,
  "estimate": 6.25,
  "actual": null,
  "change": null,
  "impact": "High",
  "changePercentage": null
}
```

### Step 5: Assess Market Impact

**Evaluate the market significance of each event for Indian markets:**

**Impact Level Classification:**
- **High Impact:** Major market-moving events for India
  - RBI MPC rate decisions (repo rate, reverse repo, CRR, SLR)
  - India CPI (Consumer Price Index) inflation data
  - India GDP growth rate (quarterly/annual)
  - Trade balance / current account deficit
  - Union Budget / interim budget announcements
  - Nifty/Sensex typically show 0.5-2%+ intraday volatility

- **Medium Impact:** Significant but less volatile
  - WPI (Wholesale Price Index) inflation
  - IIP (Index of Industrial Production)
  - PMI Manufacturing and PMI Services (Nikkei/S&P Global India)
  - Fiscal deficit data
  - Infrastructure output
  - Auto sales data (monthly)

- **Low Impact:** Minor indicators
  - Foreign exchange reserves (weekly)
  - Bank credit growth
  - Money supply (M3) data
  - Minor auction results

**India-Specific Context Factors:**

1. **RBI Inflation Targeting:**
   - RBI targets CPI inflation within 2-6% band (4% ± 2%)
   - CPI above 6% → hawkish pressure, negative for equities
   - CPI below 4% → dovish room, positive for rate-sensitive sectors (banks, real estate, auto)

2. **Monsoon and Food Inflation:**
   - Monsoon progress impacts food inflation expectations
   - Poor monsoon → higher food CPI → hawkish RBI stance
   - Agricultural output data more important in India than most markets

3. **FII/DII Flow Sensitivity:**
   - Global events (US Fed, ECB) indirectly impact Indian markets through FII flows
   - Rupee weakness from FII outflows can trigger RBI intervention
   - DII flows (mutual funds) can offset FII selling

4. **Government Policy Events:**
   - Union Budget (February), Economic Survey
   - GST collection data (monthly)
   - PLI scheme announcements, disinvestment plans
   - These are not always in economic calendars but affect markets significantly

5. **Surprise Potential:**
   - Compare estimate vs. previous reading
   - RBI rate decisions outside consensus → large moves
   - CPI surprise above 6% or below 4% → outsized reaction

6. **Event Clustering:**
   - RBI MPC + CPI same week = amplified volatility
   - Global central bank decisions (Fed, ECB) in same week as RBI = compounded impact

### Step 6: Generate Output Report

> **Responsibility:** The script outputs raw JSON or text. This step is performed by the assistant using the script's output. No Markdown files are generated automatically; results are displayed in chat and can be saved to `reports/` on request.

**Create structured markdown report with the following sections:**

**Report Header:**
```markdown
# Indian Economic Calendar
**Period:** [Start Date] to [End Date]
**Report Generated:** [Timestamp]
**Total Events:** [Count]
**High Impact Events:** [Count]
**Country:** India (INR)
**Data Source:** [FMP API / Web Search]
```

**Event Listing (Chronological):**

For each event, provide:

```markdown
## [Date] - [Day of Week]

### [Event Name] ([Impact Level])
- **Country:** IN (INR)
- **Time:** [HH:MM UTC] ([HH:MM IST])
- **Previous:** [Value]
- **Estimate:** [Consensus Forecast]
- **Impact Assessment:** [Your analysis]

**Market Implications:**
[2-3 sentences on why this matters for Indian markets, what Nifty/Sensex/bond markets watch for, typical reaction patterns]

---
```

**Example Event Entry:**

```markdown
## 2026-02-07 - Saturday

### RBI Repo Rate Decision (High Impact)
- **Country:** IN (INR)
- **Time:** 04:00 UTC (9:30 AM IST)
- **Previous:** 6.50%
- **Estimate:** 6.25%
- **Impact Assessment:** Very High - Key monetary policy decision affecting all rate-sensitive sectors

**Market Implications:**
A 25 bps rate cut to 6.25% (as expected) would be positive for banking, real estate, and auto sectors on Nifty/Sensex. An unexpected hold at 6.50% could trigger selling in rate-sensitive stocks and strengthen INR. Bond yields likely to decline on a cut, boosting debt fund NAVs.

---
```

**Summary Section:**

Add analytical summary at the end:

```markdown
## Key Takeaways

**Highest Impact Days:**
- [Date]: [Events] - [Combined impact rationale]
- [Date]: [Events] - [Combined impact rationale]

**RBI / Monetary Policy Activity:**
- [Summary of any scheduled RBI MPC meetings, policy announcements, or RBI governor speeches]

**Major Data Releases:**
- Inflation: [CPI, WPI release dates]
- Growth: [GDP, IIP dates]
- Trade: [Trade balance, current account dates]
- Fiscal: [GST collections, fiscal deficit dates]

**Market Positioning Considerations:**
[2-3 bullets on how Indian market participants might position around these events — Nifty options activity, FII/DII flow expectations, sector rotation]

**Risk Events:**
[Highlight any particularly high-uncertainty or surprise-potential events for Indian markets]
```

**Filtering Notes:**

If user requested specific filters, note at top:
```markdown
**Filters Applied:**
- Impact Level: High only
- Country: India (IN)
- Events shown: [X] of [Y] total events in date range
```

**Output:**
- Results are displayed in chat. No files are generated automatically.
- To save **raw JSON/text data**: use `--output reports/economic_calendar_[START]_to_[END].json` when running the script.
- To save the **Markdown report**: ask the assistant to write it to `reports/` after generating it in chat.

### Step 7: Email Report to Recipients

After saving the report to `reports/`, email it to configured recipients:

```bash
python3 scripts/send_report_email.py reports/<report_filename>.md
```

Skip this step silently if `email_config.json` has no recipients configured or the script exits non-zero.

## Assistant-Generated Report Format

**Markdown structure requirements:**

1. **Chronological ordering:** Events sorted by date and time (earliest first)
2. **Impact level indicators:** Use (High Impact), (Medium Impact), (Low Impact) labels
3. **Time zone clarity:** Always specify UTC with IST conversion (IST = UTC + 5:30). India does not observe daylight saving time.
4. **Data completeness:** Include all available fields (previous, estimate, actual if past)
5. **Null handling:** Display "N/A" or "No estimate" for null values
6. **Impact assessment:** Every high/medium impact event must have market implications analysis for Indian markets
7. **Source attribution:** Note whether data came from FMP API or web search fallback

**Table format option (for dense listings):**

```markdown
| Date/Time (IST) | Event | Impact | Previous | Estimate | Assessment |
|-----------------|-------|--------|----------|----------|------------|
| 02-07 09:30 | RBI Repo Rate | High | 6.50% | 6.25% | Key rate decision for markets |
| 02-12 17:30 | CPI YoY | High | 5.22% | 5.10% | Inflation within RBI target |
```

**Language:** All reports in English

## Resources

**Python Script:**
- `skills/economic-calendar-fetcher/scripts/get_economic_calendar.py`: Main API fetch script with CLI interface

**Reference Documentation:**
- `references/fmp_api_documentation.md`: Complete FMP Economic Calendar API reference
  - Authentication and API key management
  - Request parameters and date formats
  - Response field definitions
  - India-specific coverage details
  - Rate limits and error handling
  - Best practices for caching and efficiency
  - Free web sources for Indian economic data

**API Details:**
- Endpoint: `https://financialmodelingprep.com/api/v3/economic_calendar`
- Authentication: API key required (free tier: 250 requests/day; Ultimate/Global for India data)
- Max date range: 90 days per request
- Response format: JSON array of event objects
- Rate limits: 5 requests/second (free tier)

**Indian Economic Event Coverage:**
- **Monetary Policy:** RBI MPC decisions (repo rate, reverse repo, CRR, SLR), RBI governor speeches
- **Inflation:** CPI (Consumer Price Index), WPI (Wholesale Price Index)
- **Growth:** GDP (quarterly/annual), IIP (Index of Industrial Production)
- **External Sector:** Trade balance, current account deficit, FDI inflows, forex reserves
- **Manufacturing/Services:** PMI Manufacturing, PMI Services (S&P Global India)
- **Fiscal:** GST collections, fiscal deficit, government borrowing
- **Other:** Auto sales, infrastructure output, bank credit growth, money supply (M3)

**Free Web Sources for Indian Data (Fallback):**
- Moneycontrol: moneycontrol.com/economic-calendar
- RBI: rbi.org.in (official MPC schedule)
- NSE India: nseindia.com
- Economic Times: economictimes.indiatimes.com/markets
- Investing.com India: in.investing.com/economic-calendar
- TradingView India: in.tradingview.com/economic-calendar

**Usage Tips:**
1. Cache results to minimize API calls (events rarely change once scheduled)
2. Query 7-30 day ranges for optimal request efficiency
3. Don't query >6 months in future (sparse data, speculative dates)
4. Refresh cache daily for upcoming week to catch time changes
5. Use smaller ranges (1-7 days) for real-time event monitoring
6. RBI MPC meetings are typically scheduled bi-monthly — check RBI website for annual calendar
7. If FMP returns 0 India events, use web search fallback before telling the user no data is available

**Error Handling:**
- API key errors: Clear user guidance for obtaining free key
- Rate limits (429): Suggest waiting or upgrading FMP tier; re-run the script after the wait
- Network failures: Check connection and re-run; no automatic retry or cache in the script
- Invalid dates: Validation with helpful error messages
- No India data returned: Use web search fallback (Step 3b) to gather data from Moneycontrol, RBI, etc.
