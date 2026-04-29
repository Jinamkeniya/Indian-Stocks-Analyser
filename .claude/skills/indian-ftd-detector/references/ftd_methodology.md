# Follow-Through Day (FTD) Methodology — Indian Benchmarks

This note adapts William O’Neil’s **Follow-Through Day** concept to **Nifty 50** and **Nifty Bank** (Bank Nifty proxy). It is a **benchmark timing** framework, not a guarantee of macro or portfolio lows. All levels are in **index points**; timestamps for reporting use **IST**.

## Core idea

After a meaningful decline, the market often tries to bottom in **phases**:

1. **Correction** — selling exhausts into a **swing low**.
2. **Rally attempt** — the first few sessions off the low: fragile, news-driven.
3. **FTD window** — typically **days 4–10** after the swing low; a **strong up day on rising volume** suggests institutions may be absorbing supply.

A valid FTD is **not** a standalone buy signal; it is a **permission slip** to start **testing** exposure with strict **invalidation** and **distribution** rules.

## Correction detection (this skill)

For each index, a **qualifying correction** requires:

- **Drawdown** from the swing **high close** to the subsequent **swing low** of at least **3%**.
- At least **three** sessions during that leg where **close < prior close** (“down days”).

Swing structure is inferred over the recent history window (see script defaults). Shallow pullbacks or one-day gaps do **not** qualify; the goal is to avoid false FTDs after noise.

## Rally attempt (days 1–3 after swing low)

**Day 1** = first session **after** the bar identified as the swing low (implementation counts **trading days since** that low).

During days **1–3**, rallies are often **weak or whippy**. O’Neil’s discipline treats this as **too early** for a FTD; the focus is **survival** of the low, not aggressive sizing.

## FTD window (days 4–10)

A **candidate FTD** session must (for that index):

- Gain **at least 1.25%** from the **prior close** (implementation tiers: **1.5%** strong, **2%** excellent).
- Show **volume greater than the prior session** (same index).

The **first** session in the window that meets these rules is stored as the FTD for that cycle. If no session qualifies by day **10**, the machine marks **rally failed** for that setup (new lows or a fresh cycle can reset logic on future bars).

## Dual-index confirmation (India)

**Nifty 50** captures broad risk assets; **Bank Nifty** reflects credit, rates, and crowded domestic flows. When **both** print a valid, **non-invalidated** FTD in the same broad regime, **dual confirmation** is flagged—historically a **higher-confidence** (not infallible) signal for **systematic** dip-buyers.

Divergence (one index FTD, the other not) is common; treat it as **partial** confirmation and lean on **post-FTD** health (distribution, power trend).

## Invalidation

If **any** later close finishes **below the FTD session’s low**, the FTD structure for that cycle is treated as **invalidated**—risk of failed bounce rises; reduce optimism and revisit levels.

## Historical Indian examples (illustrative)

These are **narrative** parallels for study, not backtested entries from this script:

### March 2020 (COVID crash)

- Brutal **gap-and-go** decline; a **violent** snapback with **massive** participation.
- Lesson: the **first** strong up days can be **day 2–3** emotionally, but **sustained** follow-through and **breadth** mattered for confidence; many systematic FTD definitions still use **days 4–10** to filter **dead-cat** risk.

### June 2022 local low

- After **rate** and **FII** pressure, benchmarks **stabilised** with **clustered** rebound days; **Bank Nifty** often lagged or led depending on **HDFC twins** and **rate** view.
- Lesson: **dual-index** alignment was **not** always simultaneous; **staggered** FTDs favoured **phased** exposure.

### March 2023 banking stress scare

- **Shock** → **relief** rip; **volume** signatures and **policy** response dominated.
- Lesson: **news** can **truncate** or **extend** windows; **invalidation** below the FTD low was the **clean** risk cut for tape readers.

## Usage discipline

- Prefer **end-of-day** cash index data for this methodology; intraday spikes can **fake** “FTD-like” prints.
- Combine with **breadth**, **FII/DII**, and **global** risk (this skill does not fetch those automatically).
- **English** outputs only for reports and assistant narration.
