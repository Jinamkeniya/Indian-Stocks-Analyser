---
name: indian-trader-memory
description: Persistent thesis tracking for Indian equity trades (NSE/BSE). Registers trading ideas from Indian screeners (VCP, PEAD, earnings-trade-analyzer, value-dividend, pair-trade), tracks them through lifecycle (IDEA → ENTRY_READY → ACTIVE → CLOSED / INVALIDATED), attaches position-sizer output, schedules reviews, and generates postmortems with P&L, holding days, and MAE/MFE in INR. Trigger when user says "register thesis", "track this idea", "thesis status", "review due", "close position", "postmortem", or "trading journal" for Indian stocks.
---

# Indian Trader Memory

## Overview

Persistent state layer for Indian equity trades. Every screener output, every entry, every review, and every close is captured as a structured YAML thesis file. Over months and years this becomes your Indian trading journal — answering questions like:

- "What did I think when I entered TATASTEEL last April?"
- "How many VCP entries hit target vs stop this year?"
- "What's my average holding period for earnings-drift trades?"
- "Which screener produced the best CAGR on my capital over the last 2 years?"

## When to Use

- After any Indian screener produces candidates (`indian-earnings-trade-analyzer`, `indian-pead-screener`, `indian-vcp-screener`, `indian-value-dividend-screener`, `indian-pair-trade-screener`)
- Transitioning a thesis IDEA → ENTRY_READY → ACTIVE
- When attaching `indian-position-sizer` output to a thesis
- When checking which theses are due for weekly/monthly review
- When closing a trade and writing a postmortem with lessons learned

## Prerequisites

- Python 3.10+
- `pyyaml`, `jsonschema` (`pip install pyyaml jsonschema`)
- `NSEDataClient` already in `_shared/` (for post-trade MAE/MFE)
- No paid API key required

## Thesis types (Phase 1 — single-ticker only)

| Type | Abbreviation | Use |
|------|--------------|-----|
| `dividend_income` | `div` | Value-dividend screener entries, long-term |
| `growth_momentum` | `grw` | VCP, CANSLIM, trend-following entries |
| `mean_reversion` | `rev` | Pair-trade, oversold reversals, Bollinger band mean-reversion |
| `earnings_drift` | `ern` | Post-earnings momentum (earnings-trade-analyzer, PEAD) |
| `pivot_breakout` | `pvt` | Specific pivot breakout setups |

F&O / pair-trade multi-leg theses are Phase 2 and not tracked in this skill; they can be logged manually via `link_report`.

## Lifecycle

```
IDEA → ENTRY_READY → ACTIVE → CLOSED
                            ↘ INVALIDATED
```

- **IDEA** — created from a screener output. No entry yet.
- **ENTRY_READY** — you've reviewed and confirmed; limit order placed.
- **ACTIVE** — fill confirmed; actual entry price/date recorded.
- **CLOSED** — exited (stop / target / time / manual). P&L computed.
- **INVALIDATED** — thesis broke before entering, or after entering (fundamental change).

## Workflow

### 1. Register a thesis from screener output

```bash
python3 .claude/skills/indian-trader-memory/scripts/thesis_ingest.py \
  --source indian-vcp-screener \
  --input reports/indian_vcp_screener_latest.json \
  --state-dir state/theses/
```

Supported adapters:
- `indian-earnings-trade-analyzer`
- `indian-pead-screener`
- `indian-vcp-screener`
- `indian-value-dividend-screener`
- `indian-pair-trade-screener` (single-leg side only; the other leg needs separate thesis or manual handling)
- `indian-scenario-analyzer` (top pick from the watchlist)
- `manual` (CLI single-entry path)

Each thesis is written to `state/theses/{thesis_id}.yaml`. `state/theses/_index.json` is a fast lookup index.

### 2. Query theses

```bash
python3 .claude/skills/indian-trader-memory/scripts/thesis_store.py \
  --state-dir state/theses/ list --ticker RELIANCE --status ACTIVE
```

Filters: `--ticker`, `--status`, `--type`, `--date-from`, `--date-to`.

### 3. Transition and enrich

| Action | CLI / Python |
|--------|--------------|
| IDEA → ENTRY_READY | `thesis_store.transition(state_dir, thesis_id, "ENTRY_READY", reason)` |
| ENTRY_READY → ACTIVE | `thesis_store.open_position(state_dir, thesis_id, actual_price, actual_date, shares=X)` |
| ACTIVE → CLOSED | `thesis_store.close(state_dir, thesis_id, exit_reason, actual_price, actual_date)` |
| Any non-terminal → INVALIDATED | `thesis_store.terminate(state_dir, thesis_id, "INVALIDATED", reason, actual_price?, actual_date?)` |
| Attach sizer | `thesis_store.attach_position(state_dir, thesis_id, report_path)` |
| Link report | `thesis_store.link_report(state_dir, thesis_id, skill, file, date)` |
| Record review | `thesis_store.mark_reviewed(state_dir, thesis_id, review_date=..., outcome="OK"|"WARN"|"REVIEW")` |

### 4. Review due dates

```bash
python3 .claude/skills/indian-trader-memory/scripts/thesis_review.py \
  --state-dir state/theses/ review-due --as-of 2026-04-20
```

Combine with `indian-dividend-review-monitor` for dividend theses: run the monitor, and use the output to mark each dividend thesis as OK/WARN/REVIEW.

### 5. Postmortem on a closed thesis

```bash
python3 .claude/skills/indian-trader-memory/scripts/thesis_review.py \
  --state-dir state/theses/ postmortem th_reliance_grw_20260314_a3f1
```

Generates `state/journal/pm_{thesis_id}.md` with:
- What you thought (original thesis)
- What happened (entry, exit, P&L in ₹)
- MAE / MFE — worst drawdown and best excursion during the hold (via `NSEDataClient`)
- Holding days, tax classification (STCG < 12 months / LTCG ≥ 12 months for Indian equities)
- Lessons learned prompts

### 6. Summary stats

```bash
python3 .claude/skills/indian-trader-memory/scripts/thesis_review.py \
  --state-dir state/theses/ summary
```

Outputs:
- Win rate overall and by thesis type
- Average P&L % and ₹ per trade
- Average holding days
- STCG vs LTCG split (for tax planning)

## Output format

### Thesis YAML (state/theses/)

```yaml
thesis_id: th_reliance_grw_20260415_a3f1
ticker: RELIANCE
created_at: "2026-04-15T10:30:00+05:30"
updated_at: "2026-04-16T14:20:00+05:30"
thesis_type: growth_momentum
status: ACTIVE
status_history:
  - status: IDEA
    at: "2026-04-15T10:30:00+05:30"
    reason: "registered from VCP screener, grade A"
  - status: ENTRY_READY
    at: "2026-04-16T09:15:00+05:30"
    reason: "pivot broke on strong volume"
  - status: ACTIVE
    at: "2026-04-16T14:20:00+05:30"
    reason: "limit order filled"
thesis_statement: >
  Reliance entering Stage 2 post multi-quarter base; Jio monetization
  catalyst emerging; pivot point 2950 validated on 2.3x volume.
entry:
  target_price: 2950
  actual_price: 2955
  actual_date: "2026-04-16T14:20:00+05:30"
exit:
  stop_loss: 2870
  stop_loss_pct: 2.88
  take_profit: 3120
  time_stop_days: 60
position:
  shares: 50
  position_value: 147750  # in ₹
  risk_inr: 4250
  risk_pct_of_account: 0.85
  sizing_method: fixed_fractional
outcome:
  pnl_inr: null
  pnl_pct: null
  holding_days: null
  mae_pct: null
  mfe_pct: null
  tax_classification: null    # STCG / LTCG once closed
  lessons_learned: null
origin:
  skill: indian-vcp-screener
  output_file: reports/indian_vcp_screener_2026-04-15.json
  screening_grade: A
  screening_score: 87
```

Note: the field name `pnl_dollars` is retained in the underlying schema for backward compatibility with the upstream US library; all UI / reports label it `pnl_inr` for India.

## Key principles

- **Forward-only transitions** — no backtracking.
- **Raw provenance preserved** — the original screener JSON is stored under `origin.raw_provenance`.
- **Atomic writes** — tempfile + os.replace prevents corruption.
- **Git-trackable** — commit `state/` regularly for audit trail.
- **Phase 1 scope** — single-ticker theses only (F&O, pair-trade as separate manual log entries).

## Indian-specific adaptations from upstream US port

1. **Currency labels** — all output uses `₹` / `INR`; internal schema keeps `pnl_dollars` key name.
2. **Tax classification** — postmortem computes `STCG` (< 12 months) vs `LTCG` (≥ 12 months) based on holding days.
3. **MAE/MFE** — uses `NSEDataClient` with `.NS` yfinance fallback; no FMP API key required.
4. **Review cadence defaults** — 30 days for all types, but overridable; F&O trades (not in phase 1) would need much shorter cadence.
5. **Adapters** — Indian screener JSON shapes.

## Resources

- `scripts/thesis_store.py` — core CRUD and lifecycle
- `scripts/thesis_ingest.py` — screener output → thesis adapters
- `scripts/thesis_review.py` — review-due, postmortem, summary
- `scripts/nse_price_adapter.py` — MAE/MFE computation via NSEDataClient
- `schemas/thesis.schema.json` — validation schema
- `references/thesis_lifecycle.md` — detailed status diagram
- `references/field_mapping.md` — screener → thesis field mapping
- `assets/postmortem_template.md` — template for generated journal entries
