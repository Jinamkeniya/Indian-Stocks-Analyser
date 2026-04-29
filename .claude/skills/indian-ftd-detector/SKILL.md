---
name: indian-ftd-detector
description: Detects Follow-Through Day (FTD) signals for Indian market bottom confirmation using William O'Neil's methodology on Nifty 50 and Bank Nifty. Dual-index tracking with state machine for rally attempt, FTD qualification, and post-FTD health monitoring. Use when user asks about market bottom signals, re-entry timing after corrections. Complementary to indian-market-top-detector. Workflow: run the script, present results.
---

# Indian FTD Detector

## Overview

Detect Follow-Through Day (FTD) conditions on **Nifty 50** and **Nifty Bank** using a state machine aligned with O'Neil-style bottom-fishing rules, adapted for Indian session data. Combine both indices for **dual confirmation** when both print valid FTDs. After a FTD, assess **distribution days**, **invalidation** (close below the FTD session low), **power trend** (21 EMA vs 50 SMA), and a **quality score** with **exposure guidance**.

## When to Use

Use this skill when the user asks about:

- Market bottom signals or follow-through after a correction
- Re-entry timing after Indian equity drawdowns
- Rally attempt vs FTD window status on benchmarks
- Post-FTD health (distribution count, trend quality)

Do not use for individual stock FTDs unless the user explicitly maps a stock to this benchmark workflow.

## Prerequisites

- Python 3.10+ recommended (`zoneinfo` for IST)
- Shared client dependencies for `NSEDataClient` (openchart and/or yfinance, plus `requests` for other client features)
- Network access to fetch NSE index history

## Workflow

1. Run the detector script from the repository root (or any cwd; `--output-dir` is relative to cwd):

   ```bash
   python3 .claude/skills/indian-ftd-detector/scripts/ftd_detector.py --output-dir reports/
   ```

2. Read the generated `ftd_detector_YYYY-MM-DD_HHMMSS.md` (and JSON if needed) under `reports/`.
3. Present results in English: merged regime, dual confirmation, per-index states, key levels in **index points**, post-FTD quality and exposure bands.
4. Optionally load `references/ftd_methodology.md` or `references/post_ftd_guide.md` for narrative context on rules and Indian historical parallels.

## Output

Reports include IST timestamps, Nifty/Bank Nifty states, swing high/low levels, FTD session details (if any), distribution-day count after FTD, power trend status, quality score, and exposure guidance.

Per repository conventions, save or copy outputs under the project `reports/` directory when producing analysis for the user.

## Resources

| Resource | Role |
| -------- | ---- |
| `scripts/ftd_detector.py` | CLI entry |
| `scripts/rally_tracker.py` | FTD state machine |
| `scripts/post_ftd_monitor.py` | Post-FTD metrics and score |
| `scripts/report_generator.py` | JSON + Markdown |
| `references/ftd_methodology.md` | Rules and Indian examples |
| `references/post_ftd_guide.md` | Post-FTD behaviour and sizing phases |
| `../../_shared/nse_data_client.py` | `NSEDataClient`, index symbols |
