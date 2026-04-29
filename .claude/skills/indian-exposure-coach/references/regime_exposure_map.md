# Indian regime → exposure map

## Purpose

Baseline **risk regime** definitions for Indian equities (NSE/BSE), aligned with how **indian-sector-analyst** labels rotation (`strong risk-on` → `strong risk-off`) and how **indian-exposure-coach** maps those labels to `regime_score`. Use this reference when interpreting posture reports and when calibrating inputs from discretionary macro judgement (RBI, crude, INR).

## Regime definitions

### Risk-on

**Typical conditions:**

- Nifty 50 above its **200-day moving average** (price trend intact).
- **India VIX** below ~**15** (complacent to normal).
- **FII** net **buyers** on a sustained basis (see exposure_framework for ₹ Cr bands).
- **Broad sector participation**: cyclicals and financials participating, not only defensives.

**Baseline exposure band:** roughly **70–95%** of equity budget (subject to top-risk and breadth overrides).

**Bias:** Often **GROWTH** or **VALUE** depending on whether IT/Auto or Banks/Metals lead.

### Balanced

**Typical conditions:**

- **Mixed** signals: index near trend, VIX **15–20**, FII/DII offsetting, or sector leadership rotating without a single narrative.
- Breadth neither clearly expansive nor collapsed.

**Baseline exposure band:** roughly **45–70%**.

**Bias:** **NEUTRAL** unless ranking clearly tilts to one style.

### Defensive

**Typical conditions:**

- **India VIX** above ~**20** or rising sharply from a low base.
- **FII** net **sellers**; **DII** may cushion but not fully offset weak breadth.
- **Narrow leadership**: **FMCG**, **Pharma**, **Healthcare** outperforming while cyclicals lag (defensive rotation).

**Baseline exposure band:** roughly **25–50%**.

**Bias:** **DEFENSIVE**; favour staples, pharma, quality cash flows.

### Risk-off

**Typical conditions:**

- Nifty **below** the **200 DMA** (primary trend stress).
- **India VIX** above ~**25** (fear / event risk).
- **Heavy FII selling** and deteriorating breadth; possible credit or global spillover.

**Baseline exposure band:** roughly **0–25%**; posture engine may return **CASH_PRIORITY** if composite and top-risk agree.

**Bias:** **DEFENSIVE** + liquidity; minimise beta.

## Mapping to sector-analyst labels

| Market narrative | Typical sector-analyst regime |
|------------------|------------------------------|
| Broad cyclical rally, VIX low | strong risk-on / risk-on |
| Two-way, sector churn | balanced |
| Defensives winning, VIX elevated | defensive tilt |
| Trend broken, panic, FII exit | strong risk-off |

## RBI policy stance integration

| Stance | Typical equity impact | Exposure coach use |
|--------|------------------------|-------------------|
| **Hawkish pause** (rates high, guidance cautious) | Multiples compress; banks sensitive to curve | Lower ceiling if combined with FII outflows |
| **Dovish pivot** / easing expectations | Risk assets bid; mid/small often amplify | Can support higher ceiling **if** breadth and top-risk agree |
| **Unexpected hike** | Sharp risk-off, VIX spike | Treat as **risk-off** input; cut ceiling until breadth stabilises |

Encode RBI shocks in practice by refreshing **FII/DII**, **VIX**, and **top-detector** JSON before re-running `calculate_exposure.py`.

## Crude oil (Brent) and INR

| Shock | Typical Indian equity effect |
|-------|------------------------------|
| **Sharp crude spike** | Margin pressure for OMCs, airlines, some industrials; **INR** pressure; can lift **Energy / Metal** relatively |
| **Crude collapse** | INR tailwind possible; supports importers; watch fiscal/political second-order |
| **INR sharp depreciation** | FII outflows often accelerate; import-heavy sectors hurt |
| **INR strength** | Supports FII flows when global risk is stable |

Use these as **qualitative overrides**: if the model reads **NEW_ENTRY_ALLOWED** but crude/INR are disorderly, reduce size manually or wait for updated flows.

## Within-regime adjustments

1. **Breadth confirms regime** → no manual adjustment.
2. **Breadth diverges negatively** (index up, breadth down) → reduce effective ceiling **~10%**.
3. **Top risk elevated** (low `top_risk_score` after inversion) → follow **REDUCE_ONLY** / **CASH_PRIORITY** even if regime label is still “balanced”.
4. **Critical JSON missing** → trust **confidence LOW/MEDIUM** and default to lower gross exposure.

## Conflict resolution

When regime, breadth, and FII/DII disagree:

- Prefer **more conservative** posture.
- Do not raise exposure on **incomplete** inputs.
- Refresh **top-risk** and **breadth** after large gaps or event days.

## Related files

- `references/exposure_framework.md` — weights, FII/DII bands, recommendation cutoffs
- `scripts/calculate_exposure.py` — implementation of scores and ceilings
