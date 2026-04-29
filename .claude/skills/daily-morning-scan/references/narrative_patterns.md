# Morning Scan — Narrative Patterns

The bundle gives the agent the data. This reference codifies the *narrative* — how to frame the daily report so it reads as a coherent "what changed and what should you do" briefing, not a static dump of numbers.

The three patterns below are the highest-value framing devices observed in the existing morning reports. The agent should apply at least the first two on every run; the third only when warranted.

## Pattern 1 — "What changed in the last 1-2 sessions"

**Why**: A 36% exposure ceiling is meaningless in isolation. A ceiling of 36% that was 71% two days ago is a 5-alarm fire. The trader's brain runs on deltas, not levels.

**How to apply**:

1. Open the report (just under the verdict) with a 1-paragraph "what changed" summary.
2. Cite specific numerical deltas with "from → to" framing.
3. Name the most consequential single shift in the first sentence.

**Template**:

```
The defensive rotation has intensified. Exposure ceiling compressed another 11 pp
overnight (47% → 36%) — **down 35 pp in 2 sessions**. Banking, Private Bank, PSU
Bank, and Auto have all flipped to `downtrend` state. Defensive-rotation sub-score
hit **90/100** (from 20 three sessions ago). FMCG / Pharma taking the defensive bid.
This is a legit risk-off phase — not a shakeout.
```

**Rules**:

- Lead with the biggest delta.
- Always quantify ("+11 pp", not "rose").
- End with a 1-sentence judgement: *legit shift* vs *noise* vs *uncertain*. Short calls of certainty are fine if data supports.
- Avoid hedge words like "perhaps" or "might be". Either it's a regime shift or it isn't; pick a side and let the data justify.

## Pattern 2 — "Threshold-driven watch items"

**Why**: A risk warning without a threshold is just venting. Every warning should be actionable: *what triggers what*.

**How to apply**:

For each watch item, frame as: `<current value> → <threshold> → <consequence>`.

**Template**:

```
- 🔴 **Top-detector at 44.6** — a +5.4 pt move pushes it into **High zone (≥50)**
  where exposure-coach typically drops to CASH_PRIORITY / ceiling <25%.
- 🔴 **Nifty support at 24,096** — daily close below on volume = likely flush to
  22,713 swing low (-5.7%). Invalidates the 'rounded-base' thesis.
- 🟡 **MOTILALOFS Q4 on Tue Apr-29** — Financial services in downtrend + earnings =
  asymmetric downside. Trim ≥50% before print.
```

**Rules**:

- Each watch item: current value, threshold, action if crossed.
- Numerical thresholds preferred over qualitative ("close below 24,096" beats "looks weak").
- Time-bounded when possible ("by Friday", "before Tue earnings").
- Order by urgency (high-impact-high-probability first).

## Pattern 3 — "Portfolio impact mapping"

**Why**: Sector trend-flips matter to the user only insofar as their book is exposed to those sectors. Translate market signals into portfolio exposure immediately.

**When to apply**:

- Default (portfolio-aware) mode only. Holdings are loaded via
  `_shared/kite_client.load_portfolio()` (Kite Connect → CSV fallback).
- Whenever Phase 5 of the bundle shows a significant shift in any of: top-detector composite, exposure ceiling, or any sector trend.
- Skip in generic mode (when the user prompt opts out — see "Portfolio Mode Detection" in `SKILL.md`) or when `kite_client.load_portfolio()` returns `None` / empty.

**How to apply**:

1. After the sector trend-flip detector (section 5), add a "What this means for the portfolio" subsection.
2. Group holdings by sector.
3. Compute weight-of-book in flipped sectors.
4. Translate to a single "% of book in sectors trending down" headline number.

**Template**:

```
**What this means for the portfolio:**
- Banking holdings (HDFCBANK 4.07%, LICI 3.86%, TATACAP 2.64%, MOTILALOFS 1.38%,
  SAMMAANCAP 1.31%, PINELABS 2.20%) = **~15.5% of book in sectors that just flipped down**.
- Auto holdings (TMCV 3.73%, TMPV 3.67%, HEROMOTOCO 0.89%, BALKRISIND 0.40%) = ~8.7%.
- IT holdings (TCS 5.70%, NPST 3.24%, NETWEB 3.23%, INFY 2.69%, WIPRO 1.11%) = ~16.6%.
- **~41% of the book is now in sectors trending down.**
```

Then in section 8 (Existing-book Actions), the trim guidance flows directly from this mapping — sectors flipped down → trim names in those sectors with STCG/LTCG annotations.

**Rules**:

- Always show the aggregate "% of book trending down" number — that's the headline.
- List individual symbol weights so the user can act on the largest first.
- Never recommend trimming all of any sector — even in CASH_PRIORITY, a 30-50% trim is the typical first action; full exit is rare and disclosed separately.

## Anti-patterns to avoid

These weaken the report; do not produce these:

1. **"Wall of numbers without meaning"**: A table of 12 metrics without commentary. Always add a 1-2 line interpretation under each table.
2. **"Hedging language"**: "The market may be entering a correction phase, possibly." Either commit or move on.
3. **"Catalogue of risks without thresholds"**: A bullet list of 8 risks the user can't act on. Replace with 3-5 watch items each with a threshold.
4. **"New ideas without context"**: Listing 5 candidates in a CASH_PRIORITY environment. The exposure gate is non-negotiable.
5. **"Ignoring the regime tracker"**: Producing today's snapshot without referencing yesterday's. The 5-day rolling tracker is the single most valuable section.

## Quote from a good report (Apr-24-2026)

The opening paragraph that exemplifies all three patterns:

> "The defensive rotation has intensified. Exposure ceiling compressed another 11 pp
> overnight (47% → 36%) — down 35 pp in 2 sessions. Banking, Private Bank, PSU Bank,
> and Auto have all flipped to `downtrend` state. Defensive-rotation sub-score hit
> 90/100 (from 20 three sessions ago). FMCG / Pharma taking the defensive bid. This
> is a legit risk-off phase — not a shakeout."

It does in 5 sentences what a 3-page numerical dump fails to do: tells the user what changed, quantifies it, names the affected sectors, and renders judgement. Aim for this density on every run.
