---
name: indian-scenario-analyzer
description: Analyzes a news headline and produces an 18-month Base / Bull / Bear scenario outlook tailored to the Indian market (NSE/BSE). Classifies the event (RBI MPC, SEBI regulation, Union Budget, GST Council, geopolitics/crude, earnings, corporate action), traces 1st/2nd/3rd-order effects through Indian sectors, and proposes 3–5 NSE stocks per side (positive / negative) with entry trigger, invalidation level, and time horizon. Fully WebSearch / WebFetch driven — no paid APIs required. Use when the user says "scenario analysis", "what-if <headline>", "18-month outlook", or "impact of <event> on Indian markets".
---

# Indian Scenario Analyzer

## Overview

Produces a structured 18-month scenario analysis for the Indian equity market starting from a single news headline. The output includes three probability-weighted scenarios (Base, Bull, Bear), traced through first-, second-, and third-order effects across Indian sectors, and concludes with a watchlist of positively and negatively affected NSE stocks.

The analysis is self-contained in one pass (no subagents); it leans on structured references for event patterns, sector sensitivity, and scenario playbooks tuned to India, combined with WebSearch / WebFetch to gather the last 14 days of context.

## When to Use

- "Run a scenario analysis on [headline]"
- "What's the 18-month outlook if [event]?"
- "How does [RBI rate hike / crude spike / budget change / SEBI rule] affect Indian equities?"
- "Impact of [geopolitical event] on Nifty / BankNifty / sectors"

## Prerequisites

- Tools: WebSearch, WebFetch, Read, Write
- No API keys
- No subagents required (self-contained in single turn)

## Architecture

```
┌────────────────────────────────────────────────────────────┐
│ Phase 1 — Understand the headline                          │
│   • Extract entities, numbers, actions                     │
│   • Classify event type (7 categories)                     │
│   • Load matching references                               │
│                                                            │
│ Phase 2 — Gather evidence                                  │
│   • WebSearch last 14 days of related headlines            │
│   • WebFetch 2–3 primary sources (RBI, SEBI, NSE, ET, BL)  │
│   • Check market-reaction precedents                       │
│                                                            │
│ Phase 3 — Build scenarios                                  │
│   • Base (most likely) — 45–65%                            │
│   • Bull / Bear — sum to 100%                              │
│   • Phase the 18-month timeline (0-6 / 6-12 / 12-18 mo)    │
│                                                            │
│ Phase 4 — Trace impact                                     │
│   • 1st order (direct)                                     │
│   • 2nd order (supply chain, adjacent sectors)             │
│   • 3rd order (macro, policy, FX, FII/DII)                 │
│                                                            │
│ Phase 5 — Name the stocks                                  │
│   • 3–5 positive NSE names with trigger / stop / horizon   │
│   • 3–5 negative NSE names                                 │
│                                                            │
│ Phase 6 — Self-review                                      │
│   • Check for probability bias                             │
│   • Check for missed sectors                               │
│   • Check timeline realism                                 │
│                                                            │
│ Phase 7 — Save report                                      │
│   • reports/scenario_analysis_<topic>_YYYYMMDD.md          │
└────────────────────────────────────────────────────────────┘
```

## Workflow

### Phase 1 — Understand the headline

**Extract:**
- **Entities** — company (NSE symbol), country, regulator, ministry, central bank
- **Numbers** — repo rate delta (bps), tariff / tax rate, oil price, GDP growth figure
- **Action** — hiked / cut / banned / approved / announced / defaulted

**Classify event into one of seven categories** (read `references/event_taxonomy_india.md`):

| Category | India-specific examples |
|----------|-------------------------|
| Monetary Policy | RBI MPC repo / reverse-repo / CRR / SDF decisions |
| Fiscal / Union Budget / GST | Tax slabs, capital gains, GST rate changes, capex outlay |
| Regulation / SEBI | LODR changes, F&O margin rules, FPI caps, market-structure |
| Geopolitics / Commodities | Crude, gold, middle-east, China, Russia-Ukraine, tariffs |
| Sectoral / Industry Policy | Auto PLI, semiconductor, renewables, defense, pharma |
| Corporate / Earnings / M&A | Q1-Q4 results, delistings, demergers, OFS, promoter action |
| Currency / External | USD/INR moves, FII/DII flows, trade balance, RBI FX intervention |

**Load relevant references:**

```
Read references/event_taxonomy_india.md
Read references/india_sector_sensitivity.md
Read references/scenario_playbooks_india.md
Read references/indian_macro_channels.md
```

### Phase 2 — Gather evidence with WebSearch / WebFetch

Run ~6–10 targeted searches. Examples:

- `"<event keyword>" Nifty India last 14 days`
- `"<event keyword>" site:rbi.org.in`
- `"<event keyword>" site:sebi.gov.in`
- `"<event keyword>" site:economictimes.indiatimes.com`
- `"<event keyword>" site:livemint.com`
- `"<event keyword>" site:business-standard.com`
- `"<event keyword>" site:moneycontrol.com`
- `Nifty 50 reaction "<event keyword>"`
- `FII DII flows "<event keyword>"`
- `USD INR "<event keyword>"`

Then **WebFetch 2–3 most authoritative sources**. Prefer:
1. Regulator primary source (RBI press release, SEBI circular, NSE circular)
2. Bloomberg Quint / BusinessLine / Economic Times
3. Reuters / Mint / Moneycontrol

Extract:
- Confirmed facts (what exactly happened)
- Market reaction (Nifty, BankNifty, sector indices, USD/INR)
- Analyst consensus (median brokerage view)
- Historical precedent (similar past event, if any)

### Phase 3 — Build scenarios

**Three scenarios that sum to 100%:**

| Scenario | Typical probability range | Description |
|----------|---------------------------|-------------|
| Base | 45–65% | Most likely path; consensus extrapolation |
| Bull | 15–35% | Optimistic tail; things go better than expected |
| Bear | 15–35% | Pessimistic tail; things go worse than expected |

For each scenario, describe three phases:
- **0–6 months**: immediate reaction, sector winners/losers, policy response
- **6–12 months**: follow-through effects, earnings impact, macro feedback
- **12–18 months**: structural consequences, regime change (if any)

Probability calibration tips:
- If consensus is very strong, keep Base >= 55%
- For binary outcomes (e.g., election, takeover vote), split Bull and Bear more evenly
- Do NOT put 80%+ on a single scenario unless the event is effectively settled
- Do NOT put 33/33/33 — that's abdication, not analysis

### Phase 4 — Trace 1st / 2nd / 3rd-order effects

Use `references/india_sector_sensitivity.md` as the starting matrix, then refine for the specific event.

**1st-order (direct):** which Indian sectors/companies are the proximate beneficiaries or victims? Limit to 3–5 top callouts.

**2nd-order (supply-chain / adjacent):** vendors, customers, competitors, financiers. Think: if cement price rises → cement makers benefit → but infra / real-estate margins compress → ancillary names like coal / limestone trucking drop.

**3rd-order (macro / policy / FX / flows):** how does the event ripple through RBI policy, USD/INR, FII/DII flows, G-Sec yields, government fisc? Example: crude spike → inflation up → RBI more hawkish → banks margin up short-term but credit growth slower → FPI flow lighter into India → smaller-cap names derate.

Present each order as a compact table:

```
| Sector / Theme | Direction | Magnitude (L/M/H) | Notes |
|----------------|-----------|-------------------|-------|
```

### Phase 5 — Name stocks (NSE only)

Choose 3–5 beneficiaries and 3–5 losers. For each:

- **Symbol** (NSE ticker, no `.NS` suffix unless quoting data)
- **Rationale** (1-2 sentences linking to a specific scenario / order of impact)
- **Entry trigger** (price action / fundamental event)
- **Stop / invalidation level** (price or news trigger)
- **Time horizon** (≤6 mo / 6-12 mo / 12-18 mo)

Only suggest stocks that are:
- Listed on NSE (main board, not SME)
- Liquid (ADV >= ₹5 cr preferably; soft rule)
- Free of known regulatory overhang unrelated to the scenario
- Avoid penny stocks, newly-listed IPOs under lock-in

### Phase 6 — Self-review

Before saving, ask:

1. **Probability bias check** — am I optimistic / pessimistic by temperament? Would a skeptical desk analyst challenge this?
2. **Missed sectors check** — have I covered financials, IT, auto, FMCG, pharma, metals, energy, infra? Are there obvious ones I skipped?
3. **Timeline realism** — is the 18-month phasing plausible given past precedents?
4. **Evidence sufficiency** — do my WebSearch excerpts back the claims, or am I extrapolating?
5. **Contrarian scenario coverage** — did I articulate the bear case seriously (not as a perfunctory footnote)?
6. **Macro channel completeness** — checked USD/INR, G-Sec, FII/DII, crude, gold transmission?

Add a "Self-review notes" section with explicit acknowledgment of blind spots.

### Phase 7 — Save report

Directory: `reports/` (create if missing — do not save to project root).

Filename: `reports/scenario_analysis_<topic>_YYYYMMDD.md`

Topic slug: 3–5 lowercase words separated by underscores (e.g., `rbi_rate_hike`, `crude_spike_modi`, `sebi_fpi_norms`).

## Output Format

```markdown
# Scenario Analysis — <Headline>

**Date:** YYYY-MM-DD
**Event category:** <category>
**Headline:** <original text>

---

## 1. Evidence Summary
- Key facts (3-5 bullets)
- Market reaction snapshot (Nifty, BankNifty, INR, top sector moves)
- Relevant precedent (historical analogue, if any)

## 2. Scenarios (probability-weighted, sum = 100%)

### Base Case — XX%
- 0-6 months: ...
- 6-12 months: ...
- 12-18 months: ...

### Bull Case — XX%
...

### Bear Case — XX%
...

## 3. Impact Trace

### 1st-order (direct)
| Sector / Theme | Direction | Magnitude | Notes |

### 2nd-order (adjacent)
| Sector / Theme | Direction | Magnitude | Notes |

### 3rd-order (macro / policy / FX / flows)
| Channel | Direction | Magnitude | Notes |

## 4. Positive NSE Watchlist (3-5 names)
| Symbol | Scenario | Rationale | Entry | Invalidation | Horizon |

## 5. Negative NSE Watchlist (3-5 names)
| Symbol | Scenario | Rationale | Watch | Trigger to exit | Horizon |

## 6. Self-review Notes
- Probability calibration
- Missed sectors
- Contrarian argument
- Evidence gaps

## 7. Final Recommendation
- One-sentence verdict (e.g., "Base-case favours private banks + capex infra; bear case is a USD/INR blow-off.")
- Monitoring checklist (next 3-6 weeks): specific data points to track
- Risk factors: 3-5 items to watch

---
Sources:
- [URL 1]
- [URL 2]
- ...
```

## Conventions

- **Language:** English only.
- **Stocks:** NSE-listed equities only (no ADR, no OTC).
- **Currency:** INR.
- **Time zone:** IST.
- **Horizon:** 18 months strictly (do not drift to 3-year or 5-year).
- **Probability rule:** Base + Bull + Bear = 100% exactly.
- **Reports directory:** always `reports/`; never project root.

## Limitations

- Quality depends on the freshness of WebSearch results and availability of primary sources.
- Does not fetch price data programmatically — quantitative impact magnitudes are qualitative (L / M / H).
- Single-turn analysis — no dedicated reviewer agent. The "self-review" section is the assistant's own critique; consider running `indian-stock-analysis` as a follow-up on top 1-2 picks for depth.
- Corporate-action-specific scenarios (open-offer math, delisting discount) are abbreviated — deep dive requires separate skill.

## Resources

- `references/event_taxonomy_india.md` — event classification + India-specific examples
- `references/india_sector_sensitivity.md` — event × NSE sector impact matrix
- `references/scenario_playbooks_india.md` — templates for the 7 event categories
- `references/indian_macro_channels.md` — how macro events transmit through Indian equities
