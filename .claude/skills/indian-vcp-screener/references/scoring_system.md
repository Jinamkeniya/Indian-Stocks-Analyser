# VCP Screener — Scoring System

## Composite weights (0–100)

The **composite score** is a weighted sum of five sub-scores, each normalized to **0–100**:

| Component | Weight | Role |
|-----------|--------|------|
| Trend Template | **20%** | Stage 2 / Minervini seven-condition alignment |
| VCP pattern | **30%** | Quality of successive contractions, tightness, duration |
| Volume | **15%** | Dry-up vs 50-day average; decline through the base |
| Pivot proximity | **20%** | Distance to pivot; optional volume-confirmed breakout |
| Relative strength | **15%** | Weighted RS vs **Nifty 50** |

Formula:

`composite = 0.20×TT + 0.30×VCP + 0.15×VOL + 0.20×PIV + 0.15×RS`

## Sub-score behaviour (summary)

### Trend Template (0–100)

Each of the seven conditions contributes equally when **passed** (~14.29 points each). All seven must pass for `pass: true` in machine output; partial passes still produce a partial score.

### VCP pattern (0–100)

Blends:

- **Number of contractions** (more, up to five, is better within the pattern definition).  
- **Tightness**: ratio of the **last** leg range to the **first** in the chain (smaller ratio → higher score).  
- **Duration**: bar span of the chain (moderate reward—avoids one-bar noise).

### Volume (0–100)

Combines **ratio of last-contraction average volume to 50-day average** with whether volume **fades** into the last contraction versus earlier legs.

### Pivot proximity (0–100)

Rewards being **close** to the pivot (especially within a few percent **below** it). Adds a **breakout boost** when price is **above** the pivot and **volume** exceeds ~**1.25×** the 50-day average.

**Risk %** (reported separately) is:

`(entry − stop) / entry × 100`  

using the latest close as **entry** and the structural **stop** from the VCP leg. It is **not** a target or reward metric.

### Relative strength vs Nifty 50 (0–100)

Period returns (stock vs index) at **63d (40%)**, **126d (30%)**, **189d (20%)**, **252d (10%)**. For each leg, **RS ratio = stock return ÷ Nifty return** (guarded when index return is near zero). Ratios **above 1** mean outperformance on that window. The sub-score maps the **weighted average ratio** into 0–100.

## RS rank in reports

**RS rank** is assigned **across all candidates** that completed scoring in the run: **1** = highest **RS sub-score** in that batch. It is **not** an exchange-wide rank.

## Interpretation bands (heuristic)

| Composite | Interpretation |
|-----------|----------------|
| **75–100** | Strong alignment across trend, pattern, volume, pivot, and RS—**still** requires chart and fundamental confirmation. |
| **55–74** | Usable idea list; check failed/partial components in JSON. |
| **35–54** | Mixed; often missing VCP quality, volume dry-up, or RS. |
| **< 35** | Typically not a priority VCP candidate under this rubric. |

These bands are **descriptive**, not predictive. Indian-specific risks (INR moves, global flows, stock-specific circuits, and event risk) can override technical scores quickly.

## Using results responsibly

- Treat output as a **ranked watchlist**, not recommendations.  
- Cross-check **earnings dates**, **corporate actions**, and **liquidity at the intended position size**.  
- Align stops with **your** risk per trade; the structural stop is only one input.
