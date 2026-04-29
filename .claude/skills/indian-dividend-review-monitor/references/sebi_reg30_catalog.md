# SEBI Regulation 30 — Material Event Catalog (Indian equivalent of US 8-K)

SEBI LODR Regulations 30 requires listed companies to disclose "material events or information" via the stock exchange within specified timelines. These are the Indian analogue of US SEC Form 8-K filings, and they are the primary source of breaking news for fundamental review.

## Where to find Reg 30 filings

1. **NSE Corporate Announcements** — https://www.nseindia.com/companies-listing/corporate-filings-announcements
2. **BSE Corporate Announcements** — https://www.bseindia.com/corporates/ann.html
3. Company investor-relations page
4. SEBI SCORES (for complaints/orders)

## Material event categories (Schedule III — Part A)

### Must disclose immediately (within 30 minutes or 24 hours per sub-category)

| Event | Dividend implication |
|-------|----------------------|
| Acquisition or sale above material threshold (10% of turnover or net worth) | Cash diversion risk; may cut dividend |
| Resignation of auditor, CFO, CEO, MD | Strong distress signal |
| Rating agency action (downgrade) | T3 auto-trigger |
| Fraud or default on debt | Almost always precedes dividend skip |
| Insolvency / winding up filings | Dividend suspended |
| Regulatory order / SEBI penalty | Reputational and cash drain |
| Forensic audit initiated | Historically flagged dozens of past dividend-cutters |
| Income tax / ED / CBI search | Operational disruption risk |

### Disclose within the day (Schedule III — Part B)

- Board meeting outcome (including dividend declaration)
- Quarterly / annual results
- Change in key managerial personnel
- Sizeable contract wins or losses

## How to read filings for dividend signals

**Clause-by-clause checks:**

| Clause | What to look for |
|--------|------------------|
| Board meeting | Dividend declared? Compare to prior year (T1) |
| Credit rating | Downgrade or Negative outlook (T3) |
| Auditor resignation | Always a major red flag |
| Related-party transaction approval | Promoter dipping into cash |
| ESOP grants | Equity dilution, which tempers buyback-heavy dividend strategies |

## Historical India examples where Reg 30 filings preceded dividend cut / distress

| Company | Year | Filing type | Dividend impact |
|---------|------|-------------|-----------------|
| Yes Bank | 2019 | Credit rating downgrade series | Dividend went to zero |
| DHFL | 2019 | Auditor concerns, defaults | Dividend suspended; eventually CIRP |
| IL&FS | 2018 | Defaults on commercial paper | Dividend zero; resolution ongoing |
| Vodafone Idea | 2019+ | AGR liability disclosures | No dividend since 2018 |
| Coal India | 2020 | Force majeure clarifications | Dividend cut modestly |

## Automation status in this skill

The `monitor_dividends.py` script **does not** automatically fetch Reg 30 filings. The NSE announcement page uses dynamic loading that resists simple scrapers. Instead, the script (with `--web-search`) emits targeted search queries that an agent using WebSearch/WebFetch can execute to populate the T4 column.

**Suggested queries (auto-emitted):**
- `{symbol} corporate announcement site:nseindia.com`
- `{symbol} SEBI disclosure last 30 days`
- `{symbol} auditor resignation`
- `{symbol} regulatory order`
