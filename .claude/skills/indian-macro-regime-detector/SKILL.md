---
name: indian-macro-regime-detector
description: Detect the current structural macro regime of the Indian market across a 1-2 year horizon by analyzing 6 cross-asset components (equity concentration, yield-curve shape, credit stress, size factor, equity-bond relationship, sector rotation). Classifies into one of 5 regimes (Concentration, Broadening, Contraction, Inflationary, Transitional) and recommends positioning bias, exposure level, and risk posture. Use for medium-term strategic positioning (not intraday/tactical) — complements `indian-sector-analyst` (short-term sector rotation) and `indian-market-top-detector` (tactical top risk).
---

# Indian Macro Regime Detector

## Overview

Identify the **structural macro regime** of the Indian market across a 1-2 year horizon using cross-asset signals. Unlike `indian-sector-analyst` (which measures short-term sector rotation) or `indian-market-top-detector` (which scores tactical top risk over weeks), this skill answers the strategic question: **"What type of market are we in and what posture is appropriate for the next 12-24 months?"**

## When to Use

Invoke this skill when the user asks:
- "What macro regime are we in?" / "Are we in a risk-on or risk-off phase?"
- "Should I be aggressive or defensive over the next 1-2 years?"
- "Is this a concentration market or a broadening market?"
- "How should I position structurally for the medium term?"
- As the strategic framing for portfolio reviews (Phase 3 of `indian-portfolio-analyzer` workflow)
- As the "Regime" layer in the `indian-investment-advisor` workflow (Phase 2)

## The Five Macro Regimes

See `references/regime_framework.md` for full definitions. Summary:

| Regime | Description | Typical Duration | Exposure Bias |
|--------|-------------|------------------|--------------|
| **Concentration** | A few mega-caps (Reliance, HDFC Bank, TCS, ICICI) carrying the index; breadth narrow | 6-18 months | 50-70% equity; favor large-cap quality |
| **Broadening** | Broad-based rally with mid/small-caps outperforming; risk-on rotation | 12-24 months | 80-95% equity; favor mid-cap + cyclicals |
| **Contraction** | Falling breadth, widening credit spreads, cyclicals lagging defensives; bear / late-cycle | 6-18 months | 30-50% equity; defensives, cash, gold |
| **Inflationary** | Commodity leadership, widening 10Y-2Y G-Sec spread, INR weakness, RBI tightening bias | 6-24 months | 60-75% equity; energy, metals, select FMCG |
| **Transitional** | Mixed signals between regimes; uncertain phase (often precedes a regime change) | 3-9 months | 50-70% equity; flexible, raise cash |

## The Six Components

All computed from free Indian market data via `_shared/nse_data_client.py`. See `references/components.md` for formulas.

1. **Equity Concentration**: Nifty 50 Equal Weight vs Nifty 50 (cap-weighted) ratio — rising ratio = broadening; falling = concentration
2. **Yield Curve**: India 10Y − 3M (or 10Y − 2Y) G-Sec spread — flattening = contraction risk; steepening = recovery
3. **Credit Stress**: AAA corporate bond spread over G-Sec; flag rising spreads as distress signal (qualitative CRISIL index proxy when hard data unavailable)
4. **Size Factor**: Nifty Smallcap 250 / Nifty 50 ratio — rising = risk-on; falling = risk-off
5. **Equity-Bond Correlation**: 90-day rolling correlation between Nifty 50 and Indian 10Y G-Sec bond index — positive correlation in inflationary regimes, negative in normal regimes
6. **Cyclical-Defensive Rotation**: (Nifty Auto + Consumer Durables) / Nifty FMCG — rising = risk-on (cyclicals leading); falling = risk-off

## Workflow

### Step 1: Fetch Data

Run the detector script. It fetches 400 days of data for all required series:

```bash
python3 .claude/skills/indian-macro-regime-detector/scripts/macro_regime_detector.py \
  --output-dir reports/
```

Optional flags:
- `--lookback-days 400` — history window (default 400)
- `--json` — also emit JSON alongside Markdown
- `--threshold-preset conservative|balanced|aggressive` — threshold sensitivity (default `balanced`)

### Step 2: Component Scoring

Each component is scored −2 to +2:
- +2 = strongly risk-on / bullish
- +1 = mildly risk-on
-  0 = neutral
- −1 = mildly risk-off
- −2 = strongly risk-off

Scoring logic per component is defined in `references/scoring_rules.md`.

### Step 3: Regime Classification

A composite score and the signature of individual component scores map to one of the 5 regimes. See `references/regime_framework.md` for the mapping table.

### Step 4: Report

Markdown report at `reports/macro_regime_YYYY-MM-DD.md` contains:
1. **Executive Summary**: current regime, confidence level, prior regime (if any)
2. **Component Breakdown**: 6 components with values, scores, and 1-2 sentence interpretation
3. **Regime Characteristics**: what this regime means historically
4. **Positioning Bias**: equity %, sector tilts, quality vs growth, large vs small, hedging
5. **Watch List**: what would change the regime (regime-change triggers)
6. **Historical Context**: last 3 regime transitions (if available in history)

After saving, email via `scripts/send_report_email.py`.

## Limitations

- **Not tactical**: will not catch 5-15% corrections that don't signal a regime change
- **Data latency on credit spreads**: CRISIL Composite Bond index / corporate bond data is not directly available via free APIs — the credit component uses proxy signals (banking sector vs Nifty relative performance, India VIX spike durations)
- **G-Sec data**: 10Y-2Y spread requires yield series from yfinance `^INDG10YR` / `^INDG02YR`; if unavailable, falls back to a 3M-10Y approximation using GOVRATEGS.NS-style proxies with clear warnings
- **Small-cap series**: Nifty Smallcap 250 (`NIFTYSMLCAP250.NS` on yfinance) needed; if unavailable, uses Nifty Midcap 100 / Nifty 50 as partial proxy

## Conventions

- All prices and amounts in INR
- All indices via NSEDataClient (openchart / yfinance)
- Report format: English, Markdown, saved to `reports/`
- No API key required

## Resources

| Resource | Purpose |
|----------|---------|
| `scripts/macro_regime_detector.py` | Main CLI |
| `references/regime_framework.md` | Five regimes, characteristics, transitions |
| `references/components.md` | 6 components, formulas, data sources |
| `references/scoring_rules.md` | Threshold tables per component |
| `references/positioning_playbook.md` | Exposure / sector / size bias per regime |
