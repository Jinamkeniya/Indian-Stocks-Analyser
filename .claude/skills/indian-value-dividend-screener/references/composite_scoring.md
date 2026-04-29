# Composite Scoring Framework

## Weights

| Factor | Weight | What it measures |
|--------|--------|-----------------|
| Dividend Growth | 35% | Trajectory of the dividend — rising dividends = thriving business |
| Quality | 30% | Profitability (RoE) and balance-sheet strength (D/E) |
| Value | 20% | How cheap vs sector peers (P/E + P/B percentile) |
| Technical | 15% | Is price cooperating (above key MAs, near 52w high)? |

## Dividend Growth Score (0-100)

### Base score from 3-year dividend CAGR
| CAGR % | Base score |
|--------|-----------|
| < 5% | 0 |
| 5-8% | 40 |
| 8-12% | 60 |
| 12-15% | 80 |
| > 15% | 100 |

### Bonus for consistency
- Up to +10 for consecutive years paying dividends (one point per year, capped at 10)

### Worked example
ITC pays dividends every year for 20+ years, 3-year CAGR ~10%:
- Base: 60 (8-12% band)
- Consistency bonus: +10 (capped)
- Score: **70**

### Warning: special dividends / buybacks
yfinance-reported dividends may include special dividends (one-time). For most Indian companies these are rare, but if the 3-year CAGR appears unusually high (> 30%), cross-check on Screener.in for special events.

## Quality Score (0-100)

### Base score from RoE
| RoE % | Base |
|-------|------|
| < 12% | 0 |
| 12-15% | 50 |
| 15-20% | 75 |
| > 20% | 100 |

### Penalty for leverage
- D/E > 0.5: −10
- D/E > 0.75: −20 (cumulative with above)

### Worked example
TCS: RoE ~45%, D/E near zero:
- Base: 100 (> 20%)
- No penalty
- Score: **100**

Larsen & Toubro: RoE ~14%, D/E ~0.9:
- Base: 50 (12-15%)
- Penalty: −20 (D/E > 0.75)
- Score: **30**

## Value Score (0-100) — Sector Normalized

The absolute P/E and P/B vary enormously across sectors (FMCG 40+ vs cement 12-18). Comparing a cement stock's P/E to an FMCG stock's P/E is not useful. The value score is **percentile rank within sector** — how cheap is this stock vs its sector peers in our universe.

```
pe_percentile_in_sector = (# stocks in sector with lower P/E) / (sector size)
pb_percentile_in_sector = (# stocks in sector with lower P/B) / (sector size)
value_score = [(1 - pe_percentile) * 100 + (1 - pb_percentile) * 100] / 2
```

### Worked example
Suppose in the IT sector (5 stocks), our candidate has the 2nd-lowest P/E and 3rd-lowest P/B:
- PE percentile: 1/5 = 0.20 → score contrib: (1 - 0.20) × 100 = 80
- PB percentile: 2/5 = 0.40 → score contrib: (1 - 0.40) × 100 = 60
- Value score: (80 + 60) / 2 = **70**

### Edge case: small sector with few passers
If the sector has only 1-2 Stage 1 passers, percentile ranking is unstable; score defaults to 50.

## Technical Score (0-100)

Binary/additive bonuses:
- Above 200-day MA: +50
- Above 50-day MA: +25
- Within 15% of 52-week high (≥ 0.85 × 52w high): +15
- Above 52-week high (breakout): +10

### Worked example
Stock at ₹450; MA200 = ₹400; MA50 = ₹430; 52w high = ₹460:
- Above MA200: +50
- Above MA50: +25
- ₹450 / ₹460 = 0.978 > 0.85: +15
- ₹450 < ₹460 (not above 52w high): +0
- Total: **90**

## Composite

```
composite = 0.35 × divgrowth + 0.30 × quality + 0.20 × value + 0.15 × technical
```

Composite range: 0-100.

## Grades

| Composite | Grade | Interpretation |
|-----------|-------|---------------|
| 80-100 | **A** | Strong conviction — all four factors aligned; size-up candidates |
| 65-79 | **B** | Good quality — one factor mildly weak; good portfolio additions |
| 50-64 | **C** | Acceptable — multiple weaknesses; size-down / monitor only |
| < 50 | **D** | Marginal — usually filtered out of top report |

## Tuning the Composite

If the user prioritizes **yield / income**, increase DivGrowth weight:
- 50% DivGrowth, 25% Quality, 15% Value, 10% Technical

If the user prioritizes **value hunting** (deep-value tilt):
- 25% DivGrowth, 25% Quality, 35% Value, 15% Technical

If the user prioritizes **entry timing**:
- 30% DivGrowth, 25% Quality, 15% Value, 30% Technical
