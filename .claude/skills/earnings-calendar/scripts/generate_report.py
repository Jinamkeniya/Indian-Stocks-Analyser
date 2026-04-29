#!/usr/bin/env python3
"""
Indian Earnings Calendar Report Generator

Generates formatted markdown reports from Indian earnings data JSON.

Usage:
    # Output to stdout
    python generate_report.py earnings_data.json

    # Output to file
    python generate_report.py earnings_data.json earnings_calendar.md

    # Help
    python generate_report.py --help
"""

import json
import sys
from collections import defaultdict
from datetime import datetime


def load_earnings_data(filepath: str) -> list[dict]:
    """Load earnings data from JSON file"""
    try:
        with open(filepath) as f:
            content = f.read()

            json_start = content.find("[")
            if json_start != -1:
                content = content[json_start:]

            data = json.loads(content)

            if not isinstance(data, list):
                print("ERROR: JSON file must contain an array of earnings data", file=sys.stderr)
                sys.exit(1)

            return data

    except FileNotFoundError:
        print(f"ERROR: File not found: {filepath}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid JSON in file: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"ERROR: Unexpected error reading file: {e}", file=sys.stderr)
        sys.exit(1)


def group_by_date(earnings: list[dict]) -> dict:
    """Group earnings by date"""
    by_date = defaultdict(list)

    for stock in earnings:
        date = stock.get("date")
        if date:
            by_date[date].append(stock)

    return by_date


def calculate_summary_stats(earnings: list[dict]) -> dict:
    """Calculate summary statistics for Indian earnings"""
    total = len(earnings)

    large_cap_inr = 20_000_00_00_000  # ₹20,000 Cr threshold for large-cap
    large_cap = sum(1 for s in earnings if (s.get("marketCap", 0) * 85) >= large_cap_inr)
    mid_cap = total - large_cap

    sectors = defaultdict(int)
    for stock in earnings:
        sector = stock.get("sector", "N/A")
        sectors[sector] += 1

    by_date = group_by_date(earnings)
    if by_date:
        peak = max(by_date.items(), key=lambda x: len(x[1]))
        peak_date, peak_data = peak
        peak_count = len(peak_data)
    else:
        peak_date = "N/A"
        peak_count = 0

    nse_count = sum(1 for s in earnings if s.get("exchange", "NSE") == "NSE")
    bse_count = sum(1 for s in earnings if s.get("exchange") == "BSE")

    return {
        "total": total,
        "large_cap": large_cap,
        "mid_cap": mid_cap,
        "sectors": dict(sectors),
        "peak_date": peak_date,
        "peak_count": peak_count,
        "nse_count": nse_count,
        "bse_count": bse_count,
    }


def get_day_name(date_str: str) -> str:
    """Convert date string to full day name"""
    date_obj = datetime.strptime(date_str, "%Y-%m-%d")
    return date_obj.strftime("%A, %B %d, %Y")


def format_revenue_inr(revenue: float) -> str:
    """Format revenue in Indian notation"""
    if revenue is None or revenue == 0:
        return "N/A"

    inr = revenue * 85

    if inr >= 1e12:
        return f"₹{inr / 1e12:.1f}L Cr"
    elif inr >= 1e10:
        return f"₹{inr / 1e7:,.0f} Cr"
    elif inr >= 1e7:
        return f"₹{inr / 1e7:.0f} Cr"
    elif revenue >= 1e9:
        return f"${revenue / 1e9:.1f}B"
    elif revenue >= 1e6:
        return f"${revenue / 1e6:.0f}M"
    else:
        return f"${revenue:,.0f}"


def generate_report(earnings: list[dict]) -> str:
    """Generate markdown earnings calendar report for Indian stocks"""
    if not earnings:
        return "# Indian Earnings Calendar\n\nNo earnings data available.\n"

    stats = calculate_summary_stats(earnings)
    by_date = group_by_date(earnings)

    dates = sorted(by_date.keys())
    if dates:
        start_date = datetime.strptime(dates[0], "%Y-%m-%d")
        end_date = datetime.strptime(dates[-1], "%Y-%m-%d")
        date_range = f"{start_date.strftime('%B %d')} to {end_date.strftime('%B %d, %Y')}"
    else:
        date_range = "Unknown"

    top5 = sorted(earnings, key=lambda x: x.get("marketCap", 0), reverse=True)[:5]

    report = f"""# Upcoming Indian Earnings Calendar - Week of {date_range}

**Report Generated**: {datetime.now().strftime("%B %d, %Y")}
**Data Source**: NSE India / india-corp-actions + FMP API
**Market**: NSE / BSE (Indian Stock Market)
**Coverage Period**: Next 7 days
**Total Companies**: {stats["total"]}

---

## Executive Summary

- **Total Companies Reporting**: {stats["total"]}
- **Large Cap (>₹20,000 Cr)**: {stats["large_cap"]}
- **Mid Cap (₹5,000-20,000 Cr)**: {stats["mid_cap"]}
- **Peak Day**: {get_day_name(stats["peak_date"]).split(",")[0] if stats["peak_date"] != "N/A" else "N/A"} ({stats["peak_count"]} companies)

---

"""

    for date in dates:
        day_name = get_day_name(date)
        stocks = by_date[date]

        report += f"## {day_name}\n\n"

        if not stocks:
            report += "*No quarterly results announcements*\n\n"
        else:
            report += "| Ticker | Company | Market Cap | Sector | Purpose |\n"
            report += "|--------|---------|------------|--------|--------|\n"

            display_stocks = sorted(stocks, key=lambda x: x.get("marketCap", 0), reverse=True)[:40]

            for stock in display_stocks:
                ticker = stock.get("symbol", "N/A")
                company = stock.get("companyName", "N/A")[:40]
                mcap = stock.get("marketCapFormatted", "N/A")
                sector = stock.get("sector", "N/A")[:20]
                purpose = stock.get("purpose", "Quarterly Results")[:35]

                report += f"| {ticker} | {company} | {mcap} | {sector} | {purpose} |\n"

            if len(stocks) > 40:
                report += f"\n*Showing top 40 of {len(stocks)} companies by market cap*\n"

            report += "\n"

        report += "---\n\n"

    report += "## Key Observations\n\n### Highest Market Cap Companies This Week\n"

    has_mcap_data = any(s.get("marketCap", 0) > 0 for s in top5)

    if has_mcap_data:
        for i, stock in enumerate(top5, 1):
            if stock.get("marketCap", 0) == 0:
                continue
            date_str = datetime.strptime(stock["date"], "%Y-%m-%d").strftime("%a")
            company = stock.get("companyName", stock.get("symbol"))
            ticker = stock.get("symbol", "N/A")
            mcap = stock.get("marketCapFormatted", "N/A")
            report += f"{i}. {company} ({ticker}) - {mcap} - {date_str}\n"
    else:
        report += "*Market cap data unavailable — install FMP API key for enrichment*\n"

    report += "\n### Sector Distribution\n"
    top_sectors = sorted(stats["sectors"].items(), key=lambda x: x[1], reverse=True)[:5]
    for sector, count in top_sectors:
        report += f"- **{sector}**: {count} companies\n"

    peak_day_name = get_day_name(stats["peak_date"]).split(",")[0] if stats["peak_date"] != "N/A" else "N/A"
    report += f"""
### Trading Considerations
- **Peak Day**: {peak_day_name} with {stats["peak_count"]} quarterly results announcements
- **Market Hours**: NSE/BSE trade 9:15 AM - 3:30 PM IST
- **Results Timing**: Most Indian companies announce results after market hours or during board meetings
- **Impact**: Results typically affect stock price at next trading session open

---

## Indian Market Timing Reference

- **Board Meeting Results**: Companies announce quarterly results during board meetings, typically after market hours (post 3:30 PM IST)
- **Exchange Filings**: Results are filed with NSE/BSE immediately after board approval
- **Pre-Open Session**: 9:00 - 9:15 AM IST — price discovery based on overnight results
- **Regular Trading**: 9:15 AM - 3:30 PM IST
- **Post-Market**: 3:40 - 4:00 PM IST

---

## Data Notes

- **Market Cap Categories (Indian Context)**:
  - Large Cap: >₹20,000 Cr (Top 100 by market cap on NSE)
  - Mid Cap: ₹5,000-20,000 Cr (101st-250th by market cap)
  - Small Cap: <₹5,000 Cr (251st onwards)

- **Data Sources**:
  - **Primary**: NSE India board meetings / india-corp-actions package
  - **Enrichment**: Financial Modeling Prep (FMP) API for market cap and sector data
  - **Note**: Market cap shown in ₹ Cr (Indian Rupees Crores, 1 Cr = 10 Million)

- **Data Freshness**: Board meeting dates can change. Verify critical dates through NSE/BSE corporate filings or company investor relations websites.

- **Quarterly Reporting**: Indian companies follow fiscal year April-March. Quarters are Q1 (Apr-Jun), Q2 (Jul-Sep), Q3 (Oct-Dec), Q4 (Jan-Mar).

---

## Additional Resources

- **NSE India Corporate Filings**: https://www.nseindia.com/companies-listing/corporate-filings-board-meetings
- **BSE India Corporate Filings**: https://www.bseindia.com/corporates/ann.html
- **Moneycontrol Results Calendar**: https://www.moneycontrol.com/markets/earnings/results-calendar
- **Trendlyne Earnings Calendar**: https://trendlyne.com/research/latest-results/

---

*Report generated using NSE India data + FMP API enrichment. Data current as of report generation time. Always verify results dates through official NSE/BSE corporate filings.*
"""

    return report


def print_usage():
    """Print usage instructions"""
    print("Indian Earnings Calendar Report Generator", file=sys.stderr)
    print("", file=sys.stderr)
    print("Usage:", file=sys.stderr)
    print("  python generate_report.py INPUT_JSON [OUTPUT_FILE]", file=sys.stderr)
    print("", file=sys.stderr)
    print("Arguments:", file=sys.stderr)
    print("  INPUT_JSON   Path to earnings data JSON file (required)", file=sys.stderr)
    print(
        "  OUTPUT_FILE  Path to output markdown file (optional, defaults to stdout)",
        file=sys.stderr,
    )
    print("", file=sys.stderr)
    print("Examples:", file=sys.stderr)
    print("  python generate_report.py earnings_data.json", file=sys.stderr)
    print("  python generate_report.py earnings_data.json earnings_calendar.md", file=sys.stderr)
    print("", file=sys.stderr)
    print("Input JSON format:", file=sys.stderr)
    print(
        "  Array of earnings objects with fields: symbol, companyName, date,",
        file=sys.stderr,
    )
    print(
        "  marketCap, marketCapFormatted, sector, purpose", file=sys.stderr
    )


def main():
    """Main execution"""
    if len(sys.argv) > 1 and sys.argv[1] in ["-h", "--help", "help"]:
        print_usage()
        sys.exit(0)

    if len(sys.argv) < 2:
        print("ERROR: Missing required argument", file=sys.stderr)
        print("", file=sys.stderr)
        print_usage()
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None

    print(f"📄 Loading earnings data from: {input_file}", file=sys.stderr)
    earnings = load_earnings_data(input_file)
    print(f"✓ Loaded {len(earnings)} companies", file=sys.stderr)

    print("📝 Generating Indian earnings calendar report...", file=sys.stderr)
    report = generate_report(earnings)

    if output_file:
        with open(output_file, "w") as f:
            f.write(report)
        print(f"✓ Report saved to: {output_file}", file=sys.stderr)
    else:
        print(report)


if __name__ == "__main__":
    main()
