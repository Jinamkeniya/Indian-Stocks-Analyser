# Calendar Priorities — India-Anchored

## Tier 1: Market-Moving Events (always priority)

### RBI Monetary Policy Committee (MPC)
- **Frequency**: 6 times a year (approximately every 2 months)
- **Impact**: Very high — direct effect on Bank Nifty, rate-sensitive sectors (auto, realty, NBFC), bond yields, INR
- **Watch**: repo rate decision, statement tone, inflation forecast, growth forecast, stance change (Neutral / Accommodative / Withdrawal of Accommodation)

### Union Budget
- **Date**: February 1 (annual)
- **Impact**: Extreme — sector allocations, tax changes, fiscal deficit target, capex announcements
- **Sensitive sectors**: Defence, railways, infrastructure (capital expenditure allocations), agriculture (subsidies), real estate (affordable housing), consumer (tax slab changes)

### GST Council Decisions
- **Frequency**: ad-hoc (usually quarterly)
- **Impact**: High for affected sectors — rate changes, input tax credit rules, compensation cess

### India CPI Inflation
- **Release**: Mid-month (12th-15th) at 5:30 PM IST for prior month
- **Impact**: High — primary RBI policy input; market reaction usually by next day's open
- **Tolerance band**: 4% (+/- 2%) — breaches trigger policy repricing

### India WPI Inflation
- **Release**: Mid-month, after CPI
- **Impact**: Medium — input cost indicator; often correlated with CPI direction

### India IIP (Industrial Production)
- **Release**: 12th of each month for month prior-prior (2-month lag)
- **Impact**: Medium — manufacturing and capital-goods sentiment

### India GDP
- **Release**: Quarterly (end of Feb, May, Aug, Nov)
- **Impact**: High — growth expectations reset

### India Trade Balance / Current Account
- **Release**: Monthly
- **Impact**: Medium — CAD trajectory influences INR

### Federal Reserve (FOMC)
- **Frequency**: 8 times a year
- **Impact**: High — direct USD/INR and FII flow impact, especially for IT stocks (USD revenue)

### ECB / BOJ / PBOC decisions
- **Impact**: Low to medium — indirect via global risk sentiment

## Tier 2: Quarterly Results Season

Indian companies report quarterly in four windows:
- Q1 (Apr-Jun): Results from late July to mid-August
- Q2 (Jul-Sep): Results from late October to mid-November
- Q3 (Oct-Dec): Results from late January to mid-February
- Q4 (Jan-Mar): Results from late April to mid-May

### Marquee earnings
- **Reliance**: Usually first major result each quarter; moves Nifty
- **TCS / Infosys / Wipro**: IT sector sentiment bellwethers
- **HDFC Bank / ICICI Bank / SBI**: Banking / financial sector leadership
- **Maruti / M&M / Tata Motors**: Auto cycle signal
- **Asian Paints / HUL / ITC**: Consumer demand signal

Run `earnings-calendar` skill for the full next-7-day list.

## Tier 3: Structural / Administrative

- **F&O expiry**: Last Thursday of each month (monthly) plus weekly options expiry every Thursday — usually elevated intraday volatility on expiry days
- **Index rebalancing announcements** (Nifty 50 / Nifty Next 50 / Nifty 500): March and September — sudden flows into added names and out of deleted names
- **Dividend / bonus / stock-split record dates**: per-stock impact; minor market-level signal
- **SEBI board meetings / rule changes**: occasional large impact on brokerage / AMC stocks
- **Corporate announcements**: M&A, CEO changes, large orders, plant issues — individual-stock movers

## Tier 4: Global Spillovers

- **US CPI**: Monthly, released 6:00 PM IST — can move GIFT Nifty intraday
- **US NFP**: First Friday monthly, 6:00 PM IST
- **China PMI / GDP**: Impact on metals (Tata Steel, JSW) and commodity names
- **OPEC+ meetings**: Crude-linked sectors

## Impact Scoring

For the briefing report, each upcoming event should be rated:
- **P0 (Critical)**: RBI MPC, Union Budget, major Indian earnings with pre-release speculation
- **P1 (High)**: India CPI, major global central bank days (FOMC, ECB), IT/bank bellwether earnings
- **P2 (Medium)**: GST Council, India GDP, Fed dot-plot minutes, Tier-2 earnings
- **P3 (Low)**: WPI, IIP, trade balance, non-marquee results

Always flag P0 and P1 events in the briefing's "Key Levels to Watch" section.

## Integration

This file supports the calendar section of the environment briefing. For deeper calendars, chain:
- `economic-calendar-fetcher` — FMP-sourced India events for next 7 days
- `earnings-calendar` — India corporate earnings via india-corp-actions
- `indian-market-news-analyst` — narrative of upcoming catalysts
