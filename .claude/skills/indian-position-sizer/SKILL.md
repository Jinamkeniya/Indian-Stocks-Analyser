---
name: indian-position-sizer
description: Calculate risk-based position sizes for Indian stock trades (NSE/BSE) using Fixed Fractional, ATR-based, and Kelly Criterion methods. Applies portfolio constraints and outputs share count with INR values. Use when user needs position sizing for Indian stocks, wants to calculate how many shares to buy, or needs risk management calculations in INR.
---

# Indian Position Sizer

## Overview

Calculate risk-based position sizes for long stock trades on NSE/BSE using Fixed Fractional, ATR-based, and Kelly Criterion methods. Apply portfolio constraints (max position %, max sector %) and identify binding constraints. All calculations and reports use INR.

## When to Use

- User wants to know how many shares to buy for an Indian stock
- User needs risk-per-trade calculations in INR
- User wants Kelly Criterion budget allocation for Indian portfolio
- After screening skills identify candidates and entry/stop levels are known

## Workflow

### Step 1: Gather Trade Parameters

Collect from user or upstream skill output:
- Account size (INR)
- Entry price and stop-loss price (for Fixed Fractional / ATR mode)
- OR win rate, average win, average loss (for Kelly mode)
- Optional: sector name, current sector exposure, max position %, max sector %

### Step 2: Run Position Sizer

```bash
# Fixed fractional (1% risk)
python3 .claude/skills/indian-position-sizer/scripts/position_sizer.py \
  --account-size 1000000 --entry 2450 --stop 2380 --risk-pct 1.0

# ATR-based
python3 .claude/skills/indian-position-sizer/scripts/position_sizer.py \
  --account-size 1000000 --entry 2450 --atr 45 --atr-multiplier 2.0 --risk-pct 1.0

# Kelly criterion (budget mode)
python3 .claude/skills/indian-position-sizer/scripts/position_sizer.py \
  --account-size 1000000 --win-rate 0.55 --avg-win 8.5 --avg-loss 5.0

# With constraints
python3 .claude/skills/indian-position-sizer/scripts/position_sizer.py \
  --account-size 1000000 --entry 2450 --stop 2380 --risk-pct 1.0 \
  --max-position-pct 10 --max-sector-pct 25 --sector Banking
```

### Step 3: Interpret Results

Present the sizing recommendation with:
- Recommended share count
- Position value in INR
- Risk per trade in INR and as % of account
- Which constraint is binding (if any)
- F&O lot size note (if applicable)

## Output

Reports saved to `reports/position_sizer_YYYY-MM-DD_HHMMSS.{json,md}`.

## Resources

- `scripts/position_sizer.py` -- Main calculator
- `references/sizing_methodologies.md` -- Method descriptions and guidelines
