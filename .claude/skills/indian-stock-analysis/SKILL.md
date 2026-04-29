---
name: indian-stock-analysis
description: Comprehensive Indian stock deep-dive workflow that auto-chains macro context, technical analysis, scenario outlook, dividend distress monitoring, position sizing, and trader-memory thesis registration into a single investment report. Loads the user's portfolio from Zerodha Kite Connect by default to detect existing holdings (with `--no-portfolio` opt-out for generic analysis). Use when user requests analysis of Indian stock tickers (e.g., "analyze RELIANCE", "deep dive on TCS", "should I invest in HDFCBANK?", "compare INFY vs TCS"). Default mode is Deep Dive; pass `--quick` for a 5-minute snapshot or use Compare mode for side-by-side analysis of two stocks.
---

# Indian Stock Analysis

## Portfolio Mode Detection (READ FIRST)

By default this skill checks whether the analyzed ticker is in the user's
portfolio (loaded from Zerodha Kite Connect, with CSV fallback) so the
recommendation can be framed as ADD / TRIM / SELL / HOLD instead of a
generic BUY / SELL.

**Generic mode** — skip the holding lookup entirely if the user prompt
contains any of: `--no-portfolio`, "no portfolio", "without portfolio",
"generic analysis", "don't use my holdings", "ignore my portfolio",
"don't load my portfolio", "fresh look", "as if I didn't own".

In generic mode, do NOT call `_shared/kite_client.load_portfolio()` and
present the conclusion as a fresh BUY / HOLD / AVOID with no reference to
existing weight or P&L.

In default mode, call `kite_client.load_portfolio()` once at the start of
Phase A. The function transparently tries Kite first and falls back to
`portfolios/my_holdings_pm.csv` on any failure.

## Overview

The default workflow is a **6-phase deep-dive** that combines fundamental analysis (web search), technical analysis (chart-based or computed), macro/sector context, forward scenarios, dividend distress monitoring, position sizing, and persistent thesis tracking. Each phase consumes the prior phase's outputs and contributes a section to the final comprehensive report.

Three modes are supported:

| Mode | Trigger | Phases | Wall-clock | Output |
|------|---------|--------|------------|--------|
| **Deep Dive** (default) | "analyze X", "deep dive on X", "should I invest in X" | A-F | 15-25 min | Full comprehensive report |
| **Quick** | "quick analysis of X", `--quick`, "snapshot of X" | A-D | < 5 min | Compact 1-pager (no Phase E forward-risk layer) |
| **Compare** | "compare X vs Y", "X or Y" | A-F per stock + side-by-side | 25-40 min | Comparison report |

## When to Use This Skill

Trigger this skill when the user wants a research-grade view of an Indian stock:

- "Analyze RELIANCE / TCS / HDFCBANK"
- "Should I invest in ITC?"
- "Deep dive on TATAMOTORS"
- "Quick snapshot of INFY"
- "Compare TCS vs INFY"
- "Should I trim my HDFCBANK?" (the skill auto-detects existing holdings)

## When NOT to Use This Skill

- Daily morning scan / market overview → `daily-morning-scan`
- Multi-horizon idea generation across all stocks → `indian-investment-advisor`
- Existing portfolio review → `indian-portfolio-analyzer`
- F&O / derivatives strategies → out of scope

## Prerequisites

- Tools: WebSearch, WebFetch, Read, Write
- Python: `openchart`, `yfinance`, `numpy`, `pandas`, `pyyaml`, `jsonschema` (for trader-memory), `kiteconnect`, `pyotp`
- Zerodha Kite Connect Personal API credentials in `.env` (default mode). One-time setup via `python3 scripts/kite_setup.py`. Without these, the holding-detection step degrades to the CSV fallback at `portfolios/my_holdings_pm.csv`. Generic mode (see "Portfolio Mode Detection" above) skips this entirely.
- Optional: chart image (used by `indian-technical-analyst` if provided)

## Six-Phase Deep-Dive Workflow

```
Phase A — Intake & Mode (1 min)
   ↓
Phase B — Macro + Sector Context (3 min)
   ↓
Phase C — Fundamentals (5-7 min)
   ↓
Phase D — Technicals (3-5 min)
   ↓
Phase E — Forward Risk Layer (5-8 min) [SKIPPED in --quick mode]
   ↓
Phase F — Action + Memory (3 min)
   ↓
reports/<SYMBOL>_comprehensive_stock_analysis_<DATE>.md
```

### Phase A — Intake & Mode

1. **Confirm ticker**: parse symbol from the user query. Use NSE convention (no `.NS` suffix in narrative; use `.NS` only when querying yfinance via the data adapter).
2. **Determine mode**: Deep Dive (default), Quick (if `--quick` or "quick" / "snapshot" in the request), or Compare (if "vs", "or", "compare").
3. **Detect holding** (skip if Generic mode triggered — see "Portfolio Mode Detection" at top of this file). Otherwise:
   - Call `_shared/kite_client.load_portfolio()` to get live holdings (Kite Connect → CSV fallback transparent to caller).
   - If the analyzed symbol is in the returned list:
     - Note current weight, average cost, P&L %, holding period, and STCG/LTCG status in the intake. Use `portfolios/buy_dates.json` overlay (if present) for accurate purchase dates when sourcing from Kite.
     - Frame the conclusion as ADD / TRIM / SELL / HOLD instead of pure BUY/HOLD/SELL.
   - If the symbol is not held, proceed with a standard BUY/HOLD/AVOID framing.
4. **Account size**: ask the user once if account size is unknown (default to ₹10,00,000 only if user explicitly opts out of providing one).
5. **Risk per trade**: default 1.0% of account; user can override.

For full details on chained-skill invocations, see `references/deep_dive_workflow.md`.

### Phase B — Macro + Sector Context (NEW)

This phase establishes whether the broader environment supports or fights this stock's setup.

1. **Macro regime**: load the latest `reports/macro_regime_*.json` (run `indian-macro-regime-detector` if stale > 24h). Note the regime (Concentration / Broadening / Contraction / Inflationary / Transitional) and positioning bias.
2. **Sector rotation**: load latest `reports/sector_rotation_*.json` (run `indian-sector-analyst` if stale > 24h). Identify the stock's sector and whether it's in `uptrend` / `downtrend`.
3. **Market environment**: load latest `reports/market_environment_*.json` (run `indian-market-environment` if stale > 24h). Note India VIX level, USD/INR direction, FII/DII flows.
4. **Top-risk overlay**: load latest `reports/indian_market_top_detector_*.json`. If composite > 50, raise the bar for any new BUY recommendation — the stock has to clear a higher quality threshold in a high-top-risk environment.

Synthesize into a 1-paragraph "Macro & Sector Context" section answering:

> Is this stock in a trend-supportive regime, a neutral one, or fighting the tape? What's the regime probability of the bull case persisting over the next 3-12 months?

If chained skills fail, degrade gracefully: cite the most recent good run, mark the section as "based on data through {date}".

### Phase C — Fundamentals

Existing fundamental workflow (largely unchanged from prior versions of this skill). Use web search for:

1. Current price, market cap, 52w range, average volume
2. Financial statements (income statement, balance sheet, cash flow — 3-5 year trend)
3. Key metrics (P/E, EPS, revenue, margins, debt ratios, ROE/ROCE)
4. Promoter holding and pledging trend (4-8 quarters)
5. FII/DII institutional holdings trend
6. Analyst consensus targets
7. Recent news and developments (last 30-90 days)
8. Peer comparison (3-5 direct competitors)

Apply the framework in `references/fundamental-analysis.md` and metric definitions in `references/financial-metrics.md`.

**Quality sources** (Indian context):
- Moneycontrol, Screener.in, Trendlyne, Tickertape, StockEdge
- NSE India (nseindia.com), BSE India (bseindia.com)
- Economic Times Markets, LiveMint, BusinessLine, Bloomberg Quint
- Company investor relations pages
- SEBI filings via BSE/NSE corporate filings
- TradingView, ChartInk for technical data

Output: completed fundamental-analysis section using `references/report-template.md` structure.

### Phase D — Technicals

Two paths:

**D.1 — User provided a chart image**: invoke `indian-technical-analyst` skill on the image. It produces a weekly chart read with 2-4 probability-weighted scenarios. Embed its key levels and scenarios into the technicals section.

**D.2 — No chart image**: compute technicals from price history via `_shared/nse_data_client.py` (Python snippet, not a separate script):

```python
# Pseudocode the agent runs in a small inline Python block
import sys
sys.path.insert(0, ".claude/skills/_shared")
from nse_data_client import NSEDataClient
client = NSEDataClient()
prices = client.get_historical_prices("RELIANCE", days=400)
```

From `prices`, compute / report:
- Latest close, 52w high, 52w low, distance from 52w high (%)
- 20w / 50w / 200w simple moving averages (weekly closes)
- Daily 50 DMA / 200 DMA position
- Weekly RSI(14)
- Weekly MACD(12, 26, 9) status
- Volume trend (last 20 weeks vs prior 20 weeks)
- Performance vs Nifty 50 (relative strength last 1m / 3m / 6m)

Identify support/resistance levels (recent swing points, MA confluence, round numbers).

Apply the framework in `references/technical-analysis.md`.

### Phase E — Forward Risk Layer (NEW; skipped in --quick mode)

This is the differentiator that distinguishes the deep-dive from a static report.

**E.1 — Scenario View (18-month outlook)**

If a major news event affects the stock or sector in the last 30 days (earnings shock, regulatory change, M&A, sector PLI, geopolitical exposure), invoke `indian-scenario-analyzer`:

```
"Run scenario analysis for <stock or sector> based on <recent headline>."
```

Embed Base / Bull / Bear probabilities and the 18-month phasing (0-6 / 6-12 / 12-18 mo) as a compact table. If no major event, skip with a 1-line note.

**E.2 — Dividend Distress Check**

If the stock pays a dividend (any history of payouts in last 3 years), run `indian-dividend-review-monitor` for this single symbol:

```bash
python3 .claude/skills/indian-dividend-review-monitor/scripts/monitor_dividends.py \
  --symbols <SYMBOL> --output-dir reports/ --web-search
```

Embed a compact T1-T5 status table (T1 cut/skip, T2 coverage, T3 credit stress, T4 SEBI Reg 30 disclosure, T5 structural decline). If overall state is `WARN` or `REVIEW`, the stock cannot be a BUY without explicit user override.

If the stock pays no dividend, skip with a note "No dividend history; dividend distress check N/A".

**E.3 — Backtest Sanity (entry rule robustness)**

Use the `backtest-expert` evaluation script with the proposed entry/stop/target translated into a simple rule set, e.g., "buy on 50-DMA pullback with stop 1xATR below pullback low; target 2R". Provide best-effort estimates for:
- `--total-trades` (estimate from how many similar setups occurred in this stock's last 5 years)
- `--win-rate` (web search for similar setup studies; cite sources)
- `--avg-win-pct`, `--avg-loss-pct`
- `--max-drawdown-pct`
- `--years-tested`
- `--num-parameters`
- `--slippage-tested` flag

```bash
python3 .claude/skills/backtest-expert/scripts/evaluate_backtest.py \
  --total-trades 45 --win-rate 56 --avg-win-pct 4.2 --avg-loss-pct 2.8 \
  --max-drawdown-pct 18 --years-tested 5 --num-parameters 3 \
  --slippage-tested --output-dir reports/
```

Embed the verdict (Deploy / Refine / Abandon) and per-dimension scores. If the eval says Refine or Abandon, downgrade the conviction level on the recommendation.

This is a **sanity check, not a rigorous backtest** — disclose that explicitly. The intent is to surface "the entry rule is fragile" warnings before the user commits capital.

### Phase F — Action + Memory

1. **Recommendation**: Buy / Hold / Sell (or ADD / TRIM / SELL / HOLD if symbol is in the user's book). Specify:
   - **Conviction**: High / Medium / Low (downgrade by one tier if any of: Phase B regime fights the trade; Phase E.2 says WARN/REVIEW; Phase E.3 says Refine/Abandon)
   - **Target price**: ₹ value with timeframe (e.g., "₹2,900-3,100 in 12 months")
   - **Entry strategy**: all-at-once / SIP / wait-for-pullback to specific level
   - **Stop-loss**: hard ₹ level
   - **Position sizing recommendation**: % of account (computed in Step F.2 below)

2. **Position sizing (mandatory)**:

```bash
python3 .claude/skills/indian-position-sizer/scripts/position_sizer.py \
  --account-size <USER_ACCOUNT_SIZE_INR> \
  --entry <ENTRY_PRICE> --stop <STOP_LOSS> --risk-pct 1.0 \
  --max-position-pct 10 --max-sector-pct 25 \
  --sector "<SECTOR_NAME>"
```

Embed shares, ₹ allocation, transaction costs (STT, stamp duty, GST, brokerage estimates from the sizer).

3. **Trader memory (default ON; opt-out with `--no-memory`)**:

```bash
python3 .claude/skills/indian-trader-memory/scripts/thesis_ingest.py \
  --source manual \
  --ticker <SYMBOL> \
  --thesis-type <growth_momentum|dividend_income|mean_reversion|earnings_drift|pivot_breakout> \
  --thesis-statement "<2-3 line statement>" \
  --target-price <TARGET> \
  --stop-loss <STOP> \
  --take-profit <TAKE_PROFIT> \
  --state-dir state/theses/
```

Surface the returned thesis ID in the report so the user can later track it via `thesis_review.py`.

If the recommendation is HOLD or SELL (existing holding), do not register a new thesis; instead, search for an existing thesis on this ticker and append a `link_report` entry to it for traceability.

## Quick Mode (`--quick`)

Triggered by user query containing "quick", "snapshot", or `--quick`. Phases executed: A, B (truncated), C (truncated), D (truncated). Phase E and Phase F.3 (memory) are skipped. F.2 (position sizing) still runs if the recommendation is BUY.

Output: `reports/<SYMBOL>_quick_snapshot_<DATE>.md` (1-2 pages):
1. Header (price, market cap, sector, recommendation tag)
2. 3-bullet macro/sector context
3. 5-line fundamental snapshot (P/E, P/B, ROE, Debt/Equity, Dividend Yield)
4. 3-bullet technical read (trend, key levels, RS vs Nifty)
5. 1-paragraph conclusion

Wall-clock target: < 5 min.

## Compare Mode

Triggered by "compare X vs Y", "X or Y", "X versus Y". Run Phases A-F for both stocks in parallel (where possible) and produce a side-by-side comparison report.

Required side-by-side sections:
1. Overview comparison table (current price, market cap, sector, P/E, P/B, ROE, D/E, dividend yield, 1Y / 3Y return)
2. Macro & sector context — does either stock have a regime tailwind / headwind?
3. Fundamental head-to-head (revenue / earnings growth, margin trend, FCF, balance sheet)
4. Promoter / institutional holding comparison
5. Valuation (cheaper / more expensive vs sector / vs each other)
6. Technical comparison (RS vs Nifty 50 and vs each other)
7. Forward risk (scenario, dividend distress, backtest verdicts for both)
8. Recommendation: which is the better add today, or whether either is a reasonable hold

Output: `reports/<SYMBOL_A>_vs_<SYMBOL_B>_comparison_<DATE>.md`.

## Output

After saving any analysis report to `reports/`, email it:

```bash
python3 scripts/send_report_email.py reports/<report_filename>.md
```

Skip silently if `email_config.json` has no recipients or the script returns non-zero.

## Reference Files

Read references conditionally as needed during analysis:

| Reference | When to Load |
|-----------|--------------|
| `references/deep_dive_workflow.md` | Detailed chained-skill order, fallbacks, exact CLI signatures (load at start of every Deep Dive) |
| `references/report-template.md` | Producing the final report (load before writing the markdown) |
| `references/fundamental-analysis.md` | Phase C — fundamental analytical framework |
| `references/financial-metrics.md` | Phase C — metric definitions and Indian conventions (₹Cr, ₹L Cr) |
| `references/technical-analysis.md` | Phase D — indicator definitions and Indian-market caveats (circuit limits, F&O expiry, pre-open session) |

## Output Guidelines

**Currency conventions**:
- Use ₹ symbol throughout
- Indian number system: ₹Cr (crores), ₹L Cr (lakh crores). Convert lakh-crore for very large numbers.
- Tax tags STCG (< 12 months) / LTCG (≥ 12 months) — based on FY 2026 rules: STCG 20%, LTCG 12.5% above ₹1.25L exempt
- F&O lot size flagged when relevant

**Tables for**: financial data, comparisons, peer comparisons, key statistics, valuation metrics, shareholding pattern, dividend distress (T1-T5)
**Bullets for**: lists of factors, risks, qualitative assessments
**Bold for**: key findings, current values, important metrics
**Headers**: clear section separation per `references/report-template.md`

**Tone**:
- Objective and balanced
- Acknowledge uncertainty
- Quantify whenever possible
- Present bull and bear perspectives
- Avoid hyperbole

## Example Queries

**Deep Dive (default)**:
- "Analyze RELIANCE"
- "Deep dive on TCS"
- "Should I invest in HDFCBANK?"
- "Comprehensive analysis of TATAMOTORS"

**Quick**:
- "Quick analysis of INFY"
- "Snapshot of ITC"
- "RELIANCE quick check"
- Add "--quick" to any of the above

**Compare**:
- "Compare TCS vs INFY"
- "HDFCBANK or ICICIBANK?"
- "RELIANCE vs ONGC"

**Existing-holding context** (auto-detected if holdings file exists):
- "Should I trim my HDFCBANK?" → Deep Dive in TRIM/HOLD framing
- "Is my TCS still a Buy?" → Deep Dive with current weight context

## Core Principles

1. **Deep dive is the default** — most "analyze X" requests deserve the full forward-risk layer.
2. **Macro / sector context comes first** — never analyze a stock in isolation; the regime matters.
3. **Forward risk is a sanity layer, not a gate** — Phase E findings can downgrade conviction but rarely change a clear directional view.
4. **Position sizing is mandatory for BUY** — every BUY rec includes shares, ₹, transaction cost, and risk %.
5. **Trader memory is ON by default** — it's free and accumulates a long-term journal; opt out only on explicit request.
6. **Tax-aware** — every TRIM / SELL recommendation carries STCG vs LTCG tag with estimated tax drag.
7. **Holding-aware** — if the stock is in the user's book, frame the recommendation as ADD / TRIM / SELL / HOLD, not BUY / SELL.
8. **Disclose data limitations** — if Phase B context is stale or Phase E.3 is best-effort, say so explicitly.
9. **Quick mode is genuinely quick** — < 5 min target; skip everything that requires running a sub-script except basic price fetch.
10. **Comparison reports are decisive** — don't equivocate; pick a winner and explain why.

## Related

- **Daily morning scan**: `daily-morning-scan`
- **Multi-horizon idea generation**: `indian-investment-advisor`
- **Existing portfolio review**: `indian-portfolio-analyzer`
- **Chart-only technical read**: `indian-technical-analyst`
- **Strategy validation**: `backtest-expert`
- **Persistent thesis tracking**: `indian-trader-memory`
- **18-month scenario outlook**: `indian-scenario-analyzer`
