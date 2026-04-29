# Stocks — Claude Skills for Equity Market Analysis

A collection of [Claude Skills](https://docs.claude.com/en/docs/claude-code/skills) for **Indian (NSE/BSE)** and **US** equity markets. Each skill packages domain-specific prompts, knowledge bases, and helper scripts that Claude uses to perform market breadth analysis, news monitoring, portfolio review, screening, position sizing, and full multi-skill workflows like a daily morning scan.

> For a deep architectural overview, skill catalogue, and workflow descriptions, see [`CLAUDE.md`](./CLAUDE.md).

---

## What's inside

```
stocks/
├── .claude/skills/       # 28+ skills (breadth, news, screeners, portfolio, workflows)
│   └── _shared/          # Shared modules (NSE data client, Kite Connect client)
├── scripts/              # Repo-wide utilities (Kite auth, email reports, bundle builder)
├── portfolios/           # Local CSV portfolio files (gitignored)
├── reports/              # Generated analysis reports (gitignored)
├── state/                # Trader-memory state, cached tokens, etc.
├── .env / .env.template  # API keys (Kite, FMP, Gmail) — .env is gitignored
└── email_config.json     # Email recipient configuration (gitignored)
```

### Skill highlights

- **Workflow orchestrators**: `daily-morning-scan`, `indian-investment-advisor`, `indian-portfolio-analyzer`
- **Screeners**: VCP, PEAD, value-dividend, pair-trade, earnings-trade-analyzer
- **Risk & timing**: market-top-detector, FTD-detector, sector-analyst, macro-regime-detector, exposure-coach
- **Portfolio**: portfolio-manager, dividend-review-monitor, position-sizer, trader-memory
- **Context**: economic-calendar, earnings-calendar, market-news-analyst, market-environment
- **Stock research**: indian-stock-analysis, us-stock-analysis, technical-analyst, scenario-analyzer

---

## Setup

### 1. Prerequisites

- **Python 3.10+**
- **Claude** (Claude Code, Claude Desktop, or Cursor with Claude) — the skills are designed to be invoked by Claude

### 2. Install Python dependencies

```bash
pip install openchart yfinance requests beautifulsoup4 india-corp-actions \
    numpy pandas statsmodels pyyaml jsonschema kiteconnect pyotp
```

| Library | Used by |
| --- | --- |
| `openchart`, `yfinance`, `requests`, `beautifulsoup4` | All NSE/BSE data fetching |
| `india-corp-actions` | Earnings calendar |
| `statsmodels` | Pair-trade ADF cointegration test |
| `numpy`, `pandas` | Portfolio manager, macro regime |
| `pyyaml`, `jsonschema` | Trader memory |
| `kiteconnect`, `pyotp` | Live portfolio loading from Zerodha |

### 3. Configure environment variables

Copy the template and fill in the values you need:

```bash
cp .env.template .env
```

Then edit `.env`:

```bash
# Optional — only needed for indian-economic-calendar-fetcher (India macro events)
FMP_API_KEY=

# Optional — only needed if you want emailed reports
GMAIL_APP_PASSWORD=

# Optional — only needed for live portfolio loading (default for portfolio-aware skills)
KITE_API_KEY=
KITE_API_SECRET=
KITE_USER_ID=          # your Zerodha client ID, e.g. AB1234
KITE_PASSWORD=         # your Kite web login password
KITE_TOTP_SECRET=      # Base32 from External TOTP setup
```

**None of these are mandatory** — most skills work entirely with free public data. Add only what you need:

- **No keys at all**: most analysis, screening, news, and breadth skills work out of the box.
- **`FMP_API_KEY`**: enables the Indian economic calendar fetcher (RBI MPC, CPI, GDP, etc.).
- **`KITE_*`**: enables live holdings sync from your Zerodha account. Without it, portfolio skills fall back to a local CSV.
- **`GMAIL_APP_PASSWORD`**: enables emailing reports to recipients listed in `email_config.json`.

### 4. (Optional) Set up Zerodha Kite Connect for live portfolios

Used by `indian-portfolio-manager`, `indian-dividend-review-monitor`, `indian-portfolio-analyzer`, `indian-stock-analysis`, and `daily-morning-scan` to pull live holdings.

1. Create a Personal app (free) at <https://developers.kite.trade/apps>.
2. Set the app's **Redirect URL** to any valid HTTP URL (e.g. `http://127.0.0.1`). It does not need to point at a running server.
3. In Kite account settings, enable **External TOTP** and copy the Base32 secret.
4. Populate `KITE_*` variables in `.env`.
5. Verify the setup:

   ```bash
   python3 scripts/kite_setup.py
   ```

   This runs a TOTP login, fetches holdings, and prints the first 5 rows.

6. (Recommended) Bootstrap a buy-date overlay so STCG/LTCG tags stay accurate (Kite's API does not return purchase dates):

   ```bash
   python3 scripts/seed_buy_dates_from_csv.py
   ```

Tokens are cached daily at `.kite/token_<DATE>.json` (gitignored) and auto-refreshed via TOTP login.

> **Don't want to use Kite?** Drop a CSV at `portfolios/my_holdings_pm.csv` and pass `--source csv` (or include "no portfolio" / "generic analysis" in your prompt). All portfolio-aware skills fall back to CSV automatically when Kite credentials are missing or fail.

### 5. (Optional) Configure email reports

```bash
cp email_config_template.json email_config.json
```

Edit `email_config.json`:

```json
{
  "sender_email": "you@gmail.com",
  "recipients": ["you@gmail.com", "someone@gmail.com"],
  "subject_prefix": "[Stock Report]"
}
```

After any skill saves a report, run:

```bash
python3 scripts/send_report_email.py reports/<report-file>.md
```

Reports are skipped silently when `email_config.json` is empty or missing.

---

## Usage

Invoke a skill by asking Claude in plain English. Skill definitions auto-load based on what you ask.

| You say | Skill triggered |
| --- | --- |
| "Run my morning scan" | `daily-morning-scan` |
| "What should I buy today?" | `indian-investment-advisor` |
| "Analyze my portfolio" | `indian-portfolio-analyzer` |
| "Deep dive on RELIANCE" | `indian-stock-analysis` |
| "Find VCP setups on NSE" | `indian-vcp-screener` |
| "Detect market top risk" | `indian-market-top-detector` |
| "Size this trade" | `indian-position-sizer` |
| "What's the macro regime?" | `indian-macro-regime-detector` |
| "Analyze AAPL" | `us-stock-analysis` |

You can also run helper scripts directly — see the **Running Helper Scripts** section in [`CLAUDE.md`](./CLAUDE.md) for the full command reference.

---

## Outputs

All analyses are saved to `reports/` (gitignored) as timestamped Markdown files. Reports include probability assessments, trigger levels, and actionable recommendations. Both `reports/` and `portfolios/` are excluded from version control to keep personal data out of git.

---

## Notes

- All output is in **English**, all monetary values are in **INR (₹)** for Indian skills and **USD ($)** for US skills.
- Indian tax conventions follow **FY 2026** rules (STCG 20%, LTCG 12.5% above ₹1.25 L exempt, 365-day cutoff).
- This repo contains analysis tooling only — it does **not** place trades or manage live capital.
