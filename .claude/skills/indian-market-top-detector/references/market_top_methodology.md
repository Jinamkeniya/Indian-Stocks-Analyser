# Market Top Methodology (Indian Equities)

This document describes the **six-component** market-top risk model used by the `indian-market-top-detector` skill, adapted for **NSE** benchmarks (**Nifty 50**, **Bank Nifty**) and sectoral indices.

## Purpose

The model does **not** predict the exact peak. It scores **late-cycle risk** and **distribution-style behaviour** so position sizing, hedging, and cash can be adjusted before major drawdowns.

All outputs are interpretive; combine with fundamentals, policy cycle, and your own risk limits.

---

## Three Pillars

### 1. O’Neil-Style Distribution (Dual Index)

- Count **distribution days** on **both** Nifty 50 and Bank Nifty.
- A distribution day (session rule): **close down ≥ 0.2%** vs prior session **with higher volume**.
- Focus on occurrences inside a **25-trading-day** window.
- **Dual-index confirmation**: simultaneous distribution in the benchmark and the banking leg raises confidence that selling is broad, not a single-sector artefact.

See `distribution_day_guide.md` for session rules and clustering.

### 2. Sector Leadership Deterioration

- Track **leading** sectoral indices: **IT, Bank, Auto, Pharma, FMCG**.
- Measure **distance from the period high** (using available history; longer history better approximates 52-week highs).
- When **most** leaders are materially off highs, cyclical leadership is often broken—consistent with a maturing advance or top formation.

### 3. Defensive vs Offensive Rotation

- **Defensive** basket: **FMCG, Pharma, Healthcare**.
- **Offensive** basket: **Bank, IT, Auto**.
- Compare **10 / 20 / 40** session **relative returns** (equal-weight within each basket).
- Persistent **defensive outperformance** is a classic **late-cycle** rotation pattern (risk-off within equities).

---

## Six Components (0–100 Each)

Higher sub-scores mean **more topping / distribution risk** under this framework.

| # | Component | Role |
|---|-----------|------|
| 1 | **Distribution days** | O’Neil-style pressure on Nifty 50 + Bank Nifty, clustering bonus |
| 2 | **Leading sectors** | Share of key sector indices deteriorating from period highs |
| 3 | **Defensive rotation** | Defensive vs offensive relative strength |
| 4 | **Breadth divergence** | Index near highs vs optional **% above 200-DMA** breadth input |
| 5 | **Index technicals** | MA stack, lower highs, failed rallies (both indices) |
| 6 | **Sentiment** | India **VIX**, **NSE put/call** (Nifty chain), **FII** flow tilt |

---

## Composite Score

- Weighted sum → **0–100** composite (see script `scorer.py` for weights).
- **Risk zones**: Low (0–25), Elevated (26–50), High (51–75), Critical (76–100).
- Use zones as **risk-budget** guidance, not as a single trigger for all capital.

---

## Data

All inputs are pulled via **`NSEDataClient`** (`get_historical_prices`, `get_quote`, `get_india_vix`, `get_fii_dii_data`, `get_nse_put_call_ratio`). Prices in **INR**; report timestamps **IST**.

---

## Limitations

- Historical length affects **52-week** and **200-DMA** quality; use `--history-days 220+` when possible.
- **Breadth %** is often from external breadth providers; the CLI accepts `--breadth-200dma-pct` when available.
- **FII** parsing depends on NSE JSON shape; missing fields reduce sentiment contribution but do not abort the run.
