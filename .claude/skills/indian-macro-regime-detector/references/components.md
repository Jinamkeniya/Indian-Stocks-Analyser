# Six Components — Formulas and Data Sources

Each component produces a value and a score (−2 to +2). All data fetched via `_shared/nse_data_client.py`.

## 1. Equity Concentration

**Measure:** Breadth of participation across the Nifty 50 constituents.

**Primary formula:**
```
Ratio(t) = NIFTY50_EQUAL_WEIGHT(t) / NIFTY_50(t)
Score = slope of Ratio over last 60 trading days
```

Rising ratio → equal-weighted index (broader) beating cap-weighted → broadening.
Falling ratio → cap-weighted (top 10 dominance) beating equal-weighted → concentration.

**Data sources:**
- Primary: `NIFTY50 EQUAL WEIGHT` via openchart / yfinance `NIFTY50EQL.NS`
- Fallback proxy: `NIFTY NEXT 50` — a rising Next 50 vs Nifty 50 also indicates participation broadening beyond the top 10

**Score mapping:**
- slope > +1.0 %/period → +2 (strong broadening)
- slope > +0.3 %/period → +1
- slope −0.3 to +0.3 %/period → 0
- slope −0.3 to −1.0 %/period → −1
- slope < −1.0 %/period → −2 (strong concentration)

## 2. Yield Curve (10Y-2Y G-Sec)

**Measure:** Term-structure shape of India sovereign debt.

**Primary formula:**
```
Spread(t) = INDG10YR(t) - INDG02YR(t)
Score from level + slope over 60 days
```

Flat or inverted curves historically precede slowdowns (credit availability tightens, bank margins compress).
Steepening curves signal recovery or reflation.

**Data sources:**
- Primary: yfinance `^INDG10YR` and `^INDG02YR` (often inconsistent; fallback needed)
- Fallback proxy: Bank Nifty relative strength vs Nifty 50 — banks suffer disproportionately when curve flattens

**Score mapping (level):**
- Spread < 0 (inverted) → −2
- 0 ≤ Spread < 0.3 → −1
- 0.3 ≤ Spread ≤ 0.8 → 0
- 0.8 < Spread ≤ 1.2 → +1
- Spread > 1.2 with rising slope → +2

## 3. Credit Stress

**Measure:** Financial-system stress level.

**Ideal formula:**
```
CorpSpread(t) = NIFTY_CREDIT_RISK_INDEX - NIFTY_G-SEC_10Y
Score from level + 60-day change
```

However, Nifty Credit Risk Index data is not reliably accessible via free APIs. We use a proxy:

**Proxy formula (implemented):**
```
Score from India VIX level + days-above-20 in trailing 60 days
```

VIX > 20 sustained = equity volatility persistence = credit-like stress signal (highly correlated historically).

**Score mapping:**
- VIX > 25 OR >20 days above 20 → −2
- VIX 18–25 → −1
- VIX 15–18 → 0
- VIX 12–15 → +1
- VIX < 12 → +2 (low complacency; watch for spike setups)

## 4. Size Factor

**Measure:** Market-cap preference (small-cap leadership = risk-on).

**Formula:**
```
Ratio(t) = NIFTY_SMALLCAP_250(t) / NIFTY_50(t)
Score = slope of Ratio over last 60 days
```

**Data sources:**
- Primary: `NIFTY SMLCAP 250` via openchart or yfinance `NIFTYSMLCAP250.NS`
- Fallback: `NIFTY MIDCAP 100` — partial proxy (still captures non-large participation)

**Score mapping:**
- slope > +1.5 %/period → +2 (small/mid leading strongly; classic risk-on)
- slope > +0.5 %/period → +1
- slope −0.5 to +0.5 %/period → 0
- slope −0.5 to −1.5 %/period → −1
- slope < −1.5 %/period → −2 (flight to large-caps; risk-off)

## 5. Equity-Bond Correlation

**Measure:** Regime signature. In normal regimes equity and bond returns are negatively correlated (bonds diversify). In inflationary regimes they become positively correlated (both re-rated on duration).

**Formula:**
```
Corr(t) = Pearson correlation between Nifty 50 daily returns
         and India 10Y G-Sec bond index (or yield, sign-flipped) daily returns,
         over trailing 90 trading days
```

**Data sources:**
- Nifty 50 returns (always available)
- Bond: GOVRATEGS.NS (government bond index) or sign-flipped `^INDG10YR` (yield up = bond down)

**Score mapping:**
- Corr < −0.3 → +1 (healthy diversification; normal regime)
- −0.3 to +0.3 → 0
- Corr > +0.3 → −2 (inflationary regime signature — stocks and bonds moving together)

## 6. Cyclical-Defensive Rotation

**Measure:** Relative strength of cyclicals vs defensives.

**Formula:**
```
Cyc(t) = (NIFTY_AUTO + NIFTY_CONSUMPTION) / 2
Def(t) = NIFTY_FMCG
Ratio(t) = Cyc(t) / Def(t)
Score = slope of Ratio over last 60 days
```

Rising ratio → cyclicals outperforming → risk-on / economic expansion.
Falling ratio → defensives outperforming → risk-off / slowdown.

**Data sources:**
- `NIFTY AUTO`, `NIFTY CONSUMPTION`, `NIFTY FMCG` (all standard NSE sectoral indices)
- Fallback (if NIFTY CONSUMPTION unavailable): use NIFTY AUTO alone vs NIFTY FMCG

**Score mapping:**
- slope > +1.5 %/period → +2 (cyclicals strongly leading; early-to-mid cycle)
- slope > +0.5 %/period → +1
- slope −0.5 to +0.5 %/period → 0
- slope −0.5 to −1.5 %/period → −1
- slope < −1.5 %/period → −2 (defensives strongly leading; late cycle / contraction)

## Composite Score

Composite = sum of 6 component scores (range −12 to +12).

- +8 to +12 → strongly broadening / risk-on
- +3 to +7 → mildly broadening
- −2 to +2 → neutral / transitional
- −3 to −7 → mildly contracting / risk-off
- −8 to −12 → strongly contracting / bearish

The regime **classification** uses the signature of individual component scores (not just the sum) — see `regime_framework.md`.
