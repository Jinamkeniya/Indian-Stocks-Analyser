---
name: daily-morning-scan
description: Master orchestrator for daily morning market scan and trade suggestions for Indian markets. Chains 12+ skills across 6 phases (Bundle, Context, Risk + Regime, Exposure Gate, Trade Ideas, Sizing + Memory) into a single consolidated morning report with regime tracker, sector trend-flip detection, and risk-escalation framing. Loads the user's portfolio from Zerodha Kite Connect by default to flag earnings on held names, REDUCE_ONLY trim guidance, and trend-flip impact (with `--no-portfolio` opt-out for generic market overview). Use when user says "morning scan", "daily market check", "what to trade today", "market overview", or "daily trading workflow".
---

# Daily Morning Scan

## Portfolio Mode Detection (READ FIRST)

By default this scan layers the user's Zerodha holdings on top of the
market view (loaded via `_shared/kite_client.load_portfolio()`, which
transparently uses Kite Connect with CSV fallback). The portfolio drives
three narrative blocks: trim/sell list under REDUCE_ONLY, earnings-on-held
flagging in Phase 1, and sector trend-flip impact mapping.

**Generic mode** — skip ALL portfolio-derived blocks if the user prompt
contains any of: `--no-portfolio`, "no portfolio", "without portfolio",
"generic analysis", "don't use my holdings", "ignore my portfolio",
"don't load my portfolio", "market only", "just the market".

In generic mode, do NOT call `kite_client.load_portfolio()`, omit the
"Existing-book Actions" section, and present sector flips and earnings
as pure market signal without holding context.

In default mode, call `_shared/kite_client.load_portfolio()` ONCE per run
and reuse the result across all narrative phases.

## Overview

Orchestrate a comprehensive daily morning market scan for Indian equities (NSE/BSE) by:

1. Running a single helper script that bundles Phase 1-3 outputs into one JSON file (`scripts/build_morning_bundle.py`).
2. Layering the agent's narrative on top: regime tracker (rolling 5 days), sector trend-flip detection (today vs T-2), risk-escalation framing (today vs 2 days ago), idea generation, and per-trade sizing.

The bundle script handles deterministic plumbing (run sub-scripts, collect JSON, stitch). The agent owns interpretation, narrative, and Phase 4-5 idea generation.

## When to Use

- Every trading morning before market open (ideally 8:30-9:00 AM IST)
- User asks "what should I trade today?", "morning scan", "daily market check"
- User wants a comprehensive market overview with actionable ideas
- User asks for daily market monitoring or morning briefing

## When NOT to Use

- Existing portfolio review → `indian-portfolio-analyzer`
- New idea generation across all horizons (no time pressure) → `indian-investment-advisor`
- Single-stock deep dive → `indian-stock-analysis`
- F&O / derivatives strategies — out of scope

## Prerequisites

- Python: `openchart`, `yfinance`, `requests`, `india-corp-actions`, `numpy`, `pandas`, `pyyaml`, `jsonschema` (latter two only if `--register-theses`), `kiteconnect`, `pyotp` (for default portfolio-aware mode)
- FMP API key (optional — only for economic calendar): `export FMP_API_KEY=your_key`
- Zerodha Kite Connect credentials in `.env` (optional, default mode). One-time setup via `python3 scripts/kite_setup.py`. Without these, the portfolio layer falls back to `portfolios/my_holdings_pm.csv`. Generic mode (see "Portfolio Mode Detection" above) skips this entirely.
- All Indian market skills installed under `.claude/skills/`
- Optional: `breadth_latest.json` in `reports/` (manually maintained from breadth chart analyst)

## Six-Phase Workflow

```
Phase 0 (Bundle)  ── scripts/build_morning_bundle.py runs Phase 1+2+3 plumbing
                     and produces reports/morning_scan_bundle_<DATE>.json
                     (incl. rolling history of prior 5 runs)
        │
        ▼
Phase 1-3 INTERPRETED FROM BUNDLE  ── agent reads ONE file, renders narrative
        │
        ▼
Phase 4 (Ideas)   ── only if exposure_coach.recommendation == NEW_ENTRY_ALLOWED
        │
        ▼
Phase 5 (Sizing + Memory)  ── per-candidate position-sizer; optional trader-memory
        │
        ▼
Phase 6 (Report)  ── single consolidated markdown
```

### Phase 0 — Build the Bundle (~3-7 min, mostly parallel inside script)

Run the helper. It executes Phase 1 (context), Phase 2 (risk), and Phase 3 (exposure-coach) sub-scripts in sequence, collects each JSON output, and stitches everything into a single file:

```bash
python3 scripts/build_morning_bundle.py
```

Optional flags (use to skip a sub-skill that's known to be down or unneeded):

- `--skip-economic` (skip economic calendar; usually only needed if FMP_API_KEY is missing — auto-skipped in that case)
- `--skip-earnings` (skip earnings calendar)
- `--skip-environment` (skip indian-market-environment)
- `--skip-sector` (skip sector rotation)
- `--skip-macro` (skip macro regime detector)
- `--skip-top` (skip market top detector)
- `--skip-ftd` (skip FTD detector)
- `--skip-exposure` (skip exposure coach)
- `--skip-gift` (pass-through to market-environment if GIFT Nifty source unreachable)
- `--history-runs N` (default 5; how many prior bundles to include in the rolling regime tracker)

Output: `reports/morning_scan_bundle_<YYYY-MM-DD>.json` with this top-level shape:

```json
{
  "schema_version": "1.0",
  "date": "2026-04-27",
  "phase1": {
    "economic_calendar": {"status": "OK", "json_path": "...", "data": {...}},
    "earnings_calendar":  {"status": "OK", "json_path": "...", "count": 14, "data": [...]},
    "market_environment": {"status": "OK", "json_path": "...", "data": {...}},
    "breadth": {"status": "OK", "data": {...}},
    "news": {"status": "AGENT_TASK"}
  },
  "phase2": {
    "sector_rotation": {"status": "OK", "data": {"cycle_phase": {...}, "ranking": [...]}},
    "macro_regime":    {"status": "OK", "data": {...}},
    "top_detector":    {"status": "OK", "data": {"scorer": {...}, "components": {...}}},
    "ftd_detector":    {"status": "OK", "data": {...}}
  },
  "phase3": {
    "exposure_coach": {"status": "OK", "data": {
      "exposure_ceiling_pct": 36, "recommendation": "REDUCE_ONLY",
      "bias": "DEFENSIVE", "participation": "NARROW", "confidence": "HIGH"
    }}
  },
  "history": {"last_runs": [{"date": "...", "ceiling": 47, ...}, ...], "count": 5},
  "summary": {"failures": [], "skipped": [...], "exposure_ceiling_pct": 36, ...}
}
```

If a sub-skill failed, it appears as `{"status": "FAILED", "error": "...", "stderr_tail": "..."}` instead of `OK`. The bundle does NOT abort on failure — the agent flags missing data and proceeds.

### Phase 1-3 INTERPRETED FROM BUNDLE — Build the narrative

Read `reports/morning_scan_bundle_<DATE>.json` once. From it, the agent constructs:

1. **Regime tracker (rolling 5 days)** — render `history.last_runs` + today's row as a markdown table. Columns: Date, Ceiling, Recommendation, Cycle, Top-detector, Defensive sub-score, Sector composite. This single table is the most important UX upgrade — it makes regime trend visible at a glance.
2. **Sector trend-flip detection** — compare each sector's `trend` field in `phase2.sector_rotation.data.trends` against the values in `history.last_runs[-1]` (yesterday) and `history.last_runs[-2]` (T-2). Call out every flip (e.g., "Bank → downtrend (was uptrend Mon)"). This is what Apr-24 report has in section 2.
3. **Risk-escalation table** — for each signal (exposure ceiling, recommendation, top-detector, defensive sub-score, breadth, sector score, FTD state, India VIX) compare today vs T-2 and emit a row with arrow markers (↑ red / ↓ red / → yellow / → green) using the conventions in `references/report_format.md`.
4. **News bullet** — invoke `indian-market-news-analyst` (WebSearch) for overnight + last-day developments. Bundle does NOT collect news; agent does it once and weaves into the Market Summary.

### Phase 3 Decision Gate (CRITICAL)

Read `bundle.phase3.exposure_coach.data.recommendation`:

| Recommendation | Action |
|---|---|
| **CASH_PRIORITY** | Stop here. Phase 4-5 skipped. Report says "No new trades — capital preservation mode". |
| **REDUCE_ONLY** | Skip Phase 4 buy ideas. Generate trim/sell candidates instead (use the portfolio loaded via `_shared/kite_client.load_portfolio()` in default mode, skip in generic mode). |
| **NEW_ENTRY_ALLOWED** | Proceed to Phase 4 with the exposure ceiling % as a sizing constraint. |

### Phase 4 — Trade Idea Generation (~5-10 min, only if NEW_ENTRY_ALLOWED)

Run idea screeners in parallel where possible:

**Step 4a — Post-earnings momentum (intraday/swing)**
Use `phase1.earnings_calendar.data` from the bundle to seed the analyzer:

```bash
python3 .claude/skills/indian-earnings-trade-analyzer/scripts/analyze_earnings_trades.py \
  --candidates-json reports/earnings_data_<DATE>.json --output-dir reports/
```

Look for Grade A/B candidates with strong post-earnings gaps.

**Step 4b — PEAD setups (swing 1-5 weeks)**
Feed the earnings-trade-analyzer output into PEAD:

```bash
python3 .claude/skills/indian-pead-screener/scripts/screen_pead.py \
  --candidates-json reports/earnings_trade_analyzer_latest.json \
  --min-grade B --output-dir reports/
```

Look for `SIGNAL_READY` (red candle pullback) or `BREAKOUT` stage candidates.

**Step 4c — VCP breakouts (swing/position)**
```bash
python3 .claude/skills/indian-vcp-screener/scripts/screen_vcp.py --output-dir reports/
```

Look for stocks near pivot with tight bases and high relative strength.

**Step 4d — Event-driven long-term watchlist (NEW)**
If the bundle's news task or `phase1.economic_calendar` flags a major event today/this week (RBI MPC, Union Budget, sector policy, geopolitical headline), invoke `indian-scenario-analyzer` on the event and pull the top 1-2 positive watchlist names that match other screener criteria. Skip if no major event in the past 14 days.

**Step 4e — (Optional) Pair trades**
If user explicitly requests stat-arb or market-neutral exposure:

```bash
python3 .claude/skills/indian-pair-trade-screener/scripts/screen_pairs.py \
  --output-dir reports/
```

Quality bar: ADF p-value ≤ 0.05.

**Cap**: Maximum 5 candidates total across all screeners. Quality over quantity. Deduplicate — one symbol in one bucket.

### Phase 5 — Sizing + Memory (~3-5 min)

For every candidate that survives Phase 4:

**Step 5a — Position sizing (mandatory)**
```bash
python3 .claude/skills/indian-position-sizer/scripts/position_sizer.py \
  --account-size <USER_ACCOUNT_SIZE> \
  --entry <ENTRY> --stop <STOP> --risk-pct 1.0 \
  --max-position-pct 10 --max-sector-pct 25 --sector <SECTOR>
```

The exposure ceiling % from the bundle is an upper bound on aggregate new-position size — flag if total new exposure > ceiling.

**Step 5b — Trader memory (optional, opt-in)**
If user opted in (e.g., `--register-theses` in the request), register each surviving candidate as an IDEA thesis:

```bash
python3 .claude/skills/indian-trader-memory/scripts/thesis_ingest.py \
  --source <screener_name> \
  --input reports/<screener_json> \
  --state-dir state/theses/ \
  --min-grade B
```

Surface the returned thesis IDs in the final report so the user can track them via `thesis_review.py`.

### Phase 6 — Consolidated Morning Report (~2 min)

Generate a single markdown report at `reports/daily_morning_scan_<YYYY-MM-DD>.md` with these sections in order (template at `assets/morning_scan_template.md`):

1. **Header & Verdict** — date, IST timestamp, one-line verdict ("BUY DIPS" / "STAY CAUTIOUS" / "RAISE CASH" / "CASH PRIORITY")
2. **Regime tracker (rolling 5 days)** — table: Date | Ceiling | Recommendation | Cycle | Top-det | Defensive sub | Sector composite
3. **Market Summary** — Nifty, Bank Nifty, India VIX, FII/DII (prev day), key event today
4. **Risk Assessment — escalation framing** — table comparing today vs T-2 with arrow markers
5. **Sector trend-flip detector** — bullet list of sectors that flipped uptrend↔downtrend in last 1-2 sessions
6. **Sector Map** — full sector rotation table (1m / 3m % from sector_rotation data)
7. **Trade Candidates** — table ONLY if NEW_ENTRY_ALLOWED. Columns: # | Symbol | Type | TF | Entry | Stop | Target | R:R | Score | Source | Shares | Risk ₹ | Tax | Thesis ID
8. **Existing-book Actions (if REDUCE_ONLY/CASH_PRIORITY)** — trim/sell list keyed off the portfolio loaded via `_shared/kite_client.load_portfolio()` (Kite live → CSV fallback). Skip this section entirely in generic mode. Use `portfolios/buy_dates.json` overlay (if present) for accurate STCG/LTCG annotations.
9. **Watch Items / Key Risks** — explicit thresholds for tomorrow ("Top-detector at 44.6 → +5 pts triggers CASH_PRIORITY"; specific Nifty support/resistance levels with action plan if breached)
10. **Actionable Playbook for Open** — 9:15 AM IST sequencing (8:45 GIFT Nifty read → first 15 min priority actions → mid-session re-evaluation triggers)
11. **Footer** — bundle file path, list of skills used, sub-skill statuses (any FAILED/MISSING noted), data freshness, disclaimer

After saving, email it:

```bash
python3 scripts/send_report_email.py reports/daily_morning_scan_<YYYY-MM-DD>.md
```

Skip silently if `email_config.json` has no recipients or the script returns non-zero.

## Skills Chained

| Phase | Skill | Purpose |
|-------|-------|---------|
| 0 | `economic-calendar-fetcher` | Today's / this-week's high-impact Indian events |
| 0 | `earnings-calendar` | Companies reporting in next 7 days |
| 0 | `indian-market-environment` | Pre-market snapshot (indices, GIFT Nifty, USD-INR, VIX, FII/DII) |
| 0 | `breadth-chart-analyst` | Nifty 50 breadth (manual `breadth_latest.json` reused) |
| 1 | `indian-market-news-analyst` | Overnight + 10-day news (agent-driven via WebSearch) |
| 0 | `indian-sector-analyst` | Sector rotation + cyclical-defensive score |
| 0 | `indian-macro-regime-detector` | 1-2 year structural regime |
| 0 | `indian-market-top-detector` | Tactical top-risk score (0-100) |
| 0 | `indian-ftd-detector` | Bottom confirmation (auto-runs; meaningful only in correction) |
| 0 | `indian-exposure-coach` | Composite ceiling + recommendation |
| 4 | `indian-earnings-trade-analyzer` | Post-earnings momentum (intraday/swing) |
| 4 | `indian-pead-screener` | Post-earnings drift setups |
| 4 | `indian-vcp-screener` | VCP breakout candidates (Nifty 200) |
| 4 | `indian-scenario-analyzer` | Event-driven positive watchlist (when major news) |
| 4 | `indian-pair-trade-screener` | Cointegrated pair signals (optional) |
| 5 | `indian-position-sizer` | ₹ size with STT, stamp duty, GST, brokerage |
| 5 | `indian-trader-memory` | Optional IDEA thesis registration |

## Time Budget

| Phase | Target | Notes |
|-------|--------|-------|
| Phase 0 (bundle) | 5-8 min | Includes all 9 sub-scripts; runs unattended |
| Phase 1-3 narrative | 3 min | Agent reads bundle + writes regime/risk/trend-flip sections |
| Phase 4 ideas | 5-8 min | Only if NEW_ENTRY_ALLOWED |
| Phase 5 sizing | 2-3 min | One position-sizer call per candidate |
| Phase 6 report | 2-3 min | Apply template; render tables |
| **Total** | **15-22 min** | Done by 8:55 AM for 9:15 AM open |

## Degraded / Partial-Run Behaviour

| Failure | Effect |
|---------|--------|
| Bundle script crashed | Re-run; if persistent, run sub-scripts manually and skip the helper. |
| `breadth_latest.json` missing | Agent fetches breadth via market-news WebSearch; report flags MISSING. |
| `economic-calendar` skipped (no FMP key) | Use `indian-market-news-analyst` to surface this week's events. |
| `top-detector` failed | Continue without; risk-escalation row marked N/A; downgrade exposure-coach confidence to LOW. |
| `exposure-coach` failed | Defer to last bundle's recommendation; bias toward REDUCE_ONLY pending re-run. |
| Less than 2 prior bundles for history | Render tracker with what's available; agent notes "history shallow — first runs". |
| Phase 3 = CASH_PRIORITY | Phase 4 skipped; Phase 6 report contains existing-book trim list only. |
| Phase 3 = REDUCE_ONLY | Phase 4 buy ideas skipped; trim list highlighted; long-term value-dividend names allowed if user explicitly asks. |

## Resources

- `references/workflow_phases.md` — phase chart, timing, data flow
- `references/report_format.md` — section-by-section spec, color/arrow conventions
- `references/narrative_patterns.md` — examples of "what changed in last 1-2 days" framing
- `assets/morning_scan_template.md` — markdown template for the final report

## Core Principles

1. **Bundle first, narrate second** — never run sub-scripts ad hoc; always go through `scripts/build_morning_bundle.py` so all paths and dates are deterministic.
2. **Regime trend > absolute values** — a 71% → 36% ceiling drop is more important than the absolute 36%. The rolling tracker enforces this.
3. **Trend flips are leading signals** — when a sector flips uptrend→downtrend, mark it explicitly even if the magnitude is small.
4. **Risk gate is non-negotiable** — never publish a buy candidate when exposure_coach says CASH_PRIORITY.
5. **Quality > quantity** — max 5 candidates total. If only 2 pass, report 2.
6. **Risk defined** — every candidate has entry / stop / target / shares / ₹-risk. No open-ended ideas.
7. **Tax-aware** — every TRIM/SELL row carries STCG vs LTCG tag.
8. **Watch items have thresholds** — "Top-detector at 44.6, > 50 = CASH_PRIORITY trigger". The user should know what triggers what tomorrow.
9. **Bundle failures don't abort the report** — degraded sections are clearly flagged; no fabrication.
10. **Time-boxed** — total wall-clock target 15-22 minutes; under 25 minutes hard cap before market open.

## Related

- **Existing portfolio review**: `indian-portfolio-analyzer`
- **Multi-horizon idea generation (no time pressure)**: `indian-investment-advisor`
- **Single-stock deep dive**: `indian-stock-analysis`
- **Strategy validation**: `backtest-expert`
