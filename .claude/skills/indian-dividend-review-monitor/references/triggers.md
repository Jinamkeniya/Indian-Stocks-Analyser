# Dividend Review — Trigger Families (T1–T5)

Five trigger families detect distress or thesis violation in Indian dividend holdings. Any single `REVIEW` should prompt an action; two simultaneous `REVIEW`s push toward exit.

## T1 — Dividend cut or skip

Compares latest vs prior fiscal-year total paid dividend (interim + final + specials).

| Condition | Level |
|-----------|-------|
| YoY decline > 30% or outright skip | REVIEW |
| YoY decline 10–30% | WARN |
| Flat or growing | OK |

**Indian notes:**
- Most Nifty names pay interim in Oct–Dec and final in May–July. Comparing TTM vs TTM avoids calendar noise.
- Special dividends (e.g., TCS Jan 2023) inflate one year. Review details tab for recurring vs special.
- PSU names (Coal India, ONGC, BPCL) sometimes declare interim every quarter — a missed quarter matters.

## T2 — Coverage deterioration

Payout ratio (dividend / net income) or free cash flow coverage.

| Condition | Level |
|-----------|-------|
| Payout > 100% (dividends exceed earnings) | REVIEW |
| Payout 75–100% | WARN |
| Payout < 75% | OK |

**Indian sector nuances (not yet auto-tuned):**
- IT services (TCS, Infosys) commonly pay 60–90% — high is normal, but rising trend matters.
- PSUs (HPCL, ONGC) can temporarily blow past 100% in weak years — check the cycle.
- REITs/InvITs are mandated to distribute ≥90% — the metric doesn't apply meaningfully.

Supplement with operating cash flow (OCF) vs dividends paid — better than net income if one-off provisions distort earnings.

## T3 — Credit stress

**This is the non-automated trigger.** The script emits WebSearch queries for manual verification (requires `--web-search`).

Watch for:
- CRISIL / ICRA / CARE / India Ratings downgrade (especially below AA for large-cap, below A+ for mid-cap)
- Outlook revision Stable → Negative
- Promoter pledge increase above 50%
- Bond yield-to-maturity spike vs G-Sec (CDS equivalent)

Verification sources:
- CRISIL: https://www.crisil.com/
- ICRA: https://www.icra.in/
- Economic Times Markets ratings section
- NSE bond trading data (daily reports)

## T4 — SEBI Reg 30 intimations

Any material disclosure filed on NSE Corporate Announcements page in the last 30 days, including:
- Auditor resignation
- Board director resignation (especially independent)
- Regulatory action (SEBI order, IT raid, ED notice)
- Credit rating change notification (formal filing)
- Contingent liability disclosure above 10% of net worth
- Fraud or forensic audit initiation
- Qualified audit opinion

Verification source: NSE Corporate Announcements filtered by symbol.

## T5 — Structural price decline

Technical stress often precedes or accompanies dividend cuts. Evaluates last ~400 trading sessions.

| Condition | Level |
|-----------|-------|
| Below MA200 **and** MA50 < MA200 **and** drawdown > 30% from 52w high | REVIEW |
| Below MA200 **and** drawdown > 15% from 52w high | WARN |
| Otherwise | OK |

**Why this is a dividend trigger:** persistent price decline signals the market is pricing in either a cut or balance-sheet stress before earnings confirms it.

## Aggregation rule

| Fired triggers | Overall state | Action |
|----------------|---------------|--------|
| 2+ REVIEW | REVIEW | Exit candidate |
| 1 REVIEW | REVIEW | Reduce and monitor |
| 2+ WARN (no REVIEW) | WARN | Watch closely |
| 1 WARN | WARN | Standard monitor |
| All OK | OK | Maintain |
