# Distribution & Stalling Days — Nifty 50 & Bank Nifty

Adapted from **William O’Neil** distribution-day concepts for **Indian index** data (OHLCV from NSE via `NSEDataClient`).

## Definition Used in This Skill

A **distribution day** (for Nifty 50 **or** Bank Nifty) is a session where **all** of the following hold vs the **prior** session:

1. **Close is down** by at least **0.2%** from the previous close.  
2. **Volume is higher** than the previous session’s volume.

Indices are evaluated **separately**; the model also rewards **dual-index** confirmation when **both** show multiple distribution days in the same window.

## 25-Session Window

- Only distribution days falling in the **last 25 trading sessions** (per index) enter the **headline count**.
- Rationale: old distribution expires; recent clusters matter for **current** risk.

## Clustering

- Several distribution days **close together in time** are more meaningful than the same count scattered across the full window.
- The calculator adds a **clustering bonus** when multiple hits appear inside short sub-spans of that 25-day tail.

## Dual-Index Logic

| Situation | Interpretation |
|-----------|----------------|
| Distribution mostly on **Nifty** only | Broad market pressure; watch breadth and banks for confirmation. |
| Distribution mostly on **Bank Nifty** | Financials-led stress; credit / rates / NBFC news often relevant. |
| **Both** Nifty and Bank Nifty active | Higher confidence in **systemic** selling pressure vs a single-sector glitch. |

## Stalling (Context)

A **stalling** day is sometimes defined as a **small gain** on **very heavy** volume near highs (buying exhaustion). This skill’s **automated** rule set focuses on the **distribution** definition above for objectivity; stalling can be discussed qualitatively when charts show tight ranges at highs with volume spikes.

## Practical Notes

- Index **volume** series quality depends on the data vendor path (openchart / yfinance). Treat borderline days as **soft** signals.
- Use alongside **component 5 (technicals)** and **component 3 (rotation)**—distribution alone is not sufficient for a “top call.”
