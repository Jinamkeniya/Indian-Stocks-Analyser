# Indian Capital Gains Tax — Quick Reference for Traders

This is a summary for postmortem classification only. Always verify against
the current Income Tax Act / CBDT circulars before filing taxes. Rules have
been updated by Union Budget 2024 and are applicable for FY 2025-26 onwards.

## Listed equity / equity mutual funds (STT-paid)

| Holding period | Category | Tax rate | Exemption |
|----------------|----------|----------|-----------|
| < 12 months | STCG | **20%** on gains | — |
| >= 12 months | LTCG | **12.5%** on gains | First **₹1,25,000** per FY exempt |

> The Indian Trader Memory schema stores `tax_classification` as `STCG` or
> `LTCG` based purely on holding days vs. 365. It does **not** compute tax
> payable — that is left to the trader's accountant.

## Why holding period matters for thesis design

- Any **mean-reversion, earnings_drift, pivot_breakout** thesis is usually
  STCG — factor 20% into your after-tax return when comparing to long-term
  holds.
- **dividend_income** and slow compound theses are expected to be LTCG;
  utilising the ₹1.25 L exemption matters.
- Use `thesis_review.py postmortem <id>` to auto-classify STCG/LTCG and
  surface it in the journal file.

## Set-off & carry-forward (summary)

- STCG losses (STT-paid) can set off against STCG or LTCG (STT-paid).
- LTCG losses can only set off against LTCG.
- Both can be carried forward for **8 assessment years**.
- Journal a postmortem entry noting which losses are set-off-eligible.

## Securities Transaction Tax (STT)

STT is levied on equity purchases and sales in cash market and also on
derivatives. It is not part of capital gains tax but does count as a
transaction cost inside your P&L. `indian-position-sizer` already models
STT, stamp duty, GST and exchange fees — reuse its cost output when
computing net P&L in postmortems.

## Derivatives note

F&O PnL is treated as **business income**, not capital gains. This skill
only covers cash-market equity; derivatives are out of scope for Phase 1
and will need a separate adapter when added.
