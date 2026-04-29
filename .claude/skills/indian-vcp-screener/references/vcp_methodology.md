# Volatility Contraction Pattern (VCP) — Methodology

## Context

The **Volatility Contraction Pattern (VCP)** is associated with Mark Minervini’s trend-following approach: trade liquid leaders in **Stage 2** (markup) after a base that shows **successively tighter** price swings and **dry-up in volume** into a **pivot** (cheat area / breakout level). This skill applies the same *conceptual* checklist to **NSE cash (EQ)** data; it is not a licensed reproduction of any proprietary course material.

## Stage 2 and the Trend Template

Stage 2 assumes the stock is already in a sustained uptrend relative to long moving averages. The **Trend Template** (seven conditions) used in this repository’s calculator checks:

1. Price above the **150-day SMA**  
2. Price above the **200-day SMA**  
3. **150-day SMA** above **200-day SMA**  
4. **200-day SMA** rising over roughly **one month** (~21 trading sessions)  
5. **50-day SMA** above both **150** and **200**  
6. Price above the **50-day SMA**  
7. Price **within 25%** of the **52-week high** (approximated from available history) and **at least ~30%** above the **52-week low**  

Failures here flag names that are not in a clean Stage 2 structure for this framework.

## Base structure: volatility contraction

A VCP-style base is **not** a single random pullback; it is a sequence of **trough-to-peak** swings whose **range contracts** (each rally leg is smaller than the prior in percentage terms from swing low to swing high). In this skill:

- Swing points come from an **ATR-scaled zigzag** (noise filter).  
- **Legs** are consecutive **low → high** pairs from those pivots.  
- The screener requires **at least two** contracting legs and caps the chain at **five**.  
- **Pivot** = the high of the **most recent** contraction leg.  
- **Stop** (structural) = the **trough** of that same leg (below the pivot); position sizing must still respect personal risk and liquidity.

## Volume characteristics

Ideal bases often show:

- **Lower average volume** during contractions versus a longer baseline (e.g. **50-day average volume**).  
- **Dry-up** into the pivot (tight price action with participation fading), then **expansion** on a valid breakout.

The volume score compares contraction-segment volume to the 50-day average and rewards **declining** volume from earlier legs into the last contraction.

## Pivot proximity and breakouts

- Names **near** the pivot (small percentage distance) score higher on “actionability” for this rubric.  
- A close **above** the pivot with **volume** meaningfully above the 50-day average is treated as a **breakout-style** sign for scoring (not a guarantee of follow-through).

## Indian market (NSE) conventions

- **Session**: Prices reflect regular NSE EQ session prints from data providers; corporate actions may shift levels—verify splits/bonuses for borderline setups.  
- **Liquidity**: Prefer names with adequate **average daily value**; the screener applies a **50,000 shares / day** (20-day average) floor in Phase 1 in addition to **₹50** minimum price—tighten filters for real capital deployment.  
- **Circuit filters**: NSE **price bands** can prevent exit at theoretical stops on limit-up/limit-down days; stress-test position size and gap risk.  
- **Index universe**: **Nifty 200 / 500** improves liquidity and index coverage; smallcaps may show “clean” VCP shapes but fail execution in size.

## Limitations

- Historical OHLCV does not include **intraday** structure inside each bar.  
- The zigzag and contraction rules are **heuristic**; manual chart review remains essential.  
- **No fundamental or news filter** is applied—earnings, pledging, and sector events can invalidate purely technical pivots.
