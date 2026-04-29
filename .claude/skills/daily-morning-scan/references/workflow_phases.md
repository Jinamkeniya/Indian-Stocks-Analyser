# Daily Morning Scan — Workflow Phases

This is the detailed phase reference. The high-level overview lives in `SKILL.md`.

## Phase Dependency Chart

```
Phase 0 — Bundle (scripts/build_morning_bundle.py)
  ├── Phase 1 sub-skills (parallel inside script — sequential subprocesses today)
  │   ├── 1a economic-calendar-fetcher (FMP API; auto-skips if no FMP_API_KEY)
  │   ├── 1b earnings-calendar (free; india-corp-actions)
  │   ├── 1c indian-market-environment (snapshot script — primary numerical pre-market view)
  │   └── 1d breadth (passive — reuses reports/breadth_latest.json)
  ├── Phase 2 sub-skills
  │   ├── 2a indian-sector-analyst (--json --save)
  │   ├── 2b indian-macro-regime-detector (--json)
  │   ├── 2c indian-market-top-detector
  │   └── 2d indian-ftd-detector (always runs; meaningful only when in correction)
  └── Phase 3
      └── 3a indian-exposure-coach (consumes 1d, 2a, 2c, 2d JSON paths)

  → Output: reports/morning_scan_bundle_<DATE>.json
            with phase1/phase2/phase3 + history (last 5 prior bundles)

Phase 1-3 INTERPRETED FROM BUNDLE  ── agent reads ONE file, builds narrative
  ├── Render rolling regime tracker (history + today)
  ├── Render risk-escalation table (today vs T-2)
  ├── Render sector trend-flip detector (today vs T-1, T-2)
  └── Run indian-market-news-analyst via WebSearch (overnight + 10-day)

Phase 3 GATE
  ├── exposure_coach.recommendation == NEW_ENTRY_ALLOWED → continue Phase 4
  ├── exposure_coach.recommendation == REDUCE_ONLY → skip Phase 4 buys, generate trim list
  └── exposure_coach.recommendation == CASH_PRIORITY → skip Phase 4-5

Phase 4 — Trade Idea Generation (only if NEW_ENTRY_ALLOWED)
  ├── 4a earnings-trade-analyzer  (uses bundle phase1.earnings_calendar)
  ├── 4b pead-screener            (uses 4a output)
  ├── 4c vcp-screener             (independent; Nifty 200)
  ├── 4d scenario-analyzer        (only if major news event flagged in bundle)
  └── 4e pair-trade-screener      (optional; if user explicitly requests)

Phase 5 — Sizing + Memory
  ├── position-sizer              (mandatory per candidate)
  └── trader-memory               (optional; opt-in with --register-theses)

Phase 6 — Consolidated Report
  ├── Apply assets/morning_scan_template.md
  ├── Save reports/daily_morning_scan_<DATE>.md
  └── Email via scripts/send_report_email.py
```

## Timing Guide

| Phase | Estimated Time | Wall-Clock Window |
|-------|---------------|-------------------|
| Phase 0 (bundle) | 5-8 min | 8:30-8:38 AM IST |
| Phase 1-3 narrative | 3 min | 8:38-8:41 AM IST |
| Phase 4 (ideas) | 5-8 min | 8:41-8:49 AM IST (only if NEW_ENTRY_ALLOWED) |
| Phase 5 (sizing) | 2-3 min | 8:49-8:52 AM IST |
| Phase 6 (report) | 2-3 min | 8:52-8:55 AM IST |
| **Total** | **15-22 min** | **Done by 8:55 AM IST** for 9:15 AM open |

Hard cap: 25 minutes before market open.

## Phase 3 Decision Matrix

The exposure-coach already produces a `recommendation` field; the agent should not re-derive it. This table is documentation for the agent to confirm coherence.

| Composite | Top Risk | FTD State | Recommendation | Action |
|-----------|---------|-----------|----------------|--------|
| > 60 | < 50 | n/a or confirmed | NEW_ENTRY_ALLOWED | Generate buy ideas; cap aggregate exposure to ceiling |
| 40-60 | < 50 | n/a | NEW_ENTRY_ALLOWED (cautious) | Limit to 2-3 highest-grade ideas; tight stops |
| 30-40 | 50-65 | rally attempt | REDUCE_ONLY | No buys; trim/sell list only |
| < 30 | ≥ 65 | failed / none | CASH_PRIORITY | Capital preservation; no new positions |

## Skill-to-Skill Data Flow

### Bundle plumbing (Phase 0)

| Sub-skill | CLI invocation | Bundle path |
|-----------|---------------|-------------|
| economic-calendar-fetcher | `--api-key $FMP_API_KEY --format json --output reports/economic_calendar_<DATE>.json` | `phase1.economic_calendar.data` |
| earnings-calendar | `fetch_earnings_india.py <START> <END>` (stdout JSON, captured) | `phase1.earnings_calendar.data` |
| market-environment | `--output-dir reports/ --json` | `phase1.market_environment.data` |
| (breadth) | (no CLI; reuses `reports/breadth_latest.json`) | `phase1.breadth.data` |
| sector-analyst | `--json --save --output-dir reports/` | `phase2.sector_rotation.data` |
| macro-regime-detector | `--output-dir reports/ --json` | `phase2.macro_regime.data` |
| market-top-detector | `--output-dir reports/` | `phase2.top_detector.data` |
| ftd-detector | `--output-dir reports/` | `phase2.ftd_detector.data` |
| exposure-coach | `--breadth ... --sector ... --top-risk ... --ftd ... --output-dir reports/` | `phase3.exposure_coach.data` |

The bundle script sets `PYTHONPATH=.claude/skills/_shared` so each sub-skill can import `nse_data_client`.

### Bundle → Narrative (Phase 1-3)

| Source | Bundle field | Narrative section |
|--------|--------------|-------------------|
| `phase3.exposure_coach.data.recommendation` | string | Header verdict |
| `phase3.exposure_coach.data.exposure_ceiling_pct` | int | Risk Dashboard |
| `phase3.exposure_coach.data.bias` | enum | Risk Dashboard |
| `phase3.exposure_coach.data.participation` | enum | Risk Dashboard |
| `history.last_runs[]` | list | Regime tracker rolling table |
| `phase2.sector_rotation.data.cycle_phase` | object | Risk Dashboard, regime tracker |
| `phase2.sector_rotation.data.trends` | dict[sector→trend] | Sector trend-flip detector |
| `phase2.sector_rotation.data.ranking` | list | Sector Map table |
| `phase2.top_detector.data.scorer.composite_score` | float | Risk Dashboard, regime tracker |
| `phase2.top_detector.data.components.distribution_days.score` | int | Watch items |
| `phase2.top_detector.data.components.defensive_rotation.score` | int | Risk-escalation table, regime tracker |
| `phase2.macro_regime.data.regime` | string | Risk Dashboard |
| `phase2.ftd_detector.data` | object | Watch items / FTD section |
| `phase1.market_environment.data` | object | Market Summary, key levels |
| `phase1.breadth.data` | object | Risk-escalation table |
| `phase1.earnings_calendar.data` | list | Phase 4a seed |
| `phase1.economic_calendar.data` | list | Watch items |

### Idea generation (Phase 4)

| From | To |
|------|----|
| `phase1.earnings_calendar.data` | `analyze_earnings_trades.py --candidates-json` |
| `reports/earnings_trade_analyzer_*.json` | `screen_pead.py --candidates-json` |
| (independent universe) | `screen_vcp.py` (default Nifty 200) |
| News event headline (if any) | `indian-scenario-analyzer` (manual prompt) |
| User F&O preference (rare) | `screen_pairs.py` |

### Sizing (Phase 5)

| From | To |
|------|----|
| Candidate `entry`, `stop`, `sector` | `position_sizer.py --account-size <X> --entry --stop --sector ...` |
| Candidate origin JSON | `thesis_ingest.py --source <skill-name> --input <path>` (optional) |

## Sector trend-flip detection

Compute today's trend per sector from `phase2.sector_rotation.data.trends` and compare to:
- T-1 (yesterday): `history.last_runs[-1]` if `len >= 1`
- T-2 (day before): `history.last_runs[-2]` if `len >= 2`

A flip is one of:
- `uptrend → downtrend` (red, action: trim names in this sector)
- `downtrend → uptrend` (green, defensive rotation candidate; consider for fresh exposure if Phase 3 allows)
- `up → flat` or `down → flat` (yellow; weakening but not yet flipped)

The Apr-24 example morning report flipped Bank, Private Bank, PSU Bank, and Auto from up→down in two sessions; that pattern is the textbook risk-off signal we want to surface automatically.

## Bundle freshness checks

When opening today's bundle, the agent should sanity-check:

- `bundle.summary.failures` — empty? if not, list which sub-skills failed and degrade the affected report sections
- `bundle.summary.skipped` — note in Footer
- `bundle.history.count` — if < 2, mark regime tracker as "shallow"
- `bundle.elapsed_seconds` — if > 600 (10 min), flag as slow run; user may want to investigate
