# PEAD (Post-Earnings Announcement Drift) — Indian markets (NSE)

## Concept

**Post-Earnings Announcement Drift** is the tendency for prices to continue drifting in the direction of the earnings surprise after the event. On NSE cash equities, the event often prints as a **gap** relative to the prior session; follow-through is not guaranteed and must be confirmed with **liquidity**, **time**, and **structure**.

This skill focuses on a **weekly** framing suited to swing-style monitoring: compress intraday noise into ISO **Monday-start** weeks so pullback and breakout levels are stable enough for planning.

## Gap behavior on NSE

- Earnings typically move the open versus the previous close; session and next few sessions set the **initial reaction range**.
- Slippage, circuit filters, and auction mechanics can distort the first print; the screener uses **closing** daily data from `NSEDataClient` — consistent with end-of-day research workflows.
- **F&O** names often show cleaner continuation paths but carry different risk; rules here are stated for **cash** charts unless you extend them.

## Red candle pullback pattern

After a constructive earnings reaction (often gap-up or strong week), the market frequently **pulls back** on profit-taking. In this workflow:

1. Build **weekly** candles from daily OHLCV.
2. The **earnings week** is special: only **sessions on or after the earnings date** count in that week’s bar (post-earnings slice only).
3. A **red** week is one where **weekly close < weekly open** (bearish body).
4. The **first red week on or after the earnings week** defines the reference pullback candle.

The **high** and **low** of that red week anchor **entry** and **stop** logic (see `entry_exit_rules.md`).

## Weekly aggregation rules

- **Week boundary**: ISO week, **Monday** as week start (consistent with `datetime.isocalendar()` grouping).
- **OHLCV within the week**:
  - **Open**: first included session’s open.
  - **High / Low**: max high / min low over included sessions.
  - **Close**: last included session’s close.
  - **Volume**: sum of volume over included sessions.
- **Earnings week split**: For the week that contains `earnings_date`, include only days with `date >= earnings_date`.
- **Red detection**: `close < open` on the aggregated weekly bar.

## Stage machine (monitoring)

| Stage | Meaning |
|--------|---------|
| **MONITORING** | Within the 5-week window; no qualifying red weekly bar yet (still forming structure). |
| **SIGNAL_READY** | First post-earnings red week identified; price has **not** yet cleared that week’s **high**. |
| **BREAKOUT** | Latest close **above** the first red week’s **high** (drift / continuation trigger). |
| **EXPIRED** | More than **5** full weeks elapsed since the **Monday** of the earnings week — setup no longer tracked in this model. |

Week count uses the difference between the Monday of the earnings week and the Monday of the **latest** daily bar’s date.

## Scoring (high level)

Composite weights emphasize **pattern readiness**, **breakout quality**, **liquidity**, and **risk geometry** — see `scripts/scorer.py` and calculator modules for exact formulas.

## Limitations

- Historical data quality depends on `openchart` / `yfinance` as implemented in the shared client.
- This is a **structural** screen, not a forecast of earnings surprise or fair value.
- Corporate actions, splits, and thin names can distort weekly bodies; liquidity filters reduce but do not eliminate that risk.
