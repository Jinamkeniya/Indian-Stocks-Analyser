---
name: earnings-calendar
description: This skill retrieves upcoming quarterly results announcements for Indian stocks (NSE/BSE) using the india-corp-actions package and NSE India APIs. Use this when the user requests earnings calendar data, wants to know which Indian companies are reporting quarterly results in the upcoming week, or needs a weekly results review. The skill focuses on mid-cap and above companies (over ₹5,000 Cr market cap) that have significant market impact, organizing the data by date in a clean markdown table format. Supports multiple environments (CLI, Desktop, Web) with free primary data (no API key needed) and optional FMP API enrichment for market cap and sector data.
---

# Indian Earnings Calendar

## Overview

This skill retrieves upcoming quarterly results announcements for Indian stocks listed on NSE and BSE. It uses the `india-corp-actions` Python package (free, no API key needed) as the primary data source and optionally enriches with FMP API for market cap and sector information. The skill generates organized markdown reports showing which Indian companies are announcing quarterly results over the next week, grouped by date and sorted by market cap.

**Key Features**:
- Uses NSE India / india-corp-actions package as primary source (free, no API key)
- Optional FMP API enrichment for market cap and sector data
- Covers all NSE/BSE listed companies
- Filters by market cap (>₹5,000 Cr) to focus on mid-cap+ companies
- Indian market context (INR, IST, fiscal year Apr-Mar)
- Multi-environment support (CLI, Desktop, Web)
- Organized by date and market cap

## Prerequisites

### Primary: india-corp-actions Package (No API Key Needed)

```bash
pip install india-corp-actions
```

This package wraps official NSE/BSE APIs and provides corporate actions data including quarterly results dates. **No API key required.**

### Optional: FMP API Key (for Market Cap & Sector Enrichment)

The FMP API provides market cap, sector, and industry data for Indian stocks. This is optional but recommended for richer reports.

**Get Free API Key**:
1. Visit: https://site.financialmodelingprep.com/developer/docs
2. Sign up for free account
3. Receive API key immediately
4. Free tier: 250 API calls/day

**API Key Setup by Environment**:

**Claude Code (CLI)**:
```bash
export FMP_API_KEY="your-api-key-here"
```

**Claude Desktop**:
Set environment variable in system or configure MCP server.

**Claude Web**:
API key will be requested during skill execution (stored only for current session).

## Core Workflow

### Step 1: Get Current Date and Calculate Target Week

**CRITICAL**: Always start by obtaining the accurate current date.

Retrieve the current date and time:
- Use system date/time to get today's date
- Note: "Today's date" is provided in the environment (<env> tag)
- Calculate the target week: Next 7 days from current date

**Date Range Calculation**:
```
Current Date: [e.g., March 23, 2026]
Target Week Start: [Current Date + 1 day, e.g., March 24, 2026]
Target Week End: [Current Date + 7 days, e.g., March 30, 2026]
```

**Why This Matters**:
- Quarterly results calendars are time-sensitive
- "Next week" must be calculated from the actual current date
- Provides accurate date range for API request

**Format dates in YYYY-MM-DD** for API compatibility.

### Step 2: Load API Guide

Before retrieving data, load the comprehensive API guide:

```
Read: references/fmp_api_guide.md
```

This guide contains:
- india-corp-actions package usage
- NSE direct API endpoint structure
- FMP API Indian stock enrichment strategy
- Indian market context (fiscal year, market hours)
- Error handling strategies

### Step 3: API Key Detection and Configuration

#### 3.1 Install Primary Package

Ensure india-corp-actions is installed:
```bash
pip install india-corp-actions
```

#### 3.2 Check FMP API Key (Optional Enrichment)

```bash
if [ ! -z "$FMP_API_KEY" ]; then
  echo "✓ FMP API key found — market cap enrichment enabled"
  API_KEY=$FMP_API_KEY
fi
```

If no FMP API key: The skill works without it — results dates will be fetched but without market cap/sector enrichment.

#### 3.3 Prompt User for FMP API Key (Desktop/Web)

If environment variable not found and enrichment is desired:

**Question Configuration**:
```
Question: "This skill can optionally use an FMP API key for market cap and sector data. The primary data (results dates) requires no API key. Would you like to add FMP enrichment?"
Header: "API Key (Optional)"
Options:
  1. "Yes, I'll provide my FMP API key" → Proceed to key input
  2. "No, continue without enrichment" → Proceed with basic data
  3. "Get free FMP key" → Show instructions
```

### Step 4: Retrieve Indian Earnings Data

Use the Python script to fetch earnings data from NSE/BSE.

**Script Location**:
```
scripts/fetch_earnings_india.py
```

**Execution**:

**Option A: Without FMP Enrichment (No API Key Needed)**:
```bash
python scripts/fetch_earnings_india.py 2026-03-24 2026-03-30
```

**Option B: With FMP Enrichment**:
```bash
python scripts/fetch_earnings_india.py 2026-03-24 2026-03-30 "${FMP_API_KEY}"
```

**Script Workflow** (automatic):
1. Fetches board meetings / upcoming results from india-corp-actions (primary)
2. Falls back to NSE direct API if package unavailable
3. Optionally fetches Indian earnings from FMP API (.NS/.BO suffix)
4. Enriches with FMP company profiles (market cap, sector) if API key available
5. Deduplicates by symbol
6. Filters by market cap (≥₹5,000 Cr) when market cap data is available
7. Sorts by date → market cap (descending)
8. Outputs JSON to stdout

**Expected Output Format** (JSON):
```json
[
  {
    "symbol": "RELIANCE",
    "companyName": "Reliance Industries Limited",
    "date": "2026-03-25",
    "marketCap": 252000000000,
    "marketCapFormatted": "₹2.1L Cr",
    "sector": "Energy",
    "industry": "Oil & Gas Refining & Marketing",
    "purpose": "To consider and approve the financial results for Q4 FY26",
    "exchange": "NSE",
    "source": "NSE"
  }
]
```

**Save to file**:
```bash
python scripts/fetch_earnings_india.py 2026-03-24 2026-03-30 > earnings_data.json
```

**Error Handling**:

If script returns errors:
- **ImportError**: india-corp-actions not installed → `pip install india-corp-actions`
- **NSE Session Error**: NSE anti-bot protection → Retry after a moment
- **FMP 401**: Invalid FMP API key → Verify key
- **Empty Result**: No results in date range → Expand range or check results season

### Step 5: Process and Organize Data

Once earnings data is retrieved (JSON format), process and organize it:

#### 5.1 Parse JSON Data

```python
import json
earnings_data = json.loads(earnings_json_string)
```

#### 5.2 Verify Data Structure

Confirm data includes required fields:
- ✓ symbol
- ✓ companyName
- ✓ date
- ✓ purpose (board meeting purpose / results type)
- ✓ marketCap (if FMP enrichment available)
- ✓ sector (if FMP enrichment available)

#### 5.3 Group by Date

Group all results announcements by date:
- Monday, [Full Date]
- Tuesday, [Full Date]
- ...through to Sunday

Note: Indian market trades Monday-Friday. Saturday/Sunday entries are rare but possible for board meetings.

#### 5.4 Within Each Date

Companies sorted by market cap descending:
- Large-cap (>₹20,000 Cr) first
- Mid-cap (₹5,000-20,000 Cr) second
- Others (if market cap unavailable) last

#### 5.5 Calculate Summary Statistics

Compute:
- **Total Companies**: Count of all companies in dataset
- **Large Cap Count**: Count where marketCap ≥ ₹20,000 Cr
- **Mid Cap Count**: Remainder
- **Peak Day**: Day with most results announcements
- **Sector Distribution**: Count by sector
- **Highest Market Cap Companies**: Top 5 companies by market cap

### Step 6: Generate Markdown Report

Use the report generation script:

**Script Location**:
```
scripts/generate_report.py
```

**Execution**:

**Option A: Output to stdout**:
```bash
python scripts/generate_report.py earnings_data.json
```

**Option B: Save to file**:
```bash
python scripts/generate_report.py earnings_data.json earnings_calendar_2026-03-23.md
```

**Report Structure**:

```markdown
# Upcoming Indian Earnings Calendar - Week of [START_DATE] to [END_DATE]

**Report Generated**: [Current Date]
**Data Source**: NSE India / india-corp-actions + FMP API
**Market**: NSE / BSE (Indian Stock Market)
**Coverage Period**: Next 7 days
**Total Companies**: [COUNT]

---

## Executive Summary

- **Total Companies Reporting**: [TOTAL_COUNT]
- **Large Cap (>₹20,000 Cr)**: [LARGE_CAP_COUNT]
- **Mid Cap (₹5,000-20,000 Cr)**: [MID_CAP_COUNT]
- **Peak Day**: [DAY_WITH_MOST_RESULTS]

---

## [Day Name], [Full Date]

| Ticker | Company | Market Cap | Sector | Purpose |
|--------|---------|------------|--------|---------|
| [TICKER] | [COMPANY] | [MCAP] | [SECTOR] | [PURPOSE] |

---

[Repeat for each day of week]

---

## Key Observations

### Highest Market Cap Companies This Week
1. [COMPANY] ([TICKER]) - [MCAP] - [DATE]

### Sector Distribution
- **Financial Services**: [COUNT] companies
- **Information Technology**: [COUNT] companies

### Trading Considerations
- **Peak Day**: [DAY] with [COUNT] quarterly results
- **Market Hours**: NSE/BSE 9:15 AM - 3:30 PM IST
- **Results Timing**: Most results announced after market hours

---

## Indian Market Timing Reference

- **Board Meeting Results**: Post 3:30 PM IST typically
- **Pre-Open Session**: 9:00 - 9:15 AM IST
- **Regular Trading**: 9:15 AM - 3:30 PM IST

---

## Data Notes

- Market Cap in ₹ Cr (1 Cr = 10 Million INR)
- Fiscal Year: April - March
- Data Sources: NSE India + FMP API

---
```

### Step 7: Quality Assurance

Before finalizing the report, verify:

**Data Quality Checks**:
1. ✓ All dates fall within the target week (next 7 days)
2. ✓ Companies are sorted by market cap within each date
3. ✓ Summary statistics are accurate
4. ✓ Report generation date is clearly stated
5. ✓ Indian market context is present (INR, IST, NSE/BSE)

**Completeness Checks**:
1. ✓ All trading days of the target week are included
2. ✓ Major Nifty 50 / Nifty Next 50 companies are not missing
3. ✓ Sector information is included where available
4. ✓ Market timing reference section is present

**Format Checks**:
1. ✓ Markdown tables are properly formatted
2. ✓ Market caps use ₹ Cr notation consistently
3. ✓ No placeholder text remains

### Step 8: Save and Deliver Report

**Filename Convention**:
```
earnings_calendar_[YYYY-MM-DD].md
```

Example: `earnings_calendar_2026-03-23.md`

**Example Summary**:
```
✓ Indian earnings calendar report generated: earnings_calendar_2026-03-23.md

Summary for week of March 24-30, 2026:
- 35 companies reporting quarterly results
- 18 large-cap, 17 mid-cap
- Peak day: Wednesday (12 companies)
- Notable: Reliance Industries (Wed), TCS (Thu), HDFC Bank (Fri)

Top 5 by market cap:
1. Reliance Industries (RELIANCE) - ₹2.1L Cr (Wed)
2. TCS (TCS) - ₹1.5L Cr (Thu)
3. HDFC Bank (HDFCBANK) - ₹1.2L Cr (Fri)
4. Infosys (INFY) - ₹75,000 Cr (Wed)
5. ICICI Bank (ICICIBANK) - ₹70,000 Cr (Thu)
```

## Fallback Mode (Step 8 Alternative): Manual Data Entry

If all API access is unavailable:

**Provide Instructions for Manual Entry**:

```
Since automated data sources are not available, you can manually gather results data:

1. Visit NSE Corporate Filings: https://www.nseindia.com/companies-listing/corporate-filings-board-meetings
2. Or Moneycontrol Calendar: https://www.moneycontrol.com/markets/earnings/results-calendar
3. Or Trendlyne: https://trendlyne.com/research/latest-results/

Please provide the following information for each company:
- NSE ticker symbol
- Company name
- Board meeting / results date
- Purpose (Q1/Q2/Q3/Q4 results)
- Sector (if known)

I will format this into the standard Indian earnings calendar report.
```

## Use Cases and Examples

### Use Case 1: Weekly Review (Primary Use Case)

**User Request**: "Get next week's Indian earnings calendar"

**Workflow**:
1. Get current date (e.g., March 23, 2026)
2. Calculate target week (March 24-30, 2026)
3. Load API guide
4. Install/verify india-corp-actions
5. Fetch earnings data:
   ```bash
   python scripts/fetch_earnings_india.py 2026-03-24 2026-03-30 > earnings_data.json
   ```
6. Generate markdown report:
   ```bash
   python scripts/generate_report.py earnings_data.json earnings_calendar_2026-03-23.md
   ```
7. Notify user with summary

**Complete One-Liner**:
```bash
python scripts/fetch_earnings_india.py 2026-03-24 2026-03-30 > earnings_data.json && \
python scripts/generate_report.py earnings_data.json earnings_calendar_2026-03-23.md
```

### Use Case 2: Results Season Overview

**User Request**: "Which Nifty 50 companies are reporting this week?"

**Workflow**:
1. Fetch full week data
2. Generate report
3. Highlight Nifty 50 companies in the verbal summary
4. Cross-reference with known Nifty 50 constituents

### Use Case 3: Sector-Specific

**User Request**: "What banking and finance companies have results next week?"

**Workflow**:
1. Fetch full earnings data
2. Filter by sector = "Financial Services" or "Banking"
3. Generate report focused on banking sector

### Use Case 4: Specific Day

**User Request**: "What results are coming out on Wednesday?"

**Workflow**:
1. Fetch full week data
2. Generate full report but highlight Wednesday section
3. Provide verbal summary of Wednesday's results

## Troubleshooting

### Problem: india-corp-actions not installed

**Solution**:
```bash
pip install india-corp-actions
```

### Problem: NSE session/cookie issues

**Solutions**:
- NSE has anti-bot protection; the script handles session warming
- Retry after a few seconds
- If persistent, NSE may be under maintenance

### Problem: No results found

**Solutions**:
- Verify date range is during results season (Jul-Aug, Oct-Nov, Jan-Feb, Apr-May)
- Board meeting dates may not be announced yet (typically 7-14 days before)
- Try wider date range (14 days instead of 7)
- Check NSE website directly for verification

### Problem: FMP returns no Indian stocks

**Solutions**:
- FMP covers major Indian stocks; smaller companies may be missing
- Verify FMP API key is valid
- Indian stocks use `.NS` (NSE) or `.BO` (BSE) suffix on FMP
- FMP enrichment is optional; core data comes from NSE

### Problem: Market cap data missing

**Solutions**:
- Occurs when FMP API key not provided or company not on FMP
- Report will show "N/A" for market cap
- Companies still appear in report sorted by name
- Add FMP API key for enrichment: `export FMP_API_KEY="your-key"`

## Best Practices

### Do's
✓ Always get current date first before any data retrieval
✓ Use india-corp-actions as primary source (free, reliable)
✓ Add FMP API key for richer reports with market cap data
✓ Sort by market cap to prioritize high-impact companies
✓ Group by date for logical organization
✓ Include Indian market context (IST timing, fiscal quarters)
✓ Credit data sources in report footer
✓ Verify critical dates through NSE/BSE corporate filings

### Don'ts
✗ Don't assume "next week" without calculating from current date
✗ Don't mix INR and USD units without conversion
✗ Don't exclude companies just because FMP profile is missing
✗ Don't forget Indian fiscal year is April-March
✗ Don't use US market timing (ET) for Indian stocks
✗ Don't include results from past dates
✗ Don't commit API keys to version control

## Security Notes

### API Key Security (FMP — Optional)

1. ✓ Use free tier API keys for testing
2. ✓ Set API key as environment variable for CLI
3. ✓ Keys provided in chat are session-only
4. ✗ Never commit API keys to Git repositories

**Best Practice for CLI**:
```bash
# Add to ~/.zshrc or ~/.bashrc
export FMP_API_KEY="your-key-here"
```

**Note**: The primary data source (india-corp-actions) requires no API key at all.

## Resources

**Primary Data Sources**:
- NSE India: https://www.nseindia.com/
- BSE India: https://www.bseindia.com/
- india-corp-actions (PyPI): https://pypi.org/project/india-corp-actions/

**Enrichment**:
- FMP API: https://site.financialmodelingprep.com/developer/docs
- Get FMP API Key: https://site.financialmodelingprep.com/developer/docs

**Supplementary Sources** (for verification):
- NSE Board Meetings: https://www.nseindia.com/companies-listing/corporate-filings-board-meetings
- Moneycontrol Calendar: https://www.moneycontrol.com/markets/earnings/results-calendar
- Trendlyne Results: https://trendlyne.com/research/latest-results/
- Tickertape Calendar: https://www.tickertape.in/screener

**Skill Resources**:
- API Guide: `references/fmp_api_guide.md`
- Fetch Script: `scripts/fetch_earnings_india.py`
- Report Generator: `scripts/generate_report.py`
- Report Template: `assets/earnings_report_template.md`

---

## Post-Report Email Delivery

After saving the earnings calendar report to `reports/`, email it to configured recipients:

```bash
python3 scripts/send_report_email.py reports/<report_filename>.md
```

Skip this step silently if `email_config.json` has no recipients configured or the script exits non-zero.

---

## Summary

This skill provides a reliable approach to generating weekly earnings calendars for Indian stocks (NSE/BSE). By using the `india-corp-actions` package as the primary free data source and optionally enriching with FMP API for market cap data, it ensures comprehensive coverage of Indian quarterly results announcements. The skill is designed for the Indian market context with INR notation, IST timing, and April-March fiscal year awareness.

**Key Workflow**: Date Calculation → Package/API Setup → Data Retrieval (NSE) → FMP Enrichment (Optional) → Processing → Report Generation → QA → Delivery

**Output**: Clean, organized markdown report with quarterly results grouped by date and market cap, including summary statistics and trading considerations for Indian market participants.
