---
name: indian-sector-analyst
description: Analyze NSE sectoral index rotation patterns to identify market cycle phase, risk regime, and sector positioning for Indian markets. Uses Nifty sectoral indices (Bank, IT, Pharma, FMCG, Auto, Metal, Realty, Energy, Infra, PSU Bank, etc.) to score cyclical vs defensive leadership and estimate cycle phase (Early/Mid/Late/Recession). Use when user asks about Indian sector rotation, which sectors to favor, cycle positioning, or risk-on vs risk-off assessment.
---

# Indian Sector Analyst

## Overview

Fetch Nifty sectoral index performance data and analyze sector rotation patterns based on market cycle theory adapted for Indian markets. Calculate cyclical vs defensive risk regime scores, identify overbought/oversold sectors, and estimate the current market cycle phase.

## When to Use

- User asks about Indian sector rotation or which sectors to favor/avoid
- Morning market scan needs sector positioning context
- Assessing risk-on vs risk-off environment for Indian markets
- Understanding whether RBI policy, crude, INR movements favor specific sectors

## Workflow

### Step 1: Fetch Sector Data

Run the sector rotation analysis script:

```bash
python3 .claude/skills/indian-sector-analyst/scripts/analyze_sector_rotation.py
```

The script fetches Nifty sectoral index data via openchart/yfinance and calculates performance ratios, trends, and rankings.

Options:
```bash
# JSON output
python3 .claude/skills/indian-sector-analyst/scripts/analyze_sector_rotation.py --json

# Save to file
python3 .claude/skills/indian-sector-analyst/scripts/analyze_sector_rotation.py --save

# Custom output directory
python3 .claude/skills/indian-sector-analyst/scripts/analyze_sector_rotation.py --save --output-dir reports/
```

### Step 2: Load Sector Rotation Reference

Read `references/sector_rotation.md` for Indian cycle phase interpretation, RBI policy effects, and sector sensitivity to macro drivers.

### Step 3: Interpret Results

Analyze the output covering:
1. **Risk Regime** -- Cyclical vs defensive score (0-100), regime label
2. **Cycle Phase** -- Early/Mid/Late/Recession estimate with confidence
3. **Sector Ranking** -- All sectors ranked by relative strength
4. **Overbought/Oversold** -- Sectors at extreme readings
5. **Trend Summary** -- How many sectors in uptrend vs downtrend

### Step 4: Generate Positioning Recommendations

Based on cycle phase and regime, recommend:
- Which sectors to overweight/underweight
- Whether to favor growth or value
- Sector-specific catalysts or risks

## Output

Reports saved to `reports/sector_rotation_YYYY-MM-DD.{json,md}`.

## Resources

- `scripts/analyze_sector_rotation.py` -- Main analysis script
- `references/sector_rotation.md` -- Indian sector rotation knowledge base
