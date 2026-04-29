# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) and Cursor when working with this repository.

## Repository Purpose

This repository contains Claude Skills for equity market analysis and monitoring, covering both Indian (NSE/BSE) and US markets. Skills package domain-specific prompts, knowledge bases, and helper scripts to assist with market breadth analysis, news monitoring, economic/earnings calendar tracking, and individual stock research.

## Repository Architecture

### Directory Layout

```
stocks/
├── .claude/skills/                    # All skills live here
│   ├── _shared/                           # Shared utility modules
│   │   └── nse_data_client.py             # NSE data client (openchart + yfinance)
│   │
│   │ ── Context & News Skills ──
│   ├── breadth-chart-analyst/             # Indian market breadth analysis
│   ├── market-news-analyst/               # US/global market news
│   ├── indian-market-news-analyst/        # Indian market news
│   ├── economic-calendar-fetcher/         # Indian economic calendar (FMP API)
│   ├── earnings-calendar/                 # Indian earnings calendar (india-corp-actions)
│   │
│   │ ── Sector & Market Timing Skills ──
│   ├── indian-sector-analyst/             # NSE sectoral index rotation analysis
│   ├── indian-market-top-detector/        # Nifty/BankNifty distribution detection
│   ├── indian-ftd-detector/               # Follow-Through Day bottom confirmation
│   │
│   │ ── Stock Screening Skills ──
│   ├── indian-earnings-trade-analyzer/    # Post-earnings momentum scoring (NSE)
│   ├── indian-pead-screener/              # Post-Earnings Announcement Drift setups
│   ├── indian-vcp-screener/               # Volatility Contraction Pattern screener
│   ├── indian-value-dividend-screener/    # Two-stage value + dividend screening (Nifty 500)
│   ├── indian-pair-trade-screener/        # Cointegrated NSE pairs (z-score signals)
│   │
│   │ ── Portfolio & Dividend Management ──
│   ├── indian-portfolio-manager/          # CSV-based portfolio health (INR, STCG/LTCG)
│   ├── indian-dividend-review-monitor/    # T1-T5 dividend distress triggers
│   │
│   │ ── Macro, Scenario & Technical ──
│   ├── indian-macro-regime-detector/      # 1-2 year structural regime (5 states)
│   ├── indian-market-environment/         # India-anchored pre-market snapshot
│   ├── indian-scenario-analyzer/          # 18-month Base/Bull/Bear from news
│   ├── indian-technical-analyst/          # Weekly chart analysis (INR, NSE/BSE)
│   │
│   │ ── Thesis Tracking ──
│   ├── indian-trader-memory/              # Lifecycle + MAE/MFE + STCG/LTCG postmortems
│   │
│   │ ── Risk & Position Management ──
│   ├── indian-exposure-coach/             # Exposure ceiling & posture recommendation
│   ├── indian-position-sizer/             # Risk-based position sizing (INR)
│   │
│   │ ── Stock Analysis ──
│   ├── indian-stock-analysis/             # Indian stock fundamental/technical analysis
│   ├── us-stock-analysis/                 # US stock fundamental/technical analysis
│   │
│   │ ── Workflow Orchestration ──
│   ├── daily-morning-scan/                # Daily trading workflow (pre-market, 5 phases)
│   ├── indian-portfolio-analyzer/         # Portfolio review workflow (6 phases)
│   ├── indian-investment-advisor/         # All-horizon idea generation workflow (5 phases)
│   └── backtest-expert/                   # Strategy validation
│
├── scripts/                           # Repo-wide utility scripts
│   └── send_report_email.py              # Email reports to configured recipients
├── claude-trading-skills/             # Reference repo (upstream trading skills)
└── financial_analyser/                # Placeholder project
```

### Skill Structure

Each skill follows a standardized directory structure:

```
<skill-name>/
├── SKILL.md              # Required: Skill definition with YAML frontmatter
├── references/           # Knowledge bases loaded into Claude's context
├── scripts/              # Executable Python scripts (not auto-loaded)
└── assets/               # Templates and resources for output generation
```

**SKILL.md Format:**

- YAML frontmatter with `name` and `description` fields
- `name` must match the directory name for proper skill detection
- Description defines when the skill should be triggered
- Body contains workflow instructions written in imperative/infinitive form
- All instructions assume Claude will execute them, not the user

**Progressive Loading:**

1. Metadata (YAML frontmatter) loads first for skill detection
2. SKILL.md body loads when skill is invoked
3. References load conditionally based on analysis needs
4. Scripts execute on demand, never auto-loaded into context

### Key Design Patterns

**Knowledge Base Organization:**

- `references/` contains markdown files with domain knowledge (breadth methodology, news source credibility, event patterns, financial metrics frameworks)
- References are read selectively during skill execution to minimize token usage

**Script vs. Reference Division:**

- Scripts (`scripts/`) are executable code for API calls and data fetching
- References (`references/`) are documentation for Claude to read and apply
- Scripts handle I/O; references handle knowledge

**Output Generation:**

- Skills generate reports (markdown) saved to `reports/` directory
- Reports use structured templates from `assets/` directories

## Skills Overview

### Chart Analysis & Breadth Skills

**Breadth Chart Analyst (Indian Market)**

- Analyzes Nifty 50 Breadth Index (200-Day MA based) and Indian Stock Market Uptrend Stock Ratio charts
- Works with chart images OR without images by fetching breadth data via web-scraping
- Provides medium-term strategic and short-term tactical market outlook
- Has Python scripts: `fetch_breadth_csv.py`, `detect_breadth_values.py`, `detect_uptrend_ratio.py`, `extract_chart_right_edge.py`

### News Analysis Skills

**Market News Analyst (US/Global)**

- Analyzes market-moving news from the past 10 days for US equity markets and commodities
- Uses WebSearch/WebFetch for automated data collection
- Applies impact scoring: (Price Impact × Breadth) × Forward Significance

**Indian Market News Analyst**

- Same framework as Market News Analyst but focused on Indian markets (NSE/BSE) and commodities (MCX)
- Covers RBI MPC decisions, FII/DII flows, Indian earnings, geopolitical impacts on India
- Includes India-specific references: trusted Indian news sources, corporate news impact patterns

**Key References (shared pattern):**

- `trusted_news_sources.md`: Source credibility tiers
- `market_event_patterns.md`: Historical reaction patterns
- `geopolitical_commodity_correlations.md`: Event-commodity relationships
- `corporate_news_impact.md`: Corporate event impact patterns

### Calendar Skills

**Economic Calendar Fetcher (India)**

- Fetches Indian economic events via FMP API (RBI MPC, CPI/WPI, GDP, IIP, PMI, trade balance)
- Falls back to web search when FMP doesn't return India-specific events
- Default: next 7 days

**Earnings Calendar (India)**

- Retrieves upcoming quarterly results for Indian stocks using `india-corp-actions` package (free, no API key)
- Optional FMP API enrichment for market cap and sector data
- Filters by market cap (>₹5,000 Cr) for mid-cap+ companies

### Sector Analysis & Market Timing Skills

**Indian Sector Analyst**

- Analyzes NSE sectoral index rotation (Nifty Bank, IT, Pharma, FMCG, Auto, Metal, Realty, Energy, Infra, PSU Bank, etc.)
- Calculates cyclical vs defensive risk regime scores (0-100) and market cycle phase (Early/Mid/Late/Recession)
- Uses `openchart` / `yfinance` for data (no API key required)
- Has Python script: `analyze_sector_rotation.py`

**Indian Market Top Detector**

- Detects market top probability for Nifty 50 and Bank Nifty using 6-component system
- Components: O'Neil Distribution Days, leading stock deterioration, defensive rotation, breadth divergence, index technicals, sentiment (India VIX, PCR, FII flows)
- Composite score 0-100 with risk zones (Low/Elevated/High/Critical) and action guidance
- Uses `openchart` / NSE APIs (no API key required)
- Has Python scripts: `market_top_detector.py` + 6 calculator modules

**Indian FTD Detector**

- Detects Follow-Through Day (FTD) signals for Nifty 50 and Bank Nifty bottom confirmation
- O'Neil methodology: correction detection → rally attempt → FTD qualification → post-FTD health
- Dual-index tracking with quality score (0-100) and exposure guidance
- Complementary to Indian Market Top Detector (offensive vs defensive)
- Uses `openchart` / `yfinance` (no API key required)

### Stock Screening Skills

**Indian Earnings Trade Analyzer**

- Scores post-earnings Indian stocks using 5-factor weighted system: Gap Size (25%), Pre-Earnings Trend (30%), Volume Trend (20%), MA200 Position (15%), MA50 Position (10%)
- Grades A/B/C/D with composite score 0-100
- Accepts earnings data from `earnings-calendar` skill or manual symbol list
- Uses `openchart` for OHLCV data (no API key required)

**Indian PEAD Screener**

- Screens post-earnings gap-up stocks for PEAD (Post-Earnings Announcement Drift) patterns
- Stage-based: MONITORING → SIGNAL_READY (red candle) → BREAKOUT → EXPIRED (>5 weeks)
- Provides entry (red candle high), stop (red candle low), target (2R) levels
- Mode A (standalone) or Mode B (pipeline from earnings-trade-analyzer)
- Indian liquidity filters: ADV ≥ ₹10 Cr, volume ≥ 2L, price ≥ ₹100

**Indian VCP Screener**

- Screens NSE stocks for Mark Minervini's Volatility Contraction Pattern (VCP)
- Identifies Stage 2 uptrend stocks forming tight bases near breakout pivot points
- Default universe: Nifty 200 constituents; RS benchmark: Nifty 50
- Components: Trend Template (7-point), VCP contractions, volume dry-up, pivot proximity, relative strength
- Uses `openchart` (no API key required)

**Indian Value-Dividend Screener**

- Two-stage screener for Nifty 500: Stage 1 fundamental filters (P/E, P/B, dividend yield, debt/equity, RoE, 3-year dividend growth), Stage 2 composite score (Dividend Growth, Quality, Value, Technicals)
- India-calibrated thresholds (e.g., DivYield ≥ 2.5%, payout 30-70%, RoE ≥ 12%)
- Fundamentals via `yfinance`, price data via `openchart` (no API key required)
- Python script: `screen_value_dividend.py`

**Indian Pair Trade Screener**

- Identifies market-neutral long/short pairs across NSE sectors using cointegration (ADF on spread) + z-score signals
- Curated pair universe: Bank, IT, Auto, FMCG, Metal, Oil, Pharma
- India-specific execution: NSE stock futures for short leg (retail cannot short cash overnight); ADF p-value ≤ 0.05 required
- Uses `openchart` (no API key required); optional `statsmodels` for ADF test
- Python script: `screen_pairs.py`

### Portfolio & Dividend Management Skills

**Indian Portfolio Manager**

- Holdings sourced live from Zerodha Kite Connect by default (free Personal API), with automatic fallback to `portfolios/my_holdings_pm.csv` on any failure. Override via `--source csv` or bypass with `--no-portfolio`.
- Generates portfolio value in ₹, sector/market-cap allocation (SEBI tiers), Herfindahl concentration
- Per-position metrics: beta vs Nifty 50, drawdown, stop-loss gap, unrealised P&L, STCG/LTCG tag
- Action recommendation per row: HOLD / ADD / TRIM / SELL with one-line rationale
- Tax-aware rebalancing using FY 2026 STCG (20%) / LTCG (12.5% above ₹1.25 L exempt) rules
- Python script: `analyze_portfolio.py`

**Indian Dividend Review Monitor**

- Monitors dividend-focused Indian holdings for distress signals using five trigger families:
  - T1: Dividend cut/skip (vs prior interim/final)
  - T2: Coverage deterioration (payout ratio, dividend cover, OCF/dividend)
  - T3: Credit stress via CRISIL/ICRA/CARE rating actions (manual verification via WebSearch)
  - T4: SEBI Regulation 30 material-event intimations (manual verification via WebSearch)
  - T5: Structural price decline (>20% from 52w high, below 200-DMA)
- Per-holding state: OK / WARN / REVIEW with action guidance
- Holdings sourced from Zerodha Kite Connect by default (CSV fallback); explicit `--symbols`, `--holdings-csv`, `--portfolio-json`, or `--no-portfolio --symbols ...` overrides all supported
- Python script: `monitor_dividends.py`

### Macro, Scenario & Technical Skills

**Indian Macro Regime Detector**

- Classifies India into one of 5 structural regimes (Concentration, Broadening, Contraction, Inflationary, Transitional) over a 1-2-year horizon
- Uses 6 cross-asset components adapted for India:
  - Nifty 50 Equal Weight vs Nifty 50 (Concentration)
  - India 10Y-2Y G-Sec spread (Yield Curve)
  - India VIX (Credit / Volatility Stress)
  - Nifty Smallcap 250 vs Nifty 50 (Size Factor)
  - Nifty 50 vs 10Y G-Sec correlation (Equity-Bond relationship)
  - Nifty Auto / Nifty Consumption vs Nifty FMCG (Cyclical-Defensive rotation)
- Output: regime, component scores, positioning playbook
- Uses `openchart` / `yfinance` / NSE APIs (no API key required)
- Python script: `macro_regime_detector.py`

**Indian Market Environment**

- Pre-market / pre-open snapshot for Indian markets (India-anchored global view)
- Indian primary: Nifty 50, Sensex, Bank Nifty, GIFT Nifty (overnight)
- Global cues: SGX Nifty, S&P futures, Dow, Nasdaq, Nikkei, Hang Seng
- FX & commodities: USD/INR, crude oil, gold
- Volatility: India VIX
- Flows: FII / DII net activity previous day
- Calendar: RBI MPC, Union Budget, CPI, GDP releases
- Output: Markdown snapshot with bullish/neutral/bearish interpretations
- Uses `openchart` / `yfinance` (no API key required)
- Python script: `market_environment.py`

**Indian Scenario Analyzer**

- Takes a news headline or event and produces an 18-month Base / Bull / Bear scenario outlook for Indian markets
- Event categories: RBI MPC, Union Budget / Fiscal, SEBI / Regulation, Geopolitics / Commodities, Sectoral Policy, Corporate, Currency / FII Flows
- Traces 1st / 2nd / 3rd-order impacts across Indian sectors
- Outputs: 3-5 positive and 3-5 negative NSE watchlist stocks per scenario with triggers and invalidation
- Uses WebSearch / WebFetch only (no API keys required)

**Indian Technical Analyst**

- Weekly chart analysis for NSE/BSE equities and Indian indices (Nifty, Bank Nifty, sectorals)
- Pure chart-only methodology (no fundamentals / news); INR-quoted S/R and targets
- Indian-market caveats: F&O expiry noise, circuit filters, corporate-action adjustments
- Produces 2-4 probability-weighted scenarios with targets and invalidation levels
- No external data; works only from user-supplied chart images

### Thesis Tracking

**Indian Trader Memory**

- Persistent thesis store for Indian equity trades (single ticker per thesis)
- Lifecycle: IDEA → ENTRY_READY → ACTIVE → CLOSED / INVALIDATED
- Thesis types: dividend_income, growth_momentum, mean_reversion, earnings_drift, pivot_breakout
- Adapters for Indian screeners: earnings-trade-analyzer, pead-screener, vcp-screener, value-dividend-screener, pair-trade-screener, scenario-analyzer
- MAE / MFE computation via `NSEDataClient` on close
- Auto STCG / LTCG tax classification (365-day cutoff) on postmortem
- Position-sizer integration via `attach_position` (INR-native)
- YAML per-thesis files + atomic `_index.json` for O(1) lookups
- Python scripts: `thesis_store.py` (CRUD), `thesis_ingest.py` (adapters), `thesis_review.py` (review/postmortem/summary), `nse_price_adapter.py` (MAE/MFE)

### Risk & Position Management Skills

**Indian Exposure Coach**

- Synthesizes outputs from breadth, sector, top-detector, FTD, and FII/DII into unified posture
- Produces exposure ceiling (0-100%), bias (Growth/Value/Defensive), and recommendation
- Three outcomes: NEW_ENTRY_ALLOWED, REDUCE_ONLY, CASH_PRIORITY
- Answers "how much capital to commit" before any stock analysis
- Python script: `calculate_exposure.py`

**Indian Position Sizer**

- Calculates risk-based position sizes for NSE/BSE trades in INR
- Methods: Fixed Fractional (default 1% risk), ATR-based, Kelly Criterion
- Portfolio constraints: max position %, max sector %
- F&O lot size awareness for derivatives
- Python script: `position_sizer.py`

### Stock Analysis Skills

**Indian Stock Analysis**

- Comprehensive fundamental analysis (financials, business quality, valuation, promoter holding, FII/DII)
- Technical analysis (indicators, chart patterns, support/resistance)
- Peer comparisons and investment report generation
- Uses web search tools for real-time data

**US Stock Analysis**

- Same comprehensive framework for US stocks
- Fundamental analysis (financials, quality, valuation)
- Technical analysis and peer comparisons
- Uses web search tools for real-time data

### Workflow Orchestration

**Daily Morning Scan**

- Master orchestrator that chains all skills into a 5-phase daily trading workflow
- Phase 1: Context (economic calendar, earnings, news, breadth — parallel)
- Phase 2: Risk Assessment (sector rotation, top detection, FTD)
- Phase 3: Exposure Gate (go/no-go decision via exposure coach)
- Phase 4: Trade Ideas (earnings momentum, PEAD, VCP screeners)
- Phase 5: Position Sizing & consolidated morning report
- Produces actionable trade candidates with entry/stop/target/sizing
- Target completion: 15-20 minutes before market open

**Indian Portfolio Analyzer (Workflow)**

- Master orchestrator for reviewing an existing Indian equity portfolio from CSV
- Phase 1: Input & Intake (CSV validation, user preferences)
- Phase 2: Market Context (market-environment + macro-regime + sector-analyst, parallel)
- Phase 3: Position-Level Health (portfolio-manager + dividend-review-monitor)
- Phase 4: Risk & Regime Synthesis (top-detector, optional FTD)
- Phase 5: Tax-Aware Recommendations (portfolio-manager actions + STCG/LTCG tags + optional position-sizer for ADDs + optional trader-memory registration)
- Phase 6: Consolidated Report with holdings table, dividend watch, risk profile, rebalancing plan
- Use when user says "analyse my portfolio", "portfolio health check", or uploads a CSV of holdings
- Does NOT require any broker API; input is strictly CSV

**Indian Investment Advisor (Workflow)**

- Master orchestrator for generating investment ideas across intraday, short-term (1-4 weeks), and long-term (months-years) in a single run
- Phase 1: Context (economic calendar, earnings, news, market-environment, breadth)
- Phase 2: Risk & Regime (sector-analyst, macro-regime, top-detector, optional FTD)
- Phase 3: Exposure Gate (exposure-coach → NEW_ENTRY_ALLOWED / REDUCE_ONLY / CASH_PRIORITY)
- Phase 4: Multi-Horizon Idea Generation (earnings-trade-analyzer, pead, vcp, pair-trade for near-term; value-dividend, scenario-analyzer for long-term)
- Phase 5: Technical + Sizing + Memory (technical-analyst optional, position-sizer mandatory, optional trader-memory IDEA registration)
- Produces a single report: intraday (5), short-term (5), long-term (5) candidates each with entry/stop/target/shares/₹-allocation/STCG-LTCG tag
- Use when user says "what should I buy", "investment advice", "trade ideas", "intraday + swing + long-term picks"

## API Requirements


| Skill                              | FMP API        | Other APIs                                                     | Notes                                                                           |
| ---------------------------------- | -------------- | -------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| **Economic Calendar Fetcher**      | ✅ Required     | ❌                                                              | Falls back to web search for India data                                         |
| **Earnings Calendar**              | 🟡 Optional    | ❌                                                              | Primary source (india-corp-actions) is free                                     |
| Breadth Chart Analyst              | ❌ Not required | ❌                                                              | Image-based or web-scraping                                                     |
| Market News Analyst                | ❌ Not required | ❌                                                              | Uses WebSearch/WebFetch                                                         |
| Indian Market News Analyst         | ❌ Not required | ❌                                                              | Uses WebSearch/WebFetch                                                         |
| Indian Stock Analysis              | ❌ Not required | ❌                                                              | Uses web search for data                                                        |
| US Stock Analysis                  | ❌ Not required | ❌                                                              | Uses web search for data                                                        |
| **Indian Sector Analyst**          | ❌ Not required | openchart/yfinance (free)                                      | NSE sectoral index data                                                         |
| **Indian Market Top Detector**     | ❌ Not required | openchart/yfinance (free)                                      | Nifty/BankNifty + India VIX + NSE APIs                                          |
| **Indian FTD Detector**            | ❌ Not required | openchart/yfinance (free)                                      | Nifty/BankNifty OHLCV                                                           |
| **Indian Earnings Trade Analyzer** | ❌ Not required | openchart/yfinance (free)                                      | Uses earnings-calendar output + OHLCV                                           |
| **Indian PEAD Screener**           | ❌ Not required | openchart/yfinance (free)                                      | Uses earnings-trade-analyzer output                                             |
| **Indian VCP Screener**            | ❌ Not required | openchart/yfinance (free)                                      | Nifty 200 universe, no API key                                                  |
| **Indian Value-Dividend Screener** | ❌ Not required | openchart + yfinance (free)                                    | Nifty 500 universe, fundamentals via yfinance                                   |
| **Indian Pair Trade Screener**     | ❌ Not required | openchart/yfinance + statsmodels                               | ADF cointegration; no API key                                                   |
| **Indian Portfolio Manager**       | ❌ Not required | Zerodha Kite (free Personal API, default) + openchart/yfinance | Live holdings via Kite Connect; CSV fallback at `portfolios/my_holdings_pm.csv` |
| **Indian Dividend Review Monitor** | ❌ Not required | Zerodha Kite (default) + openchart + WebSearch                 | Holdings via Kite (CSV fallback); T3/T4 need manual verification via WebSearch  |
| **Indian Macro Regime Detector**   | ❌ Not required | openchart/yfinance + NSE API                                   | India-specific 6 components                                                     |
| **Indian Market Environment**      | ❌ Not required | openchart/yfinance (free)                                      | Pre-market snapshot, India-anchored                                             |
| **Indian Scenario Analyzer**       | ❌ Not required | WebSearch / WebFetch                                           | Self-contained, no subagents                                                    |
| **Indian Technical Analyst**       | ❌ Not required | ❌                                                              | Chart-image only, no data fetches                                               |
| **Indian Trader Memory**           | ❌ Not required | openchart/yfinance + pyyaml + jsonschema                       | MAE/MFE via NSEDataClient                                                       |
| **Indian Exposure Coach**          | ❌ Not required | ❌                                                              | Stdlib only; consumes upstream JSON                                             |
| **Indian Position Sizer**          | ❌ Not required | ❌                                                              | Pure calculation, works offline                                                 |
| **Daily Morning Scan**             | 🟡 Optional    | openchart/yfinance (free)                                      | Orchestrates all above skills                                                   |
| **Indian Portfolio Analyzer**      | ❌ Not required | Zerodha Kite (default) + openchart/yfinance                    | 6-phase workflow; live holdings via Kite, CSV fallback                          |
| **Indian Investment Advisor**      | 🟡 Optional    | openchart/yfinance (free)                                      | 5-phase multi-horizon workflow                                                  |


**FMP API Setup:**

```bash
export FMP_API_KEY=your_key_here
```

**Zerodha Kite Connect Setup (for live portfolio loading):**

The default portfolio source for `indian-portfolio-manager`,
`indian-dividend-review-monitor`, `indian-portfolio-analyzer`,
`indian-stock-analysis`, and `daily-morning-scan` is the Zerodha Kite
Connect Personal API (free tier). On any failure (token expired, network
error, missing credentials), every skill falls back automatically to
`portfolios/my_holdings_pm.csv`.

One-time setup:

1. Create an app at [https://developers.kite.trade/apps](https://developers.kite.trade/apps) (Personal — free).
2. Set the app's **Redirect URL** to any valid HTTP URL (e.g. `http://localhost:3000/redirect`, `http://127.0.0.1`, `http://127.0.0.1:8000`). The auto-login flow walks the redirect chain manually to capture `request_token` from the `Location` header, so the redirect URL does NOT need to point at a running server.
3. In your Kite account settings, enable **External TOTP** (mandatory by
  SEBI since 2021) and copy the Base32 secret.
4. Add the credentials to `.env` at the repo root:
  ```bash
   KITE_API_KEY=...
   KITE_API_SECRET=...
   KITE_USER_ID=...        # your Zerodha client ID, e.g. AB1234
   KITE_PASSWORD=...       # your Kite web login password
   KITE_TOTP_SECRET=...    # Base32 from External TOTP setup
  ```
5. Verify the setup:
  ```bash
   python3 scripts/kite_setup.py
  ```
   It validates env vars, runs a TOTP-based login, calls `kite.profile()`,
   fetches holdings, and prints the first 5 rows.
6. (Optional but recommended) Bootstrap the buy-date overlay so STCG/LTCG
  tags remain accurate once Kite is the source of truth — Kite's
   `holdings()` API does not return purchase dates:
   Re-run whenever you add a new long-term position.

Notes:

- Access tokens expire daily at ~6 AM IST. The shared `kite_client` module
performs an automatic TOTP login when no valid token is cached for
today, then stores the new token at `.kite/token_<DATE>.json` (gitignored).
- The free Personal API does not support refresh tokens. Daily TOTP
re-login is the canonical workaround.
- To force CSV-only mode for any consumer script:
`--source csv --holdings-csv portfolios/my_holdings_pm.csv`.
- To bypass the portfolio entirely (generic analysis):
`--no-portfolio` flag, or include "no portfolio" / "without portfolio"
/ "generic analysis" / "ignore my portfolio" in the user prompt.

**Python Dependencies (for all Indian skills):**

```bash
pip install openchart yfinance requests beautifulsoup4 india-corp-actions \
            numpy pandas statsmodels pyyaml jsonschema kiteconnect pyotp
```

Skill-by-skill dependency overview:

- Core data: `openchart`, `yfinance`, `requests`, `beautifulsoup4`
- Earnings calendar: `india-corp-actions`
- Pair-trade screener ADF test: `statsmodels`
- Trader memory: `pyyaml`, `jsonschema`
- Numerical helpers (portfolio manager, macro regime): `numpy`, `pandas`
- Zerodha Kite portfolio loader (default for portfolio-aware skills): `kiteconnect`, `pyotp`

**Gmail Email Setup (for report delivery):**

```bash
export GMAIL_APP_PASSWORD=xxxx-xxxx-xxxx-xxxx
export GMAIL_SENDER_EMAIL=you@gmail.com  # or set in email_config.json
```

Edit `email_config.json` at the repo root to configure recipients.

## Running Helper Scripts

**Economic Calendar Fetcher:**

```bash
# Default: next 7 days
python3 .claude/skills/economic-calendar-fetcher/scripts/get_economic_calendar.py --api-key $FMP_API_KEY

# Specific date range (max 90 days)
python3 .claude/skills/economic-calendar-fetcher/scripts/get_economic_calendar.py \
  --from 2026-03-01 --to 2026-03-31 \
  --api-key $FMP_API_KEY \
  --format json
```

**Earnings Calendar:**

```bash
# Install dependency
pip install india-corp-actions

# Fetch earnings (primary source, no API key needed)
python3 .claude/skills/earnings-calendar/scripts/fetch_earnings_india.py

# With FMP enrichment
python3 .claude/skills/earnings-calendar/scripts/fetch_earnings_fmp.py --api-key $FMP_API_KEY
```

**Breadth Chart Analyst:**

```bash
# Fetch breadth CSV data
python3 .claude/skills/breadth-chart-analyst/scripts/fetch_breadth_csv.py

# Detect breadth values
python3 .claude/skills/breadth-chart-analyst/scripts/detect_breadth_values.py

# Detect uptrend ratio
python3 .claude/skills/breadth-chart-analyst/scripts/detect_uptrend_ratio.py
```

**Indian Sector Analyst:**

```bash
# Human-readable sector rotation analysis
python3 .claude/skills/indian-sector-analyst/scripts/analyze_sector_rotation.py

# JSON output + save to file
python3 .claude/skills/indian-sector-analyst/scripts/analyze_sector_rotation.py --json --save
```

**Indian Market Top Detector:**

```bash
python3 .claude/skills/indian-market-top-detector/scripts/market_top_detector.py --output-dir reports/
```

**Indian FTD Detector:**

```bash
python3 .claude/skills/indian-ftd-detector/scripts/ftd_detector.py --output-dir reports/
```

**Indian Earnings Trade Analyzer:**

```bash
# From earnings calendar output
python3 .claude/skills/indian-earnings-trade-analyzer/scripts/analyze_earnings_trades.py \
  --candidates-json reports/earnings_data.json --output-dir reports/

# Manual symbols
python3 .claude/skills/indian-earnings-trade-analyzer/scripts/analyze_earnings_trades.py \
  --symbols RELIANCE,TCS,INFY --earnings-date 2026-03-25 --output-dir reports/
```

**Indian PEAD Screener:**

```bash
# From earnings trade analyzer output (Mode B)
python3 .claude/skills/indian-pead-screener/scripts/screen_pead.py \
  --candidates-json reports/earnings_trade_analyzer_latest.json --min-grade B --output-dir reports/
```

**Indian VCP Screener:**

```bash
# Default: Nifty 200 universe
python3 .claude/skills/indian-vcp-screener/scripts/screen_vcp.py --output-dir reports/

# Custom symbols
python3 .claude/skills/indian-vcp-screener/scripts/screen_vcp.py \
  --universe RELIANCE,TCS,HDFCBANK,INFY --output-dir reports/
```

**Indian Exposure Coach:**

```bash
python3 .claude/skills/indian-exposure-coach/scripts/calculate_exposure.py \
  --breadth reports/breadth_latest.json \
  --sector reports/sector_rotation_latest.json \
  --top-risk reports/indian_market_top_detector_latest.json \
  --output-dir reports/
```

**Indian Position Sizer:**

```bash
# Fixed fractional (1% risk, INR)
python3 .claude/skills/indian-position-sizer/scripts/position_sizer.py \
  --account-size 1000000 --entry 2450 --stop 2380 --risk-pct 1.0

# ATR-based with sector constraint
python3 .claude/skills/indian-position-sizer/scripts/position_sizer.py \
  --account-size 1000000 --entry 2450 --atr 45 --risk-pct 1.0 \
  --max-position-pct 10 --max-sector-pct 25 --sector Banking

# Kelly criterion (budget mode)
python3 .claude/skills/indian-position-sizer/scripts/position_sizer.py \
  --account-size 1000000 --win-rate 0.55 --avg-win 8.5 --avg-loss 5.0
```

**Indian Portfolio Manager:**

```bash
# Default: live Kite Connect with CSV fallback
python3 .claude/skills/indian-portfolio-manager/scripts/analyze_portfolio.py \
  --cash-balance 300000 --output-dir reports/

# CSV-only (offline, or when bypassing Kite)
python3 .claude/skills/indian-portfolio-manager/scripts/analyze_portfolio.py \
  --source csv --holdings-csv portfolios/my_holdings_pm.csv \
  --cash-balance 300000 --output-dir reports/
```

**Indian Dividend Review Monitor:**

```bash
# Default: live Kite Connect with CSV fallback (no input flags needed)
python3 .claude/skills/indian-dividend-review-monitor/scripts/monitor_dividends.py \
  --output-dir reports/ --web-search

# Explicit CSV
python3 .claude/skills/indian-dividend-review-monitor/scripts/monitor_dividends.py \
  --holdings-csv portfolios/my_holdings_pm.csv --output-dir reports/ --web-search

# Symbol list only (no portfolio context)
python3 .claude/skills/indian-dividend-review-monitor/scripts/monitor_dividends.py \
  --no-portfolio --symbols ITC,COALINDIA,POWERGRID --output-dir reports/
```

**Zerodha Kite Connect Setup:**

```bash
# One-time auth + holdings sanity check
python3 scripts/kite_setup.py

# Bootstrap buy-date overlay from existing CSV (preserves STCG/LTCG tags)
python3 scripts/seed_buy_dates_from_csv.py

# Force a fresh login (clears today's cached token)
python3 scripts/kite_setup.py --reset-token
```

**Indian Macro Regime Detector:**

```bash
python3 .claude/skills/indian-macro-regime-detector/scripts/macro_regime_detector.py \
  --output-dir reports/
```

**Indian Market Environment:**

```bash
python3 .claude/skills/indian-market-environment/scripts/market_environment.py \
  --output-dir reports/
```

**Indian Value-Dividend Screener:**

```bash
# Default: Nifty 500 universe
python3 .claude/skills/indian-value-dividend-screener/scripts/screen_value_dividend.py \
  --output-dir reports/

# Custom universe
python3 .claude/skills/indian-value-dividend-screener/scripts/screen_value_dividend.py \
  --universe ITC,HINDUNILVR,NESTLEIND,BRITANNIA --output-dir reports/
```

**Indian Pair Trade Screener:**

```bash
# Curated Indian sector pairs
python3 .claude/skills/indian-pair-trade-screener/scripts/screen_pairs.py \
  --output-dir reports/

# Custom pairs
python3 .claude/skills/indian-pair-trade-screener/scripts/screen_pairs.py \
  --pairs HDFCBANK/ICICIBANK,TCS/INFY --output-dir reports/
```

**Indian Trader Memory:**

```bash
# Ingest from a screener report
python3 .claude/skills/indian-trader-memory/scripts/thesis_ingest.py \
  --source indian-vcp-screener --input reports/vcp_latest.json \
  --state-dir state/theses --min-grade B

# Manual IDEA
python3 .claude/skills/indian-trader-memory/scripts/thesis_ingest.py \
  --source manual --ticker HDFCBANK --thesis-type growth_momentum \
  --thesis-statement "Trend pullback to 20w MA" \
  --target-price 1680 --stop-loss 1580 --take-profit 1900 \
  --state-dir state/theses

# Reviews due today
python3 .claude/skills/indian-trader-memory/scripts/thesis_review.py \
  --state-dir state/theses review-due

# Postmortem on a CLOSED thesis
python3 .claude/skills/indian-trader-memory/scripts/thesis_review.py \
  --state-dir state/theses --journal-dir state/journal \
  postmortem th_reliance_grw_20260101_ab12

# Summary of closed trades
python3 .claude/skills/indian-trader-memory/scripts/thesis_review.py \
  --state-dir state/theses summary
```

## Multi-Skill Workflow

### Daily Morning Trading Scan (Primary Workflow)

The flagship workflow combining all skills into a single actionable morning briefing. Invoke the `daily-morning-scan` skill, or run phases manually:

**Phase 1 — Context (parallel, ~5 min):**

1. **Economic Calendar Fetcher** → Today's high-impact events (RBI MPC, CPI, GDP)
2. **Earnings Calendar** → Companies reporting quarterly results today/this week
3. **Indian Market News Analyst** → Overnight developments, FII/DII, global cues
4. **Breadth Chart Analyst** → Nifty breadth health (% above 200 DMA)

**Phase 2 — Risk Assessment (~3 min):**
5. **Indian Sector Analyst** → Sector rotation, cycle phase, risk regime score
6. **Indian Market Top Detector** → Distribution days, top probability score
7. **Indian FTD Detector** → Bottom confirmation signals (if in correction)

**Phase 3 — Exposure Gate (~1 min):**
8. **Indian Exposure Coach** → Synthesize into exposure ceiling and recommendation

- CASH_PRIORITY → Stop here, no trades today
- REDUCE_ONLY → Only suggest trims/sells
- NEW_ENTRY_ALLOWED → Proceed to Phase 4

**Phase 4 — Trade Ideas (~5 min):**
9. **Indian Earnings Trade Analyzer** → Post-earnings momentum candidates
10. **Indian PEAD Screener** → Drift setups (red candle pullbacks → breakouts)
11. **Indian VCP Screener** → Volatility contraction breakout candidates
12. **Indian Stock Analysis** → Deep dive on top picks (optional)

**Phase 5 — Sizing & Report (~2 min):**
13. **Indian Position Sizer** → Risk-based shares for each candidate
14. Generate consolidated morning report with entry/stop/target table

This workflow produces a single morning report with market context, risk level, and 3-5 actionable trade candidates — ready before market open at 9:15 AM IST.

### Indian Portfolio Analyzer (Existing Holdings Review)

Orchestrator for reviewing an existing Indian equity portfolio. Input is a CSV of NSE/BSE holdings (no broker API). Produces a consolidated portfolio report with allocation, risk, dividend watch, and tax-aware rebalancing.

**Phase 1 — Input & Intake (~2 min):**
Validate CSV, confirm cash balance / target cash % / benchmark (default Nifty 50).

**Phase 2 — Market Context (~3 min, parallel):**

1. **Indian Market Environment** → Pre-market snapshot
2. **Indian Macro Regime Detector** → 1-2-year regime
3. **Indian Sector Analyst** → Rotation + cyclical-defensive score

**Phase 3 — Position-Level Health (~5 min):**
4. **Indian Portfolio Manager** → Per-position value, beta, drawdown, HOLD/ADD/TRIM/SELL recommendation
5. **Indian Dividend Review Monitor** → T1-T5 dividend triggers for the dividend-paying subset

**Phase 4 — Risk & Regime Synthesis (~3 min):**
6. **Indian Market Top Detector** → Tactical top risk (0-100)
7. **Indian FTD Detector** → Bottom confirmation (only if market in correction)

**Phase 5 — Tax-Aware Recommendations (~2 min):**
8. Annotate each TRIM/SELL with STCG vs LTCG + estimated tax impact
9. **Indian Position Sizer** → Shares and ₹ for ADD candidates
10. **Indian Trader Memory** → Optional IDEA registration for ADDs

**Phase 6 — Consolidated Report (~1 min):**
Single `portfolio_analysis_<date>.md` with executive summary, holdings table, dividend watch, risk profile, rebalancing plan, and next-review date.

Use when user says "analyse my portfolio", "review my holdings", "portfolio health check", or uploads a CSV.

### Indian Investment Advisor (All-Horizon Idea Generation)

Orchestrator for generating investment ideas across intraday (0-5 days), short-term (1-4 weeks), and long-term (months-years) in a single run. Produces one consolidated report with per-horizon candidate tables.

**Phase 1 — Context (~5 min, mostly parallel):**

1. **Economic Calendar Fetcher** → Today's / this-week's high-impact Indian events
2. **Earnings Calendar** → Companies reporting in next 5 trading days
3. **Indian Market News Analyst** → Overnight + 10-day news synthesis
4. **Indian Market Environment** → Pre-market snapshot (indices, USD-INR, VIX, FII/DII)
5. **Breadth Chart Analyst** → Nifty breadth posture

**Phase 2 — Risk & Regime (~3 min):**
6. **Indian Sector Analyst** → Rotation & cyclical-defensive score
7. **Indian Macro Regime Detector** → 1-2-year regime
8. **Indian Market Top Detector** → Tactical top-risk 0-100
9. **Indian FTD Detector** → Only if market in correction

**Phase 3 — Exposure Gate (~1 min):**
10. **Indian Exposure Coach** → NEW_ENTRY_ALLOWED / REDUCE_ONLY / CASH_PRIORITY
    - CASH_PRIORITY → Stop; publish "no entries today" report.
    - REDUCE_ONLY → Skip intraday + short-term; long-term value/dividend only.
    - NEW_ENTRY_ALLOWED → Proceed to Phase 4.

**Phase 4 — Multi-Horizon Idea Generation (~10 min, parallel):**

- Intraday: **Indian Earnings Trade Analyzer**, **Indian PEAD Screener** (SIGNAL_READY / BREAKOUT)
- Short-term: **Indian VCP Screener**, **Indian PEAD Screener**, **Indian Pair Trade Screener** (optional)
- Long-term: **Indian Value-Dividend Screener**, **Indian Scenario Analyzer**

**Phase 5 — Technical + Sizing + Memory (~5 min):**

- **Indian Technical Analyst** (optional, if chart image available)
- **Indian Position Sizer** (mandatory — ₹ per trade, with STT/stamp/GST/brokerage)
- **Indian Trader Memory** → Optional IDEA registration for surviving candidates

**Output:** `investment_advice_<date>.md` with intraday (5), short-term (5), long-term (5) candidates — each with entry, stop, target, shares, ₹ allocation, STCG/LTCG tag, and screener source.

Use when user says "what should I buy", "investment advice", "trade ideas today", "intraday + swing + long-term picks", or similar.

### Daily Market Monitoring (Lightweight)

A simpler version of the morning scan for context only (no trade generation):

1. **Economic Calendar Fetcher** → Check today's and upcoming Indian economic events
2. **Earnings Calendar** → Identify Indian companies reporting quarterly results
3. **Indian Market News Analyst** → Review overnight and recent developments
4. **Breadth Chart Analyst** → Assess overall Indian market health and positioning signals

### Individual Stock Research

Workflow for comprehensive research on a specific Indian stock before making an investment decision:

1. **Indian Stock Analysis** → Comprehensive fundamental and technical review (financials, valuation, promoter holding, FII/DII, chart patterns, support/resistance)
2. **Earnings Calendar** → Check upcoming quarterly results dates (catalyst timing or risk window)
3. **Indian Market News Analyst** → Review recent company-specific news and sector developments (last 10 days)
4. **Backtest Expert** → Validate entry/exit strategy with stress testing before position sizing

This workflow progresses from stock-level analysis to timing context to news environment to strategy validation — ensuring both the "what to buy" and "how to buy" questions are answered before committing capital.

## Data Sources

### Primary: openchart (NSE data, no API key)

```bash
pip install openchart
```

Used by: indian-sector-analyst, indian-market-top-detector, indian-ftd-detector, indian-earnings-trade-analyzer, indian-pead-screener, indian-vcp-screener

Provides: Historical OHLCV for NSE equities and indices, intraday and EOD, multiple timeframes.

### Fallback: yfinance (NSE/BSE via Yahoo)

```bash
pip install yfinance
```

Used as fallback when openchart fails. Symbols use `.NS` (NSE) or `.BO` (BSE) suffix. Indices: `^NSEI` (Nifty), `^NSEBANK` (Bank Nifty), `^INDIAVIX` (India VIX).

### NSE India APIs

Direct HTTP APIs from nseindia.com for:

- FII/DII daily activity data
- Index constituents (Nifty 50, 200, 500)
- Options chain / put-call ratio
- Market status and all indices data

### FMP API (US data + economic calendar)

Used only for the Economic Calendar Fetcher (India events). Not required for any of the new Indian market skills.

### Zerodha Kite Connect (live holdings, default for portfolio-aware skills)

Used by `indian-portfolio-manager`, `indian-dividend-review-monitor`,
`indian-portfolio-analyzer`, `indian-stock-analysis`, and
`daily-morning-scan` to pull live holdings. Free Personal API tier; daily
TOTP login, daily-cached access tokens at `.kite/token_<DATE>.json`,
automatic fallback to `portfolios/my_holdings_pm.csv` on any failure.

See "Zerodha Kite Connect Setup" earlier in this file for one-time setup.

### Shared Utility Modules

`_shared/nse_data_client.py` — market data:

- `NSEDataClient.get_historical_prices(symbol, days)` — OHLCV via openchart/yfinance
- `NSEDataClient.get_quote(symbol)` — Current price, 52w range
- `NSEDataClient.get_india_vix()` — India VIX level
- `NSEDataClient.get_fii_dii_data()` — FII/DII daily flows
- `NSEDataClient.get_nse_put_call_ratio()` — Nifty options PCR
- `NSEDataClient.get_index_constituents(index)` — Index member list

`_shared/kite_client.py` — live portfolio loader:

- `kite_client.load_portfolio(no_portfolio, source, csv_fallback)` — single
entry point used by all portfolio-aware scripts. Returns a list of dicts
(`symbol`, `quantity`, `avg_cost`, `buy_date`, `sector`, `account_type`,
`quantity_long_term`) or `None` when `no_portfolio=True`.
- `kite_client.get_authenticated_kite()` — returns a `KiteConnect` instance
with a valid daily-cached token (auto-runs TOTP login if needed).
- `kite_client.KiteAuthError` — raised when authentication or token
exchange fails (only when `source="kite"`; in `auto` mode these errors
trigger CSV fallback).

## Important Conventions

### SKILL.md Writing Style

- Use imperative/infinitive verb forms (e.g., "Analyze the chart", "Generate report")
- Write instructions for Claude to execute, not user instructions
- Structure: Overview → When to Use → Workflow → Output Format → Resources

### Analysis Output Requirements

All analysis outputs must:

- Be saved to the `reports/` directory (create if it does not exist)
- Include date/time stamps
- Use English language
- Provide probability assessments where applicable
- Include specific trigger levels for actionable scenarios
- After saving a report, run `python3 scripts/send_report_email.py <report-path>` to email it to configured recipients (skip silently if `email_config.json` has no recipients configured or the script exits non-zero)

### Error Handling in Scripts

Scripts should:

- Check for API keys before making requests
- Validate date ranges and input parameters
- Provide helpful error messages to stderr
- Return proper exit codes (0 for success, 1 for errors)

## Language Considerations

- All SKILL.md files are in English
- Analysis outputs are in English
- User interactions may be in any language; analysis outputs remain in English

