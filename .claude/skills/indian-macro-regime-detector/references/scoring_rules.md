# Scoring Rules — Component Thresholds

## Score scale (each component)

| Score | Meaning |
|-------|---------|
| +2 | Strongly risk-on / bullish signal for the component |
| +1 | Mildly risk-on |
|  0 | Neutral / no clear direction |
| −1 | Mildly risk-off |
| −2 | Strongly risk-off |

## Threshold Presets

### Balanced (default)

| Component | −2 | −1 | 0 | +1 | +2 |
|-----------|-----|-----|-----|-----|-----|
| Equity Concentration (slope %/period) | < −1.0 | −1.0 to −0.3 | −0.3 to +0.3 | +0.3 to +1.0 | > +1.0 |
| Yield Curve level (pp) | < 0 | 0 to 0.3 | 0.3 to 0.8 | 0.8 to 1.2 | > 1.2 & rising |
| Credit Stress (VIX level + persistence) | >25 or >20d above 20 | 18-25 | 15-18 | 12-15 | < 12 |
| Size Factor (slope %/period) | < −1.5 | −1.5 to −0.5 | −0.5 to +0.5 | +0.5 to +1.5 | > +1.5 |
| Equity-Bond Correlation (90d) | > +0.3 | — | −0.3 to +0.3 | < −0.3 | — |
| Cyclical-Defensive (slope %/period) | < −1.5 | −1.5 to −0.5 | −0.5 to +0.5 | +0.5 to +1.5 | > +1.5 |

### Conservative (more sensitive to risk-off signals)

Tighten the thresholds on the risk-off side by 20%. Example: Equity Concentration slope < −0.8 already earns −2; Credit Stress VIX 20 earns −2.

### Aggressive (more tolerant to risk-on)

Loosen the thresholds on the risk-on side by 20%. Example: Size Factor slope > +1.2 earns +2; VIX 13 earns +2.

## Confidence Calibration

After computing individual scores, determine **confidence** in the regime classification:

- **High**: ≥ 4 non-zero components point the same direction (same sign or all risk-on / all risk-off)
- **Medium**: 2-3 non-zero components align; the rest are neutral or conflicting
- **Low**: Components split nearly evenly (e.g., 3 risk-on, 3 risk-off) OR very few components have non-zero scores (most are in neutral range)

Low confidence often corresponds to **Transitional** regime.

## Revisiting scores

Component thresholds above are calibrated on 2010–2024 Indian market history. They should be **recalibrated every 3–5 years** if the underlying market structure changes (e.g., if Nifty Next 50 structurally becomes more volatile than historical, the Equity Concentration proxy calibration must shift).

## Relationship to Composite Score

The sum of the 6 component scores (−12 to +12) is reported as a headline metric, but **regime classification does NOT use the composite alone**. Two regimes can have the same composite (e.g., +2 from Broadening-leaning components vs +2 from Inflationary-leaning components) but require different positioning.

The regime mapping logic uses the **pattern** of component scores:
- Inflationary: Equity-bond correlation strongly negative (score −2) + cyclical-defensive positive
- Broadening: Size + Concentration + Cyclical-Defensive all positive
- Contraction: Yield Curve ≤ 0 + Credit Stress ≤ −1 + Cyclical-Defensive negative
- Concentration: Concentration negative + Size not positive
- Transitional: None of the above patterns fire cleanly
