# Indian Trader Memory — Workflow

State-machine for single-ticker NSE/BSE equity theses.

## Lifecycle

```
 IDEA ──► ENTRY_READY ──► ACTIVE ──► CLOSED
   │                                 ▲
   └─────────────► INVALIDATED ──────┘
                    (at any time)
```

### States

| State | Meaning | Next required action |
|-------|---------|----------------------|
| **IDEA** | Registered from a screener or manual entry; not ready to trade yet | Wait for setup confirmation, then `transition → ENTRY_READY` |
| **ENTRY_READY** | Setup confirmed; conditions listed under `entry.conditions` met or very close | `open_position(price, date, shares)` to move to ACTIVE |
| **ACTIVE** | Real position on the book | Monitor; on stop/target/time-stop/manual, call `close(...)` or `terminate(..., INVALIDATED, ...)` |
| **CLOSED** | Position exited; postmortem pending | `thesis_review.py postmortem <id>` to build journal entry |
| **INVALIDATED** | Thesis killed (kill criteria hit, thesis wrong) — may or may not have had a real position | Terminal; postmortem optional but recommended |

Transitions go one-way. You cannot move from `ACTIVE` back to `IDEA`.
Use `INVALIDATED` if the thesis was wrong and you want to record it
without completing a `CLOSED` flow.

## Typical daily flow

1. **Morning**: Run screeners (earnings-trade-analyzer, PEAD, VCP,
   value-dividend, scenario-analyzer).
2. **Ingest**: Pipe each JSON through `thesis_ingest.py --source ...` to
   register IDEAs. Fingerprint dedupes re-runs of the same day.
3. **Pre-market review**: `thesis_review.py review-due` to see what
   needs attention today.
4. **Real-time**:
   - Setup confirms → promote IDEA → ENTRY_READY
   - Fill → `open_position(...)` → ACTIVE
   - Stop / target / time-stop / manual → `close(...)` → CLOSED
5. **Post-close**: `thesis_review.py postmortem <id>` writes a journal
   markdown with MAE/MFE (via NSEDataClient), tax classification, and
   lessons-learned prompts.

## Review cadence

Reviews are scheduled by `monitoring.review_interval_days` (default 30).
For dividend / long-term theses, the `_adapt_value_dividend` adapter
raises the interval to 90. Customise via `update(..., monitoring=...)`.

## File layout

```
state/
  theses/
    _index.json
    th_<ticker_slug>_<type>_<yyyymmdd>_<hash>.yaml
  journal/
    pm_<thesis_id>.md    # postmortems
```

Indexing is O(1) for lookups. Use `thesis_store.py rebuild-index` if
`_index.json` gets out of sync with the YAML files.
