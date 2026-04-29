# Shorting Mechanics in Indian Markets

Pair trading requires shorting one leg. In India, retail short-sell rules differ materially from the US. Plan execution before placing the trade.

## Summary comparison: US vs India

| Aspect | US retail | Indian retail |
|--------|-----------|---------------|
| Overnight cash short | Allowed (margin account) | **Not allowed** (SEBI rules) |
| Intraday cash short | Allowed | Allowed, must cover by 3:20 PM IST |
| Short via futures/options | Yes | Yes (NSE F&O) — **preferred for positional** |
| Borrow cost | Locate + borrow fee | Not applicable; futures implicit cost-of-carry |
| Settlement | T+1 (2024+) | T+1 for equity, T+2 or expiry for futures |

## Three ways to short an Indian stock

### 1. Stock Futures on NSE F&O — **preferred for positional**

- Approximately 180 stocks in the F&O segment (list refreshed 2x yearly by NSE/SEBI).
- Lot size fixed per contract; notional contract value ~ ₹5 lakh (SEBI minimum).
- Three expiries quoted: near-month, next-month, far-month.
- Margin requirement ~15–25% (SPAN + exposure margin).
- Intraday MTM; daily settlement at exchange.
- Short leg carried for days/weeks without special rules.

**When to use:** Any positional pair trade held overnight.

### 2. Intraday cash short sell (square-off by 3:20 PM)

- Allowed in all NSE/BSE equities.
- Must square off before 3:20 PM IST (auction penalty otherwise).
- Short sale declared to exchange; disclosed in daily SLBM reports.
- No overnight position.

**When to use:** Day-trade pair trades or when short leg is not in F&O.

### 3. Securities Lending and Borrowing Mechanism (SLBM)

- Exists for a small subset (~50 stocks); low liquidity.
- Borrow from lenders via clearing corporation (NSCCL/ICCL).
- 7-day to 12-month tenor.
- Borrow fee negotiable; typically 2–10% annualized for liquid names, higher for illiquid.
- Settlement T+1 to T+3.

**When to use:** Rare; mainly for institutional desks. Retail rarely uses SLBM due to liquidity constraints.

## Practical decision tree for pair trading

```
Is the SHORT leg in NSE F&O?
├── YES → Use stock futures (positional OK, margin ~20%)
└── NO → Is pair trade intraday-only acceptable?
         ├── YES → Intraday cash short (square off by 3:20 PM)
         └── NO → Swap legs (short the other leg if it's in F&O)
                  ├── Swap works → Execute the swapped pair
                  └── Swap doesn't work → Skip the pair
```

## F&O eligibility — ongoing maintenance

NSE revises the F&O universe ~twice yearly based on SEBI criteria:
- 6-month average daily market cap >= ₹500 cr
- 6-month daily ADV >= ₹10 cr
- 6-month derivative turnover >= 10% of underlying turnover (for continued inclusion)

Stocks can be **removed** from F&O (e.g., when they fail the threshold for two reviews). When that happens, existing positional shorts in the removed stock must be unwound at final expiry; no new contracts listed.

This is why `screen_pairs.py` flags `a_in_fno` / `b_in_fno` — users should double-check the NSE F&O list for current inclusion (the script ships with a static allowlist that is refreshed periodically).

## Margin math for a futures-based pair trade

Example: HDFCBANK/ICICIBANK z = +2.3, SHORT HDFCBANK + LONG ICICIBANK.

| Item | Computation | Value |
|------|-------------|-------|
| Notional per short futures lot (HDFCBANK) | lot 550 × ₹1800 | ₹9.9 lakh |
| SPAN + exposure margin (~20%) | 0.20 × 9.9 L | ₹1.98 lakh |
| Long leg: ICICIBANK equivalent | ~ 9.9 L × hedge_ratio | ~₹10 L |
| Long leg margin (delivery) | 100% of ₹10 L | ₹10 L |
| **Total capital blocked** | | **~₹12 L** |

Alternative: use ICICIBANK futures on the long leg too → drops total margin to ~₹4 lakh (both legs margined at 20%).

## Costs to factor in per leg round-trip

| Cost | Cash delivery | Cash intraday | Futures |
|------|---------------|---------------|---------|
| Brokerage | ₹0–20 flat / leg | ₹0–20 / leg | ₹0–20 / leg |
| STT | 0.1% buy + 0.1% sell (delivery) | 0.025% sell | 0.01% sell (futures) |
| Stamp duty | 0.015% buy | 0.003% buy | 0.002% buy |
| GST | 18% on brokerage | 18% on brokerage | 18% on brokerage |
| SEBI turnover fee | ~0.0001% | ~0.0001% | ~0.0001% |
| **Round-trip per ₹1L notional** | ~**₹215** (0.22%) | ~**₹50** (0.05%) | ~**₹25** (0.02%) |

Hence the script uses **0.25% round-trip per leg** as a conservative average that covers delivery-equity entries on the long leg plus futures on the short leg (futures leg is much cheaper).

## Circuit filters — real risk for pair trades

NSE enforces daily price bands per stock:
- Group A / F&O: typically ±10% or ±20%
- Group B: ±5% or ±10%

If one leg hits its circuit limit intraday while the other does not, the pair becomes **un-hedgeable until the next session**. Common mid-cap F&O names can trip lower circuits during panic. Ensure stop-loss logic considers this — a wide z-score extension can be caused by a one-sided circuit, not a genuine fundamental divergence.

## SEBI disclosure requirements

Short-selling disclosures are aggregated and published by NSE in daily SLBM and block-deal reports. Retail traders do **not** need to file individual short-sale disclosures for cash intraday shorts, but institutional / FPI trades must. For compliance purposes, retain broker contract notes.

## Summary cheat-sheet

1. Prefer stock-futures for the short leg whenever possible (positional, cheaper costs).
2. If short leg is not in F&O, restrict the trade to intraday cash.
3. Keep a ~25% margin buffer above the minimum (for MTM swings and circuit risk).
4. Factor 0.25% round-trip cost per leg when evaluating the edge of a pair trade.
5. Pre-expiry weeks (T-3 to T-1) often see elevated volatility — avoid entering new pair trades in the last week of the F&O expiry.
