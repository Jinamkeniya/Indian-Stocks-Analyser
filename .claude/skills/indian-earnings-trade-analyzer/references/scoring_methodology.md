# Scoring methodology — Indian earnings trade analyzer

## Purpose

This reference explains the five-factor composite used to rank NSE-listed stocks **after** a scheduled earnings event. It is a **screening** framework for post-announcement price/volume behaviour, not a forecast of earnings quality or future returns.

## Factor weights (composite 0–100)

| Factor | Weight | Meaning (short) |
|--------|--------|-----------------|
| Gap size | 25% | Opening reaction vs prior close (typical post–market hours results) |
| Pre-earnings trend | 30% | 20-trading-day return into the announcement session |
| Volume trend | 20% | Two-day event volume vs 60-day pre-event average |
| MA200 position | 15% | Close after first reaction day vs 200-day SMA and SMA slope |
| MA50 position | 10% | Close after reaction vs 50-day SMA; bonus if cross occurs on the gap window |

Composite = weighted mean of the five factor scores (each 0–100).

## Grade bands

| Grade | Composite |
|-------|-----------|
| A | ≥ 85 |
| B | 70–84 |
| C | 55–69 |
| D | < 55 |

## Gap size (Indian timing)

- Indian quarterly results are often communicated **after** regular trading or via exchange filings; the **first tradable reaction** is frequently the **next session’s open**.
- Gap % is computed as:  
  `(next_trading_day_open − prior_day_close) / prior_day_close × 100`,  
  where `prior_day` is the last bar with `date ≤ earnings_date` and `next` is the following bar.
- **Circuit limits** (daily move caps) can **truncate** gaps versus a free-market reaction; a “full” fundamental surprise may not show as a double-digit open print. Treat extreme scores with awareness of limit structure and liquidity.

### Gap score rubric (long-biased)

Larger **positive** gaps score higher; non-positive gaps map to the low band.

## Pre-earnings trend

- 20 **trading** days from close `T−20` to close on announcement day `T` (same `T` as gap logic).
- Strong positive run-ups score higher; negative pre-event drift scores low. This captures whether the stock was already trending into the print.

## Volume trend

- Compares the average of volumes on **T** and **T+1** to the mean volume over the **60 trading days strictly before T** (baseline excludes the event window to reduce double-counting).
- Elevated activity suggests broader participation or repositioning after the news.

## MA200 and MA50 (after earnings)

- “After earnings” uses the **first reaction session** (same bar as gap `next` day) **close** for price versus moving averages.
- **MA200**: “Above and rising” requires price above the 200-day SMA and the SMA itself higher than on the prior day. “Above flat” is above but not rising. Below the SMA scores low.
- **MA50**: “Crossed above on gap” means price was at or below the 50-day SMA on `T` and above the 50-day SMA on the reaction close. Otherwise, above scores medium, below scores low.

## Practical limitations

- **Survivorship and selection**: Inputs from upstream calendars (e.g. mid-cap filters) already skew the universe.
- **Corporate actions**: Splits/bonuses without adjusted series can distort returns and levels; prefer vendor-adjusted history when available.
- **Illiquid names**: Wide spreads and single prints can distort “gap” and volume ratios.
- **Holiday calendars**: `earnings_date` from calendars may fall on non-trading days; the implementation anchors to the **last trading day on or before** the stated date for `T`.

## Related workflow

Pair this methodology with fundamental context (earnings-calendar + stock analysis skills) and risk controls (position sizing, stops, liquidity). The composite rank is one input among many.
