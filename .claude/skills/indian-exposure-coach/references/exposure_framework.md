# Indian Exposure Framework

## Overview

Scoring rules for **indian-exposure-coach**: normalize each Indian input to a 0–100 score, apply fixed weights, map the composite to an equity **exposure ceiling** and a **recommendation** (NEW_ENTRY_ALLOWED / REDUCE_ONLY / CASH_PRIORITY). Amounts are in **INR** where relevant; report timestamps use **IST**.

## Score scale (each component)

| Band | Meaning |
|------|---------|
| 0–30 | Bearish / risk-off for that dimension |
| 31–50 | Cautious / neutral |
| 51–70 | Constructive |
| 71–100 | Bullish / supportive for exposure |

## Component definitions

### Sector score (indian-sector-analyst)

- Primary source: `groups.score` (0–100) from sector rotation JSON.
- Reflects cyclical vs defensive relative strength (Nifty sectoral indices).

### Regime score (derived from same sector JSON)

Mapped from `groups.regime` text:

| Regime label (sector analyst) | Regime score |
|-------------------------------|--------------|
| strong risk-on | 92 |
| risk-on | 78 |
| balanced | 52 |
| defensive tilt | 32 |
| strong risk-off | 12 |
| incomplete data | *treated as missing* |

### Breadth score (breadth-chart-analyst JSON)

- If `breadth_score` or `composite_score` is present, use it (clamped 0–100).
- Else derive from `breadth_200ma` (% Nifty names above 200DMA-style breadth): higher % → higher score, with penalty if `dead_cross` is true and small adjustment from `breadth_8ma` (overbought / oversold).

### Top risk score (indian-market-top-detector)

- The detector’s `scorer.composite_score` is **higher when topping risk is higher**.
- Exposure coach stores **top_risk_score = 100 − composite_score** (clamped), so a **higher** top_risk_score is **better** for new entries.
- If `top_risk_score` is already present in JSON, it is used as-is.

### FTD score (indian-ftd-detector)

- Prefer `summary.quality_score_conservative_min`, else the minimum of `post_ftd_health.nifty` / `bank_nifty` `quality_score`.
- Higher post-FTD quality → higher score (more constructive for follow-through positioning).

### FII/DII score (flow file)

**Net flows in INR crore** (single session or latest available — be consistent run-to-run):

| FII net (₹ Cr) | Baseline interpretation |
|----------------|-------------------------|
| ≥ +500 | Strong foreign buying |
| +100 to +500 | Net buying |
| −100 to +100 | Neutral |
| −500 to −100 | Net selling |
| < −500 | Heavy selling |

**DII adjustment (floor / stabiliser):**

- Large positive DII net (e.g. ≥ ₹3,000 Cr) adds up to +12 points; moderate buying adds a smaller bump.
- Heavy DII selling subtracts.
- When FII is materially negative but DII is strongly positive, apply a **floor** so the flow score does not collapse solely on FII (domestic bid support).

Optional explicit fields: `fii_dii_score` (0–100), or `flow_direction` in {`strong_buying`, `buying`, `neutral`, `selling`, `strong_selling`}.

## Composite weights

| Component | Weight | Rationale |
|-----------|--------|-----------|
| Sector | 25% | Primary Indian rotation / leadership signal |
| Top risk | 20% | Downside / late-cycle protection |
| Breadth | 15% | Nifty participation |
| FII/DII | 15% | Foreign + domestic flow |
| Regime | 15% | Risk-on vs defensive label from sector analyst |
| FTD | 10% | Short-term structure after follow-through |

**Critical inputs** (if missing, composite gets a **−10 point haircut per missing** critical): `sector`, `top_risk`, `breadth`.

Missing non-critical inputs are omitted from the weighted average (weights renormalise on available components).

## Exposure ceiling mapping

| Composite (after haircuts) | Exposure ceiling |
|----------------------------|------------------|
| 80–100 | ~90–100% |
| 65–79 | ~70–89% |
| 50–64 | ~50–69% |
| 35–49 | ~30–49% |
| 20–34 | ~10–29% |
| 0–19 | ~0–9% |

Exact mapping is implemented in `scripts/calculate_exposure.py`.

## Recommendation thresholds

### CASH_PRIORITY

- Composite < 30, **or**
- `top_risk_score` < 25 (very late-cycle / high top-risk reading after inversion)

### REDUCE_ONLY

- Composite < 50, **or**
- `top_risk_score` < 40, **or**
- Two or more **critical** inputs missing

### NEW_ENTRY_ALLOWED

- Otherwise (composite ≥ 50, top_risk_score ≥ 40, and fewer than two critical misses)

## Bias rules (Indian sectors)

Bias is **GROWTH**, **VALUE**, **DEFENSIVE**, or **NEUTRAL**, using leadership from sector **ranking** and regime:

| Leadership examples (Nifty sector names) | Bias |
|------------------------------------------|------|
| IT, Auto, Media | GROWTH |
| Bank, Fin Service, Metal, Energy, Infra, Realty, PSU Bank | VALUE |
| FMCG, Pharma, Healthcare | DEFENSIVE |

Regime override: **strong risk-off** or clear **defensive tilt** → bias skews **DEFENSIVE**. Strong FII/DII score with risk-on regime can skew **GROWTH**; very weak flows skew **DEFENSIVE**.

## Participation (breadth + sector)

| Label | Typical conditions |
|-------|---------------------|
| BROAD | Breadth score ≥ 50; sector uptrend count clearly ahead of downtrend; not late-cycle commodity leadership flag |
| MODERATE | Mixed breadth/sector trend |
| NARROW | Weak breadth or narrow leadership / many sectors lagging |

## Confidence

| Level | Typical case |
|-------|----------------|
| HIGH | ≥ 5 of 6 weighted components present; no critical gaps |
| MEDIUM | ≥ 3 components or at most one critical missing |
| LOW | Sparse inputs or multiple gaps |

## FII/DII JSON example

```json
{
  "fii_net_inr_crore": 1250.5,
  "dii_net_inr_crore": 2100.0,
  "as_of_date": "2026-03-27"
}
```

Field aliases accepted by the script include `fii_net_crore`, `dii_net_crore`, `net_fii_crore`, `net_dii_crore`, and nested `fii_dii` / `flows` objects.
