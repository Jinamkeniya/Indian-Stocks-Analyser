# Indian Stock Analysis — Deep Dive Workflow Reference

This is the operational reference for the 6-phase Deep Dive workflow described in `SKILL.md`. It lists the exact chained-skill invocations, expected output files, fallback behavior, and the data flow between phases.

Read this at the start of every Deep Dive run. Quick mode uses Phases A-D only; Compare mode runs Phases A-F per stock plus a synthesis pass.

---

## Phase Map

```
Phase A — Intake & Mode (1 min)              ── agent only
Phase B — Macro + Sector Context (3 min)     ── chains 4 skills
Phase C — Fundamentals (5-7 min)             ── web search
Phase D — Technicals (3-5 min)               ── chains 1 skill OR computes inline
Phase E — Forward Risk Layer (5-8 min)       ── chains 3 skills (NEW)
Phase F — Action + Memory (3 min)            ── chains 2 skills
                                                 │
                                                 └── Save report → email
```

Total: 15-25 min wall-clock for Deep Dive; < 5 min for Quick.

---

## Phase A — Intake & Mode

No chained scripts. Agent does:

1. Parse ticker from user query (NSE convention; no `.NS` suffix in narrative).
2. Detect mode: Deep Dive (default) / Quick (`--quick`, "quick", "snapshot") / Compare ("vs", "or", "compare X to Y").
3. Detect existing holding (skip in generic mode — see "Portfolio Mode Detection" in `SKILL.md`):
   ```python
   # Inside the orchestrator agent, run once per analysis:
   # PYTHONPATH=.claude/skills/_shared python3 -c \
   #   "import kite_client, json; print(json.dumps(kite_client.load_portfolio() or []))"
   ```
   This calls Zerodha Kite Connect (default) and falls back to
   `portfolios/my_holdings_pm.csv` automatically. If the symbol is in the
   returned list, note shares, avg cost, P&L, and holding-period
   (STCG/LTCG). Buy dates come from `portfolios/buy_dates.json` overlay
   when sourcing from Kite (Kite's API does not expose purchase dates).
4. Account size: ask the user; default ₹10,00,000 only if they explicitly opt out.
5. Risk per trade: default 1.0%.

Output: an in-memory intake dict the rest of the workflow consumes.

---

## Phase B — Macro + Sector Context (NEW)

Goal: a 1-paragraph "is the environment supportive" verdict.

### B.1 — Macro regime

```bash
# Use existing report if recent (< 24h); otherwise generate fresh
LATEST_MACRO=$(ls -t reports/macro_regime_*.json 2>/dev/null | head -1)
if [ -z "$LATEST_MACRO" ] || [ "$(find $LATEST_MACRO -mtime -1 2>/dev/null)" = "" ]; then
    PYTHONPATH=.claude/skills/_shared \
    python3 .claude/skills/indian-macro-regime-detector/scripts/macro_regime_detector.py \
      --output-dir reports/ --json
fi
```

Read `reports/macro_regime_<DATE>.json`. Extract:
- `regime` (Concentration / Broadening / Contraction / Inflationary / Transitional)
- `composite_score`
- `positioning_bias` (large vs mid vs small; cyclical vs defensive)

### B.2 — Sector rotation

```bash
LATEST_SECTOR=$(ls -t reports/sector_rotation_*.json 2>/dev/null | head -1)
if [ -z "$LATEST_SECTOR" ] || [ "$(find $LATEST_SECTOR -mtime -1 2>/dev/null)" = "" ]; then
    PYTHONPATH=.claude/skills/_shared \
    python3 .claude/skills/indian-sector-analyst/scripts/analyze_sector_rotation.py \
      --json --save --output-dir reports/
fi
```

Read `reports/sector_rotation_<DATE>.json`. Extract:
- `cycle_phase.phase` and `cycle_phase.confidence`
- `trends.<sector>` for the stock's sector (uptrend / downtrend / flat)
- `ranking[]` (sector position in the rotation)

### B.3 — Market environment

```bash
LATEST_ENV=$(ls -t reports/market_environment_*.json 2>/dev/null | head -1)
if [ -z "$LATEST_ENV" ] || [ "$(find $LATEST_ENV -mtime -1 2>/dev/null)" = "" ]; then
    PYTHONPATH=.claude/skills/_shared \
    python3 .claude/skills/indian-market-environment/scripts/market_environment.py \
      --output-dir reports/ --json
fi
```

Read `reports/market_environment_<DATE>.json`. Extract:
- India VIX (level + 20d avg)
- USD/INR (level + direction)
- FII / DII flows (last 5 days)
- GIFT Nifty if pre-open

### B.4 — Top-risk overlay

```bash
LATEST_TOP=$(ls -t reports/indian_market_top_detector_*.json 2>/dev/null | head -1)
if [ -z "$LATEST_TOP" ] || [ "$(find $LATEST_TOP -mtime -1 2>/dev/null)" = "" ]; then
    PYTHONPATH=.claude/skills/_shared \
    python3 .claude/skills/indian-market-top-detector/scripts/market_top_detector.py \
      --output-dir reports/
fi
```

Extract `scorer.composite_score` and `scorer.risk_zone`.

### Phase B Synthesis

Build the "Macro & Sector Context" table per `references/report-template.md` section 3. Render the verdict as one of:
- **Tailwind**: regime + sector both supportive; top-risk < 50; VIX < 20
- **Neutral**: 1-2 layers supportive; rest mixed
- **Headwind**: regime fights direction; or sector in downtrend; or top-risk > 65; or VIX > 25

If the symbol's sector is in downtrend, the recommendation in Phase F cannot be a clean BUY without an explicit override note.

### Fallbacks

| Skill failure | Fallback |
|---|---|
| `macro_regime_detector.py` errors | Use last good `reports/macro_regime_*.json` (any age); flag staleness |
| `analyze_sector_rotation.py` errors | Use last good file (any age); flag staleness |
| `market_environment.py` errors | Use last good file; agent fills VIX / USD-INR / FII-DII via WebSearch |
| `market_top_detector.py` errors | Skip top-risk overlay; flag in synthesis |
| All fail | Run Phase B with web-search-derived qualitative inputs only; flag the section as "manual context — chained skills unavailable" |

---

## Phase C — Fundamentals

Existing fundamental workflow. No new chained scripts. Use `WebSearch` and `WebFetch` to gather:

1. Current price, market cap, 52w range, volume → from Moneycontrol / Screener / NSE
2. Financials (revenue, earnings, FCF, ROE/ROCE) — 3-5 year trend → from Screener / Tickertape
3. Promoter holding + pledging trend (4-8 quarters) → BSE / NSE shareholding pattern
4. FII/DII institutional holdings trend → NSE / BSE shareholding
5. Analyst consensus targets → Trendlyne / Bloomberg Quint
6. Last 30-90 day news → ET, Mint, BL, Moneycontrol
7. Peer comparison → 3-5 names from same sector

Apply framework in `references/fundamental-analysis.md`. Produce sections 5, 6, 7 of the report.

---

## Phase D — Technicals

Two paths. Default to D.2 unless the user supplied a chart image in the conversation.

### D.1 — Chart image provided

Invoke `indian-technical-analyst` skill (it doesn't have a CLI script; the skill is invoked via the agent reading `SKILL.md` and producing the analysis from the image directly). Embed its key levels and 2-4 probability scenarios in section 8 of the report.

### D.2 — No chart image — compute via NSEDataClient

```python
# Inline Python the agent runs
import sys
sys.path.insert(0, ".claude/skills/_shared")
from nse_data_client import NSEDataClient

client = NSEDataClient()
prices = client.get_historical_prices("RELIANCE", days=400)  # ~80 weeks of weekly highs/lows derivable from daily

# From `prices` (list of dicts with date, open, high, low, close, volume), compute:
# - 20w / 50w / 200w SMA on weekly closes
# - Daily 50 / 200 DMA position
# - Weekly RSI(14)
# - Weekly MACD(12, 26, 9)
# - Volume trend (last 20 weeks vs prior 20 weeks)
# - Distance from 52w high (%)
# - Performance vs Nifty 50 (relative strength last 1m / 3m / 6m)
```

Apply framework in `references/technical-analysis.md`. Produce section 8.

### Fallback

If `NSEDataClient` cannot fetch the symbol (rare; usually means the ticker is wrong), fall back to:
- WebSearch for "TICKER moving averages 200 50 day"
- WebFetch ChartInk / TradingView technical summary
- Cite all sources

---

## Phase E — Forward Risk Layer (NEW; skipped in Quick mode)

This is the differentiator. Three chained skills add the forward-looking risk layer.

### E.1 — Scenario View (only if major catalyst event present)

Decide: did a major event happen for this stock or sector in the last 30 days? Examples:
- Earnings shock (beat/miss > 10%)
- Regulatory change (SEBI ruling, RBI policy specific to this sector)
- M&A announcement
- Sector PLI / Union Budget incentive
- Geopolitical exposure (e.g., crude oil spike for OMCs)

If yes, invoke `indian-scenario-analyzer`:

```
"Run scenario analysis on <event headline> for the Indian market. Focus the
positive/negative watchlist on <stock symbol>'s sector."
```

The skill is self-contained (WebSearch / WebFetch); it produces `reports/scenario_analysis_<topic>_<DATE>.md`. Read the file, extract Base/Bull/Bear probabilities and 18-month phasing, embed into report section 12.

If no major event in the last 30 days, write "No 18-month scenario triggered; standard valuation framework applies" in section 12 and skip.

### E.2 — Dividend Distress Check (only if dividend-paying)

Check the company's dividend history (web search). If it has paid a dividend at all in the last 3 years:

```bash
PYTHONPATH=.claude/skills/_shared \
python3 .claude/skills/indian-dividend-review-monitor/scripts/monitor_dividends.py \
  --symbols <TICKER> --output-dir reports/ --web-search
```

Read `reports/dividend_review_<DATE>.json`. Extract per-trigger status (T1-T5) and overall state (OK / WARN / REVIEW).

If overall WARN or REVIEW, the recommendation in Phase F must explicitly disclose the concern.

If no dividend history, write "N/A — no dividend history" in section 11 and skip.

### E.3 — Backtest Sanity

Translate the proposed entry rule into a backtest-expert evaluation. The agent estimates parameters from web search of similar setup studies plus its own quantitative judgment from the price history; this is best-effort, not a real back-test.

Required estimates:
- `--total-trades`: How many similar setups occurred in this stock's last 5 years (count from price history; e.g., "50-DMA pullbacks" → count touches)
- `--win-rate`: Estimate from web search of similar studies for Indian large-caps; cite sources
- `--avg-win-pct`, `--avg-loss-pct`: From the web-search studies
- `--max-drawdown-pct`: Conservative estimate from web search
- `--years-tested`: 5 (default if estimates derive from 5y price history)
- `--num-parameters`: Count of tunable parameters in the entry rule (typical: 3 = entry trigger + stop multiplier + take-profit multiplier)
- `--slippage-tested`: Pass the flag; no actual slippage testing happens but the eval framework requires the discipline declared

```bash
python3 .claude/skills/backtest-expert/scripts/evaluate_backtest.py \
  --total-trades 45 --win-rate 56 --avg-win-pct 4.2 --avg-loss-pct 2.8 \
  --max-drawdown-pct 18 --years-tested 5 --num-parameters 3 \
  --slippage-tested --output-dir reports/
```

Read the resulting `reports/backtest_eval_<TS>.json`. Extract verdict and per-dimension scores. Embed in section 9 (Risk Assessment / Backtest Sanity sub-section).

If verdict is **Refine** or **Abandon**, downgrade conviction in section 13 by one tier (High → Medium → Low).

### Phase E fallbacks

| Skill failure | Fallback |
|---|---|
| `indian-scenario-analyzer` finds no relevant catalyst | Skip section 12 (state explicitly) |
| `indian-scenario-analyzer` itself errors | Web search for "18-month outlook <sector>" and hand-render |
| `monitor_dividends.py` errors | WebSearch for "<TICKER> dividend cut history CRISIL ICRA SEBI"; manual T1-T5 fill |
| `evaluate_backtest.py` errors | Skip backtest sanity section; note in Risk Assessment |

---

## Phase F — Action + Memory

### F.1 — Recommendation synthesis

Combine outputs of Phase B (regime), Phase C (fundamentals), Phase D (technicals), and Phase E (forward risk) into:

- Rating: **Buy / Hold / Sell** (or **ADD / TRIM / SELL / HOLD** if existing holding)
- Conviction: **High / Medium / Low**
  - Apply Phase E downgrades: dividend WARN/REVIEW → -1 tier; backtest Refine → -1 tier; backtest Abandon → minimum Low or remove rating
- Target price (₹) with timeframe
- Entry strategy
- Stop-loss (hard ₹)

### F.2 — Position sizing (mandatory for Buy / Add)

```bash
python3 .claude/skills/indian-position-sizer/scripts/position_sizer.py \
  --account-size <ACCOUNT_SIZE_INR> \
  --entry <ENTRY> --stop <STOP> --risk-pct 1.0 \
  --max-position-pct 10 --max-sector-pct 25 \
  --sector "<SECTOR>"
```

The sizer outputs shares, ₹ allocation, transaction cost estimate, sector-cap utilisation. Embed in section 14.

### F.3 — Trader memory (default ON; opt-out with `--no-memory`)

```bash
python3 .claude/skills/indian-trader-memory/scripts/thesis_ingest.py \
  --source manual \
  --ticker <TICKER> \
  --thesis-type <growth_momentum|dividend_income|mean_reversion|earnings_drift|pivot_breakout> \
  --thesis-statement "<2-3 sentences synthesising the report>" \
  --target-price <TARGET> \
  --stop-loss <STOP> \
  --take-profit <TAKE_PROFIT> \
  --state-dir state/theses/
```

Map thesis type to the recommendation:
- BUY on uptrend with VCP / breakout → `growth_momentum`
- BUY on dividend yield / value compounding → `dividend_income`
- BUY on oversold reversal / Bollinger band squeeze → `mean_reversion`
- BUY on post-earnings drift → `earnings_drift`
- BUY on specific pivot breakout → `pivot_breakout`

If the recommendation is **HOLD**, **TRIM**, or **SELL** on an existing holding, do NOT call `thesis_ingest.py --source manual`. Instead, search for an existing thesis on this ticker and call `thesis_store.link_report` to attach this analysis to it for traceability.

If the recommendation is **SELL** on an existing thesis with `status=ACTIVE`, transition the thesis to CLOSED with the recommendation reason (only with explicit user confirmation):

```bash
python3 -c "
import sys
sys.path.insert(0, '.claude/skills/indian-trader-memory/scripts')
import thesis_store
thesis_store.close('state/theses/', '<thesis_id>', exit_reason='analysis-recommended-sell',
                   actual_price=<EXIT_PRICE>, actual_date='<DATE>')
"
```

### Fallbacks

| Skill failure | Fallback |
|---|---|
| `position_sizer.py` errors | Hand-compute: shares = floor((account × risk%) / (entry - stop)); flag estimate |
| `thesis_ingest.py` errors | Note the failure in the report; user can register manually later |

---

## Phase Output Locations

| Phase | Output file | Owner |
|-------|-------------|-------|
| B | `reports/macro_regime_*.json`, `reports/sector_rotation_*.json`, `reports/market_environment_*.json`, `reports/indian_market_top_detector_*.json` | Sub-skills |
| E.1 | `reports/scenario_analysis_<topic>_<DATE>.md` | indian-scenario-analyzer |
| E.2 | `reports/dividend_review_<DATE>.json` and `.md` | indian-dividend-review-monitor |
| E.3 | `reports/backtest_eval_<TS>.json` and `.md` | backtest-expert |
| F.3 | `state/theses/<thesis_id>.yaml`, `state/theses/_index.json` | indian-trader-memory |
| Final | `reports/<SYMBOL>_comprehensive_stock_analysis_<DATE>.md` | this skill |

---

## Quick Mode Workflow

Skip Phases E and F.3. Run Phases A → B (truncated to one paragraph) → C (truncated; only key fundamentals) → D (truncated; price + 50/200 DMA + RS) → F.1 + F.2 (only if BUY).

Time budget: < 5 min total. Deliverable: `reports/<SYMBOL>_quick_snapshot_<DATE>.md` (1-2 pages).

---

## Compare Mode Workflow

Run Phases A-F for each ticker (parallel where the agent can dispatch multiple data fetches at once). After both single-stock workflows complete, do a synthesis pass:

1. Side-by-side overview table (basic metrics)
2. Macro & sector context comparison
3. Fundamental head-to-head
4. Promoter / institutional comparison
5. Valuation comparison (sector-relative percentile too)
6. Technical comparison (relative strength vs each other and vs Nifty 50)
7. Forward risk side-by-side (scenarios, dividend distress, backtest verdicts)
8. Position sizing — combined allocation if both are buys
9. Recommendation — pick a winner; commit; explain

Output: `reports/<TICKER_A>_vs_<TICKER_B>_comparison_<DATE>.md`. Time budget: 25-40 min.

---

## Email Delivery

After saving any report:

```bash
python3 scripts/send_report_email.py reports/<file>.md
```

Skip silently if `email_config.json` has no recipients or the script returns non-zero.

---

## Holding-aware framing reminder

If `kite_client.load_portfolio()` returns the symbol (default mode only —
skipped in generic mode):

- Frame Phase F.1 rec as **ADD / TRIM / SELL / HOLD** instead of BUY/HOLD/SELL
- Include current weight, P&L, holding period in section 2
- Tax-tag any TRIM/SELL action: STCG (< 365 days) or LTCG (≥ 365 days)
- Include estimated tax drag for the proposed action: STCG drag = realized gain × 20%; LTCG drag = max(0, (gain - ₹1.25L) × 12.5%)
- For TRIM: suggest split (e.g., "Trim 30% — sell LTCG shares first for tax efficiency")
- For SELL: explicit "Exit reason" justifying the call against original entry thesis (look up in trader memory)
