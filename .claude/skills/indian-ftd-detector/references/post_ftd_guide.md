# Post-FTD Monitoring — Indian Market Context

Use this guide **after** a valid FTD is identified on **Nifty 50** and/or **Nifty Bank**. It complements the machine output from `post_ftd_monitor.py` (distribution count, invalidation, power trend, quality score).

## Distribution days

A **distribution day** (CAN SLIM-style, as implemented) is a session where:

- **Close** is **below** the prior close, **and**
- **Volume** is **above** the prior session.

These days suggest **professional selling into strength**. Cumulative distribution **after** the FTD matters more than random noise **before** the low.

### Failure rates (qualitative)

- **0–2** distribution days in the first couple of weeks after a FTD: **common** in **healthy** rebounds; trend follow-through more likely **if** highs are **recovered** in an orderly way.
- **3–4** days: **caution** — start **tightening** stops; favour **index** vs **single-stock** heroes until **breadth** confirms.
- **5+** days: treated in this skill as **distribution fail** — historically **fragile** follow-through; **cut** aggressive adds and wait for a **new** setup or **retest** of the low.

This is a **heuristic**, not a calibrated probability table for Nifty.

## Invalidation

**Close below the FTD session low** is the **hard** structural fail for the **FTD-as-signal** thesis on that cycle. After invalidation:

- **Do not** average down solely “because FTD happened once.”
- Reset to **NO_SIGNAL** / new **correction** logic on future data.

## Power trend conditions (implementation)

**Power trend** (for reporting) is **active** when, on the latest bar:

1. **21-period EMA** > **50-period SMA**
2. Both **21 EMA** and **50 SMA** are **rising** vs the prior bar
3. **Last close** > **21 EMA**

When active, **trend** models prefer **holding** core exposure and **buying** **pullbacks** to the rising **21 EMA** rather than fighting the tape. When inactive, favour **smaller** size and **faster** profit-taking.

## Success vs failure patterns (India)

**Success patterns**

- **Breadth** expands (advance–decline improves); **Bank Nifty** and **Nifty** **confirm** each other within a **short** lag.
- **Rupee**, **crude**, and **US yields** **stabilise** or turn **tailwind** for local multiples.
- **Follow-on** sessions show **higher lows**; distribution **stalls** after 1–2 mild days.

**Failure patterns**

- **Leadership** **narrows** to a **handful** of names while the index **grinds**.
- **Repeated** distribution clusters **without** new **highs**.
- **Macro shock** (geopolitics, rates, banking) **overrides** technical repair.

## Exposure ramp-up phases

Aligning with the skill’s **quality score** bands (0–100):

| Score | Suggested strategic equity band |
| ----- | -------------------------------- |
| 80–100 | 75–100% |
| 60–79 | 50–75% |
| 40–59 | 25–50% |
| <40 | 0–25% |

**Phased ramp** (process, not advice):

1. **FTD print** — **probe** size only; **define** invalidation (FTD low).
2. **Power trend on** + **low distribution** — **add** in **steps** toward the **target** band.
3. **Distribution builds** or **invalidation** — **pause** adds; **reduce** toward the **lower** band of your personal risk plan.

Always pair with **liquidity**, **drawdown tolerance**, and **non-equity** hedges outside this skill.

## IST and reporting

Post-FTD monitoring uses the **same** EOD series as the FTD detector. Report headings and filenames use **IST** for consistency with Indian session planning.
