# FMP Economic Calendar API Documentation

## Overview

The Financial Modeling Prep (FMP) Economic Calendar API provides access to upcoming and historical economic data releases, central bank decisions, and other market-moving events. This skill uses FMP as the primary data source for Indian economic calendar events. When FMP does not return India-specific data (free tier primarily covers US events), the assistant falls back to web search using free public sources.

---

## API Endpoint

```
https://financialmodelingprep.com/api/v3/economic_calendar
```

## Authentication

API access requires a valid FMP API key, which must be included as a header in all requests.

**Header:** `apikey`
**Format:** String
**Required:** Yes

### Obtaining an API Key

1. Visit https://financialmodelingprep.com
2. Sign up for an account (free and paid tiers available)
3. Navigate to the API dashboard to view your API key
4. Free tier allows ~250 requests/day but covers primarily US data
5. **India coverage (country code `IN`) requires Ultimate/Global plan**

## India-Specific Coverage

FMP includes Indian economic events under country code `"IN"` with currency `"INR"`. This requires an Ultimate/Global subscription plan.

**Indian events available via FMP:**
- `"RBI Interest Rate Decision"` / `"Repo Rate Decision"`
- `"India CPI YoY"` / `"India CPI MoM"`
- `"India WPI YoY"`
- `"India GDP Growth Rate YoY"` / `"India GDP Growth Rate QoQ"`
- `"India Industrial Production YoY"` (IIP)
- `"India Manufacturing PMI"` / `"India Services PMI"`
- `"India Trade Balance"`
- `"India Foreign Exchange Reserves"`

**Example Indian event response:**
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

## Request Parameters

### Required Parameters

| Parameter | Type | Description | Example |
|-----------|------|-------------|---------|
| `from` | date | Start date for calendar period | `2026-01-01` |
| `to` | date | End date for calendar period | `2026-01-31` |
| `apikey` | string | Your FMP API key (sent as header) | `YOUR_API_KEY` |

### Date Format

- **Format:** `YYYY-MM-DD` (ISO 8601 date format)
- **Example:** `2026-07-20`
- **Maximum Range:** 90 days between `from` and `to` dates
- **Timezone:** All dates are in UTC

### Date Range Limitations

- Minimum range: 1 day
- Maximum range: 90 days
- Past dates: API returns historical events with actual values
- Future dates: API returns scheduled events with estimates (actual values will be null)

## Response Format

The API returns a JSON array of economic event objects.

### Response Structure

```json
[
    {
        "date": "2026-02-12 12:00:00",
        "country": "IN",
        "event": "CPI YoY",
        "currency": "INR",
        "previous": 5.22,
        "estimate": 5.10,
        "actual": null,
        "change": null,
        "impact": "High",
        "changePercentage": null
    }
]
```

### Response Fields

| Field | Type | Description | Nullable |
|-------|------|-------------|----------|
| `date` | string | Event date and time in UTC (format: `YYYY-MM-DD HH:MM:SS`) | No |
| `country` | string | ISO 2-letter country code (e.g., `IN`, `US`, `JP`, `EU`) | No |
| `event` | string | Name/description of the economic event | No |
| `currency` | string | ISO 3-letter currency code (e.g., `INR`, `USD`, `EUR`) | No |
| `previous` | number | Previous reading/value for this indicator | Yes |
| `estimate` | number | Market consensus estimate/forecast | Yes |
| `actual` | number | Actual released value (null for future events) | Yes |
| `change` | number | Absolute change from previous reading | Yes |
| `impact` | string | Market impact level: `"High"`, `"Medium"`, `"Low"` | No |
| `changePercentage` | number | Percentage change from previous reading | Yes |

### Field Details

**`date`:**
- Format: `YYYY-MM-DD HH:MM:SS` in UTC timezone
- Represents the scheduled release time for the economic data
- To convert to IST: add 5 hours and 30 minutes (India does not observe DST)

**`country`:**
- ISO 3166-1 alpha-2 country codes
- `IN`: India — primary focus of this skill
- `EU`: European Union (ECB-related events)
- Other codes: `US`, `JP`, `GB`, `CN`, `CA`, `AU`, `CH`

**`event`:**
- Descriptive name of the economic indicator or event
- Indian examples:
  - `"RBI Interest Rate Decision"`
  - `"CPI YoY"` (India CPI)
  - `"WPI YoY"` (Wholesale Price Index)
  - `"GDP Growth Rate QoQ"`
  - `"Manufacturing PMI"`
  - `"Trade Balance"`

**`currency`:**
- ISO 4217 currency codes
- `INR` for Indian events
- Indicates which currency's economy the event affects

**`previous`:**
- The last reported value for this indicator
- Used as baseline for comparing current release
- May be revised from originally reported value
- `null` if no prior data available

**`estimate`:**
- Market consensus forecast compiled from analyst surveys
- `null` if no consensus exists or for less-watched indicators
- Comparing `actual` to `estimate` shows "surprise" factor

**`actual`:**
- The officially released value when data is published
- `null` for future events (not yet released)
- May be revised in subsequent releases (preliminary → final)

**`change`:**
- Calculated as: `actual - previous` (for past events)
- `null` if either `actual` or `previous` is null

**`impact`:**
- Qualitative assessment of market-moving potential
- Three levels:
  - `"High"`: Major market-moving events (RBI MPC, CPI, GDP)
  - `"Medium"`: Significant but less volatile (WPI, PMI, IIP)
  - `"Low"`: Minor indicators, routine data releases
- Determined by FMP based on historical volatility impact

**`changePercentage`:**
- Calculated as: `((actual - previous) / previous) * 100`
- `null` if either value is null or if `previous` is zero

## Example Requests

### Fetch Events for Next 7 Days

```bash
curl "https://financialmodelingprep.com/api/v3/economic_calendar?from=2026-01-01&to=2026-01-07" \
  -H "apikey: YOUR_API_KEY"
```

### Fetch and Filter for India (Post-Processing)

The API does not have a country filter parameter. Filtering is done after retrieval:

```python
india_events = [e for e in events if e["country"] == "IN"]
```

### Fetch High-Impact Indian Events (Post-Processing)

```python
india_high = [e for e in events if e["country"] == "IN" and e["impact"] == "High"]
```

## Rate Limits

Rate limits depend on your FMP subscription tier:

| Tier | Requests/Day | Requests/Second | India Coverage |
|------|--------------|-----------------|----------------|
| Free | 250 | 5 | US only |
| Starter | 500 | 10 | US only |
| Professional | 1,000+ | 20+ | US, UK, CA |
| Ultimate/Global | 5,000+ | 30+ | All countries including India |

If you exceed rate limits, the API returns HTTP 429 (Too Many Requests).

## Error Handling

### HTTP Status Codes

| Code | Meaning | Description |
|------|---------|-------------|
| 200 | Success | Request successful, data returned |
| 400 | Bad Request | Invalid parameters (malformed dates, missing required params) |
| 401 | Unauthorized | Invalid or missing API key |
| 403 | Forbidden | API key valid but lacks permission (expired subscription or plan limitation) |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | FMP server error (retry after delay) |

### Common Errors

**Invalid API Key:**
```json
{"Error Message": "Invalid API KEY..."}
```
**Solution:** Verify API key is correct, check subscription is active

**No India Data Returned:**
If the response contains events but none with `country: "IN"`, your FMP plan likely does not include India. Use the web search fallback described below.

**Date Range Too Large:**
**Solution:** Reduce date range to 90 days or less

**Rate Limit Exceeded:**
**Solution:** Wait before next request, upgrade subscription tier

---

## Free Alternative: Web Search for Indian Economic Data

When FMP does not return India events (common on free tier), the assistant should use web search to gather Indian economic calendar data from these free public sources:

### Recommended Free Sources

| Source | URL | Coverage |
|--------|-----|----------|
| **Moneycontrol** | moneycontrol.com/economic-calendar | Comprehensive Indian economic calendar with dates, forecasts |
| **RBI** | rbi.org.in | Official MPC schedule, monetary policy announcements |
| **NSE India** | nseindia.com | Market holidays, trading calendar |
| **Economic Times** | economictimes.indiatimes.com/markets | Indian economic data releases |
| **Investing.com India** | in.investing.com/economic-calendar | Filterable by India, includes impact levels |
| **TradingView India** | in.tradingview.com/economic-calendar | Filterable calendar with importance ratings |

### Indian Economic Events to Search For

| Category | Events | Typical Release Schedule |
|----------|--------|--------------------------|
| **Monetary Policy** | RBI MPC decisions (repo rate, CRR, SLR) | 6 meetings/year (bi-monthly) |
| **Inflation** | CPI YoY/MoM | ~12th of following month |
| **Inflation** | WPI YoY | ~14th of following month |
| **Growth** | GDP Growth Rate (QoQ, YoY) | ~2 months after quarter end |
| **Industrial** | IIP (Industrial Production) | ~6 weeks after reference month |
| **Surveys** | PMI Manufacturing, PMI Services | 1st-3rd of following month |
| **Trade** | Trade Balance, Exports, Imports | ~15th of following month |
| **Fiscal** | GST Collections | 1st of following month |
| **Financial** | Forex Reserves | Weekly (Friday) |

### How to Use Web Search Data

When gathering data via web search, structure it to match the FMP event format:

```json
{
    "date": "YYYY-MM-DD HH:MM:SS",
    "country": "IN",
    "event": "Event Name",
    "currency": "INR",
    "previous": <value or null>,
    "estimate": <value or null>,
    "actual": null,
    "change": null,
    "impact": "High/Medium/Low",
    "changePercentage": null
}
```

Note in the report header that data was gathered via web search rather than API.

---

## Best Practices

### 1. Respect Rate Limits

Implement exponential backoff for retries:
```python
import time

def fetch_with_retry(url, headers=None, max_retries=3):
    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(url, headers=headers or {})
            with urllib.request.urlopen(req) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait_time = 2 ** attempt
                time.sleep(wait_time)
                continue
            raise
    raise Exception("Max retries exceeded")
```

### 2. Cache Results

Economic calendar data doesn't change frequently once released:
- Cache past events indefinitely (actual values don't change)
- Cache future events for 1-24 hours (estimates rarely change)
- Refresh cache after event release time passes

### 3. Efficient Date Ranges

- Query 7-30 day ranges to minimize API calls
- Don't query dates more than 3-6 months in future (sparse data)
- Use smaller ranges (1-7 days) for real-time monitoring

### 4. Handle Null Values

Many fields can be `null`, especially for future events:
```python
event_value = event.get("actual") or event.get("estimate") or event.get("previous")
if event_value is None:
    print("No value available for this event")
```

### 5. Time Zone Awareness

All API times are UTC. For Indian markets, convert to IST (UTC + 5:30):
```python
from datetime import datetime, timezone, timedelta

utc_time = datetime.strptime(event["date"], "%Y-%m-%d %H:%M:%S")
utc_time = utc_time.replace(tzinfo=timezone.utc)

IST = timezone(timedelta(hours=5, minutes=30))
ist_time = utc_time.astimezone(IST)
```

India does not observe daylight saving time, so the offset is always +5:30.

---

## Data Accuracy and Timeliness

### Release Time Accuracy

- Most release times accurate within ±1 minute
- RBI MPC decisions typically released at 10:00 AM IST (04:30 UTC)
- India CPI data typically released around 5:30 PM IST (12:00 UTC)
- Times may shift due to holidays or special circumstances

### Data Revisions

Economic data is often revised:
- **Preliminary/Advance:** First release (most market impact)
- **Revised:** 1-2 months later
- **Final:** 2-3 months later

The `previous` field reflects the latest revised value, not necessarily the original preliminary release.

### Coverage Summary

**Indian Economic Calendar covers:**
- **Monetary Policy:** RBI MPC decisions (6 meetings/year), repo rate, reverse repo, CRR, SLR
- **Inflation:** CPI (monthly, ~12th of following month), WPI (monthly, ~14th of following month)
- **Growth:** GDP (quarterly, ~2 months after quarter end), IIP (monthly)
- **External Sector:** Trade balance (monthly), current account (quarterly), forex reserves (weekly)
- **Surveys:** PMI Manufacturing and Services (1st-3rd of following month)
- **Fiscal:** GST collections (monthly), fiscal deficit data

## Comparison with Other Sources

| Feature | FMP API | Investing.com | Moneycontrol | TradingView |
|---------|---------|---------------|--------------|-------------|
| API Access | Yes | No (web only) | No (web only) | No (web only) |
| India Coverage | Ultimate plan | Good (web) | Excellent (web) | Good (web) |
| Free Tier | Yes (US only) | N/A | N/A | N/A |
| Data Format | JSON | HTML | HTML | HTML |
| Reliability | High | Medium | High | Medium |
| Cost | Free (US) / Paid (India) | Free (web) | Free (web) | Free (web) |

## Support and Documentation

**FMP:**
- Official Docs: https://financialmodelingprep.com/developer/docs/economic-calendar-api
- API Status: https://status.financialmodelingprep.com
- Support: support@financialmodelingprep.com

**Indian Data Official Sources (for verification):**
- RBI: https://rbi.org.in (monetary policy, forex reserves)
- MOSPI: https://mospi.gov.in (GDP, CPI, IIP)
- DPIIT: https://dpiit.gov.in (industrial policy, FDI)
- DGCIS: https://www.dgciskol.gov.in (trade data)
