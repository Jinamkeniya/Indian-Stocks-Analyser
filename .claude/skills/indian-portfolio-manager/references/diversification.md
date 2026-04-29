# Diversification Analysis

## Herfindahl-Hirschman Index (HHI)

The HHI is the sum of squared percentage weights. For portfolio analysis we use percentage (0-100) weights so HHI values range 0–10000.

```
HHI = Σ (wᵢ %)²
```

| HHI Range | Interpretation |
|-----------|---------------|
| < 1,500 | **Low concentration** — well-diversified (>15 roughly-equal positions) |
| 1,500 – 2,500 | **Moderate concentration** — typical focused retail portfolio |
| 2,500 – 5,000 | **High concentration** — 1-2 positions dominate |
| > 5,000 | **Extreme concentration** — effectively a 1-3 stock bet |

For a 20-position equal-weight portfolio, HHI = 20 × 5² = 500 (low concentration).
For a 10-position equal-weight portfolio, HHI = 10 × 10² = 1000 (still low).
For a portfolio where one holding is 30%, HHI picks up 900 from that one position alone.

## Top-N Concentration

- **Top 5 concentration**: cumulative weight of 5 largest positions
  - Low: < 40%
  - Moderate: 40–60%
  - High: > 60%
- **Top 10 concentration**: cumulative weight of 10 largest positions
  - Low: < 55%
  - Moderate: 55–80%
  - High: > 80%

## Correlation

Compute 252-day pairwise correlation on log returns for the top 10 positions. This reveals hidden concentration — two positions in the same sector often have correlation > 0.80, meaning they function as one bet.

Flags:
- **Pair correlation > 0.85** between two top-5 positions → effectively doubled exposure
- **Average pairwise correlation > 0.65** across portfolio → sector or factor concentration
- **All Nifty-correlated (β > 1.0) positions** → no defensive ballast

## Single-Position Threshold

- **> 10%**: elevated single-position risk; watch closely
- **> 15%**: HIGH priority TRIM candidate
- **> 20%**: critical — a single-name blow-up hurts the entire portfolio

## Single-Sector Threshold

- **> 25%**: notable sector tilt
- **> 35%**: HIGH priority — sector rotation can wipe multiple percent of NAV
- **> 50%**: extreme sector bet — consider breaking into multiple names or rotating out

## Portfolio Construction Tips

- Target **15-25 core positions** (fewer → missing diversification benefit; more → diworsification / tracking error vs benchmark)
- **Max 4-5 sectors** each > 10% — balance across cyclical / defensive / growth / value
- **No more than 2 names** > 10% each
- Avoid clustering on **one theme** (e.g., entire consumption basket) even if spread across sectors
