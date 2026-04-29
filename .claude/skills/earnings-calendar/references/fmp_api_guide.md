# Indian Earnings Calendar API Guide

This reference provides guidance on using multiple data sources to retrieve upcoming quarterly results announcements for Indian stocks listed on NSE and BSE.

## Data Sources Overview

### Primary: india-corp-actions (Python Package)

A free, open-source Python package that wraps NSE and BSE official APIs to provide corporate actions data including quarterly results schedules.

- **Package**: `pip install india-corp-actions`
- **Cost**: Free (no API key required)
- **Source**: NSE India and BSE India official APIs
- **Coverage**: All NSE/BSE listed companies

### Secondary: NSE India Direct API

Direct access to NSE India's board meetings API for upcoming quarterly results.

- **Base URL**: `https://www.nseindia.com/api/`
- **Cost**: Free (no API key required)
- **Note**: Requires session management (cookies from homepage)

### Enrichment: FMP API (Financial Modeling Prep)

Used optionally for market cap, sector, and industry data enrichment of Indian stocks.

- **Base URL**: `https://financialmodelingprep.com/api/v3`
- **Cost**: Free tier (250 calls/day)
- **Indian Stocks**: Available via `.NS` (NSE) and `.BO` (BSE) suffixes
- **Official Documentation**: https://site.financialmodelingprep.com/developer/docs

---

## india-corp-actions Package

### Installation

```bash
pip install india-corp-actions
```

### Dependencies
- Python >=3.8
- requests >=2.28.0
- pandas >=1.5.0
- beautifulsoup4 >=4.11.0

### Usage: Upcoming Quarterly Results

```python
from india_corp_actions import IndiaCorpActions

client = IndiaCorpActions()

# Get upcoming board meetings (includes quarterly results)
df = client.get_board_meetings()
print(df)

# Get upcoming quarterly results specifically
df = client.get_upcoming_results()
print(df)
```

### Available Methods

| Method | Description |
|--------|-------------|
| `get_board_meetings()` | Board meeting schedule including results dates |
| `get_upcoming_results()` | Quarterly result dates (NSE) |
| `get_actions_df(...)` | All corporate actions → DataFrame |
| `get_dividends()` | Upcoming dividends |
| `get_bonus()` | Upcoming bonus issues |
| `get_splits()` | Upcoming stock splits |
| `get_announcements(symbol)` | Latest announcements (NSE) |

### Output DataFrame Columns

| Column | Description |
|--------|-------------|
| `symbol` | NSE stock symbol (e.g., RELIANCE, TCS) |
| `company_name` | Full company name |
| `bm_date` | Board meeting date |
| `details` / `bm_purpose` | Purpose of meeting (look for "Financial Results") |
| `source` | NSE or BSE |

### How It Works

- **NSE**: Wraps `nseindia.com` JSON API endpoints. Establishes session by warming cookies via the homepage first (required by NSE's anti-bot setup).
- **BSE**: Wraps `api.bseindia.com` endpoints.
- No HTML scraping, no paid APIs required.

---

## NSE India Direct API

### Board Meetings Endpoint

```
GET https://www.nseindia.com/api/corporate-board-meetings?index=equities
```

### Session Management

NSE requires cookies from the homepage before API access:

```python
import requests

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Accept": "application/json",
    "Referer": "https://www.nseindia.com/",
})

# Warm up cookies
session.get("https://www.nseindia.com/", timeout=10)

# Fetch board meetings
response = session.get(
    "https://www.nseindia.com/api/corporate-board-meetings?index=equities",
    timeout=30
)
data = response.json()
```

### Response Format

```json
[
    {
        "bm_symbol": "RELIANCE",
        "bm_company": "Reliance Industries Limited",
        "bm_date": "17-Apr-2026",
        "bm_purpose": "To consider and approve the audited financial results for the quarter and year ended March 31, 2026",
        "bm_desc": "Board Meeting Intimation"
    }
]
```

### Key Fields

| Field | Type | Description |
|-------|------|-------------|
| `bm_symbol` | string | NSE ticker symbol |
| `bm_company` | string | Company name |
| `bm_date` | string | Board meeting date (DD-Mon-YYYY) |
| `bm_purpose` | string | Purpose — filter for "financial result" |
| `bm_desc` | string | Description of filing |

### Filtering for Quarterly Results

Not all board meetings are for quarterly results. Filter by purpose:

```python
results_keywords = ["financial result", "quarterly", "results", "result"]
quarterly_meetings = [
    entry for entry in data
    if any(kw in entry.get("bm_purpose", "").lower() for kw in results_keywords)
]
```

---

## StockInsights Results Calendar API (Alternative)

### Endpoint

```
GET https://stockinsights-ai-main-95a26a0.zuplo.app/api/in/v0/results-calendar
```

### Authentication

Bearer token (API key from StockInsights account):
```
Authorization: Bearer YOUR_API_KEY
```

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `ticker` | string | No | Comma-separated tickers (e.g., TCS,INFY) |

### Response Format

```json
{
    "status": "success",
    "data": [
        {
            "company_name": "Sanofi India Ltd",
            "ticker": "SANOFI",
            "security_code": "500674",
            "result_date": "2026-02-27T00:00:00.000Z"
        }
    ],
    "meta": {
        "total_count": 150,
        "page": 1,
        "limit": 50
    }
}
```

---

## FMP API — Indian Stock Enrichment

### Accessing Indian Stocks on FMP

Indian stocks are available on FMP API using exchange suffixes:
- **NSE**: Append `.NS` (e.g., `RELIANCE.NS`, `TCS.NS`, `INFY.NS`)
- **BSE**: Append `.BO` (e.g., `RELIANCE.BO`, `TCS.BO`)

### Company Profile Endpoint

```
GET https://financialmodelingprep.com/api/v3/profile/RELIANCE.NS,TCS.NS,INFY.NS
Headers: apikey: YOUR_API_KEY
```

### Response Format

```json
[
    {
        "symbol": "RELIANCE.NS",
        "companyName": "Reliance Industries Limited",
        "mktCap": 252000000000,
        "sector": "Energy",
        "industry": "Oil & Gas Refining & Marketing",
        "exchangeShortName": "NSE",
        "currency": "INR"
    }
]
```

### Important Notes for Indian Stocks on FMP

- **Market Cap**: Returned in USD by FMP. Multiply by ~85 for approximate INR conversion.
- **Batch Requests**: Up to 100 symbols per request (e.g., `RELIANCE.NS,TCS.NS,...`)
- **Coverage**: Major NSE/BSE stocks are available; some smaller companies may not be listed
- **Earnings Calendar**: FMP's earnings calendar may include Indian stocks with `.NS`/`.BO` suffix but coverage is less comprehensive than NSE direct data

### FMP Earnings Calendar for Indian Stocks

```
GET https://financialmodelingprep.com/api/v3/earning_calendar?from=2026-03-23&to=2026-03-30
Headers: apikey: YOUR_API_KEY
```

Filter response for Indian stocks:
```python
indian_earnings = [
    e for e in response.json()
    if e.get("symbol", "").endswith(".NS") or e.get("symbol", "").endswith(".BO")
]
```

### Getting an FMP API Key

1. Visit: https://site.financialmodelingprep.com/developer/docs
2. Sign up for free account
3. Receive API key immediately
4. Free tier: 250 API calls/day

---

## Indian Market Context

### Fiscal Year

Indian companies follow April-March fiscal year:
- **Q1**: April - June
- **Q2**: July - September
- **Q3**: October - December
- **Q4**: January - March

### Quarterly Results Timeline

| Quarter | Period | Results Season |
|---------|--------|----------------|
| Q1 | Apr-Jun | Jul-Aug |
| Q2 | Jul-Sep | Oct-Nov |
| Q3 | Oct-Dec | Jan-Feb |
| Q4/Annual | Jan-Mar | Apr-May |

### Results Announcement Process

1. Company schedules board meeting via exchange filing
2. Board meeting held (usually after market hours)
3. Results approved and filed with NSE/BSE
4. Results available on exchange websites immediately
5. Stock price reacts in next trading session or AH (if futures/options listed)

### Market Hours (IST)

| Session | Time |
|---------|------|
| Pre-Open | 9:00 - 9:15 AM IST |
| Regular Trading | 9:15 AM - 3:30 PM IST |
| Post-Market | 3:40 - 4:00 PM IST |
| After-Hours (F&O) | N/A (settled at close) |

### Market Cap Categories (Indian Context)

| Category | Market Cap (₹) | Market Cap ($, approx) |
|----------|----------------|------------------------|
| Large Cap | >₹20,000 Cr | >$2.4B |
| Mid Cap | ₹5,000-20,000 Cr | $600M-$2.4B |
| Small Cap | <₹5,000 Cr | <$600M |

Note: SEBI defines Large Cap as Top 100, Mid Cap as 101-250 by full market cap on NSE.

---

## Error Handling

### NSE API Issues

**Session Expired / 403 Forbidden**:
- Re-establish session by visiting NSE homepage first
- NSE has anti-bot protection; ensure proper User-Agent header

**Empty Response**:
- NSE data is updated periodically; try again later
- Board meeting dates are typically announced 7-14 days in advance

### india-corp-actions Issues

**ImportError**:
```bash
pip install india-corp-actions
```

**Connection Issues**:
- NSE/BSE websites may be temporarily unavailable
- Try again after a few minutes

### FMP API Issues

**401 Unauthorized**: Invalid API key
**429 Rate Limit**: Exceeded 250 calls/day (free tier)
**No Indian Stocks**: Some companies may not be listed on FMP

---

## Best Practices

### 1. Use india-corp-actions as Primary Source
Most reliable for Indian market quarterly results dates since it wraps official NSE/BSE APIs.

### 2. Enrich with FMP for Market Cap
FMP provides market cap and sector data that NSE API doesn't include in board meetings data.

### 3. Cache Results
Board meeting dates don't change frequently. Cache for 6-12 hours:
```python
import json
from pathlib import Path
from datetime import datetime

def cache_data(data, cache_file="earnings_cache.json"):
    Path(cache_file).write_text(json.dumps(data, indent=2))

def load_cache(cache_file="earnings_cache.json", max_age_hours=6):
    cache_path = Path(cache_file)
    if not cache_path.exists():
        return None
    age = datetime.now() - datetime.fromtimestamp(cache_path.stat().st_mtime)
    if age.total_seconds() > max_age_hours * 3600:
        return None
    return json.loads(cache_path.read_text())
```

### 4. Handle Missing Market Cap Gracefully
Not all companies will have FMP profiles. Include them in results with "N/A" market cap rather than excluding.

### 5. Verify Critical Dates
Board meeting dates can change. For important stocks, verify via:
- NSE Corporate Filings: https://www.nseindia.com/companies-listing/corporate-filings-board-meetings
- BSE Corporate Filings: https://www.bseindia.com/corporates/ann.html
- Company investor relations website

---

## Comparison: Data Sources for Indian Earnings

| Feature | india-corp-actions | NSE Direct API | StockInsights | FMP API |
|---------|-------------------|----------------|---------------|---------|
| **Cost** | Free | Free | Free trial | Free (250/day) |
| **API Key** | Not needed | Not needed | Required | Required |
| **Coverage** | All NSE/BSE | NSE only | NSE/BSE | Major stocks |
| **Board Meetings** | ✓ | ✓ | ✗ | ✗ |
| **Results Dates** | ✓ | ✓ | ✓ | Limited |
| **Market Cap** | ✗ | ✗ | ✗ | ✓ |
| **Sector** | ✗ | ✗ | ✗ | ✓ |
| **EPS Estimates** | ✗ | ✗ | ✗ | Limited |
| **Reliability** | High | High | Medium | High |

**Recommendation**: Use `india-corp-actions` for results dates + FMP for enrichment.

---

## Resources

- **NSE India**: https://www.nseindia.com/
- **BSE India**: https://www.bseindia.com/
- **NSE Board Meetings**: https://www.nseindia.com/companies-listing/corporate-filings-board-meetings
- **FMP API**: https://site.financialmodelingprep.com/developer/docs
- **india-corp-actions**: https://pypi.org/project/india-corp-actions/
- **StockInsights API**: https://docs.stockinsights.ai/
- **Moneycontrol Calendar**: https://www.moneycontrol.com/markets/earnings/results-calendar

---

*This guide is optimized for the Indian earnings-calendar skill using NSE/BSE data sources.*
