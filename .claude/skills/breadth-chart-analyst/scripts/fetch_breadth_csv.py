#!/usr/bin/env python3
"""
Fetch and analyze Indian market breadth data via web-scraping.

Data source for Indian Market Breadth analysis, using web-scraping from
publicly available Indian financial data sources.
Uses only stdlib (urllib.request + json + html.parser) -- no external dependencies.

Data Sources:
  - NSE India: Market breadth (advances/declines) from NSE website
  - Chartink.com: Nifty 50 stocks above 200DMA scanner data
  - Trendlyne.com: Market breadth indicators

Note: Web-scraping sources may change their format. If a source fails,
the script falls back to the next available source.
"""

import argparse
import json
import sys
import urllib.request
from dataclasses import asdict, dataclass
from html.parser import HTMLParser
from typing import Optional

# --- Constants ---

NSE_MARKET_STATUS_URL = "https://www.nseindia.com/api/marketStatus"
NSE_BROAD_MARKET_URL = "https://www.nseindia.com/api/equity-stockIndices?index=BROAD%20MARKET%20INDICES"

INDIAN_SECTORS = [
    "IT",
    "Banking",
    "Pharma",
    "FMCG",
    "Auto",
    "Energy",
    "Metals",
    "Realty",
    "Infrastructure",
    "Financial Services",
    "Media",
    "PSU Bank",
    "Private Bank",
]

# --- Threshold classifications ---

BREADTH_200MA_THRESHOLDS = [
    (60.0, "healthy"),
    (50.0, "narrow_rally"),
    (40.0, "caution"),
    (0.0, "fragile"),
]

BREADTH_8MA_THRESHOLDS = [
    (73.0, "overbought"),
    (60.0, "healthy_bullish"),
    (40.0, "neutral"),
    (23.0, "bearish"),
    (0.0, "oversold"),
]

UPTREND_THRESHOLDS = [
    (37.0, "overbought"),
    (30.0, "neutral_bullish"),
    (20.0, "neutral"),
    (15.0, "neutral_bearish"),
    (0.0, "bearish"),
]


# --- Data classes ---


@dataclass
class BreadthData:
    date: str
    nifty50_price: Optional[float]
    breadth_raw: Optional[float]
    breadth_200ma: Optional[float]
    breadth_8ma: Optional[float]
    trend: Optional[str]


@dataclass
class UptrendData:
    date: str
    ratio: Optional[float]
    ma_10: Optional[float]
    slope: Optional[float]
    trend: Optional[str]


@dataclass
class SectorData:
    sector: str
    ratio: Optional[float]
    ma_10: Optional[float]
    trend: Optional[str]
    slope: Optional[float]
    status: Optional[str]


@dataclass
class AnalysisResult:
    # Breadth
    breadth_date: str
    breadth_200ma: float
    breadth_200ma_class: str
    breadth_8ma: float
    breadth_8ma_class: str
    dead_cross: bool
    cross_diff: float
    breadth_trend: str
    # Uptrend
    uptrend_date: str
    uptrend_ratio: float
    uptrend_color: str
    uptrend_class: str
    uptrend_ma10: float
    uptrend_slope: float
    uptrend_trend: str
    # Sectors
    sectors: list


# --- Classification helpers ---


def classify_value(value: float, thresholds: list) -> str:
    """Classify a value based on threshold ranges (descending order)."""
    for threshold, label in thresholds:
        if value >= threshold:
            return label
    return thresholds[-1][1]


def classify_breadth_200ma(value: float) -> str:
    return classify_value(value, BREADTH_200MA_THRESHOLDS)


def classify_breadth_8ma(value: float) -> str:
    return classify_value(value, BREADTH_8MA_THRESHOLDS)


def classify_uptrend(value: float) -> str:
    return classify_value(value, UPTREND_THRESHOLDS)


def is_dead_cross(breadth_8ma: float, breadth_200ma: float) -> bool:
    """Dead cross = 8MA below 200MA."""
    return breadth_8ma < breadth_200ma


def uptrend_color(trend: Optional[str]) -> str:
    """Convert trend string to color: up/1 -> GREEN, down/-1 -> RED."""
    if trend is None:
        return "UNKNOWN"
    t = trend.strip().lower()
    if t in ("up", "uptrend", "1"):
        return "GREEN"
    elif t in ("down", "downtrend", "-1"):
        return "RED"
    return "UNKNOWN"


# --- Web-scraping helpers ---


def _make_request(url: str, timeout: int = 30) -> str:
    """Make an HTTP request with browser-like headers (needed for NSE)."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/html, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "identity",
    }
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8")


def fetch_nse_data(timeout: int = 30) -> dict:
    """
    Attempt to fetch market data from NSE India API.

    Returns dict with available data or empty dict on failure.
    NSE APIs require session cookies and may block direct requests.
    """
    try:
        text = _make_request(NSE_BROAD_MARKET_URL, timeout)
        return json.loads(text)
    except Exception:
        return {}


# --- Placeholder data fetching ---


def fetch_breadth_data() -> list:
    """
    Fetch Indian market breadth data.

    Attempts web-scraping from available sources. If all sources fail,
    returns empty list (caller should handle gracefully).

    Currently a placeholder that returns empty -- to be populated when
    a reliable Indian breadth CSV/API source is identified.
    """
    print(
        "NOTE: Indian market breadth CSV source not yet configured. "
        "Use chart image analysis as primary data source.",
        file=sys.stderr,
    )
    return []


def fetch_uptrend_data() -> list:
    """
    Fetch Indian market uptrend ratio data.

    Currently a placeholder -- returns empty list.
    """
    return []


def fetch_sector_data() -> list:
    """
    Fetch Indian sector summary data.

    Currently a placeholder -- returns empty list.
    """
    return []


def _float_or_none(val) -> Optional[float]:
    """Convert to float or return None."""
    if val is None:
        return None
    val = str(val).strip()
    if val == "" or val.lower() in ("na", "nan", "none", "null"):
        return None
    return float(val)


# --- Analysis ---


def analyze(
    breadth_rows: list,
    uptrend_rows: list,
    sector_rows: list,
    days: int = 1,
) -> AnalysisResult:
    """Analyze the latest breadth data and return structured result."""
    if not breadth_rows:
        raise ValueError("No breadth data available")
    latest_breadth = breadth_rows[-1]

    if not uptrend_rows:
        raise ValueError("No uptrend data available")
    latest_uptrend = uptrend_rows[-1]

    b200 = latest_breadth.breadth_200ma
    b8 = latest_breadth.breadth_8ma
    if b200 is None or b8 is None:
        raise ValueError(f"Missing breadth MA values for {latest_breadth.date}")

    b200_pct = b200 * 100.0 if b200 <= 1.0 else b200
    b8_pct = b8 * 100.0 if b8 <= 1.0 else b8

    ratio = latest_uptrend.ratio
    if ratio is None:
        raise ValueError(f"Missing uptrend ratio for {latest_uptrend.date}")
    ratio_pct = ratio * 100.0 if ratio <= 1.0 else ratio

    ma10 = latest_uptrend.ma_10
    ma10_pct = (ma10 * 100.0 if ma10 <= 1.0 else ma10) if ma10 is not None else 0.0

    slope = latest_uptrend.slope if latest_uptrend.slope is not None else 0.0

    cross_diff = b8_pct - b200_pct

    sectors = []
    for s in sector_rows:
        r = s.ratio
        if r is not None:
            r_pct = r * 100.0 if r <= 1.0 else r
        else:
            r_pct = None
        sectors.append(
            {
                "sector": s.sector,
                "ratio": r_pct,
                "trend": s.trend,
                "status": s.status,
            }
        )

    return AnalysisResult(
        breadth_date=latest_breadth.date,
        breadth_200ma=round(b200_pct, 2),
        breadth_200ma_class=classify_breadth_200ma(b200_pct),
        breadth_8ma=round(b8_pct, 2),
        breadth_8ma_class=classify_breadth_8ma(b8_pct),
        dead_cross=is_dead_cross(b8_pct, b200_pct),
        cross_diff=round(cross_diff, 2),
        breadth_trend=latest_breadth.trend or "UNKNOWN",
        uptrend_date=latest_uptrend.date,
        uptrend_ratio=round(ratio_pct, 2),
        uptrend_color=uptrend_color(latest_uptrend.trend),
        uptrend_class=classify_uptrend(ratio_pct),
        uptrend_ma10=round(ma10_pct, 2),
        uptrend_slope=round(slope, 4),
        uptrend_trend=latest_uptrend.trend or "UNKNOWN",
        sectors=sectors,
    )


# --- Output formatting ---


def format_human(result: AnalysisResult) -> str:
    """Format analysis result as human-readable text."""
    lines = []
    lines.append("=" * 60)
    lines.append(f"Breadth Data (Indian Market) - {result.breadth_date}")
    lines.append("=" * 60)
    lines.append("")

    lines.append("--- Market Breadth (Nifty 50) ---")
    lines.append(
        f"200-Day MA: {result.breadth_200ma:.2f}% ({result.breadth_200ma_class} "
        f"({_threshold_range(result.breadth_200ma, BREADTH_200MA_THRESHOLDS)}))"
    )
    lines.append(
        f"8-Day MA:   {result.breadth_8ma:.2f}% ({result.breadth_8ma_class} "
        f"({_threshold_range(result.breadth_8ma, BREADTH_8MA_THRESHOLDS)}))"
    )

    cross_sign = "+" if result.cross_diff >= 0 else ""
    cross_desc = (
        "8MA ABOVE -- NO dead cross" if not result.dead_cross else "8MA BELOW -- DEAD CROSS"
    )
    lines.append(f"8MA vs 200MA: {cross_sign}{result.cross_diff:.2f}pt ({cross_desc})")
    lines.append(f"Trend: {result.breadth_trend.upper()}")
    lines.append("")

    lines.append("--- Uptrend Ratio (Indian Markets) ---")
    lines.append(
        f"Current: {result.uptrend_ratio:.2f}% {result.uptrend_color} ({result.uptrend_class})"
    )
    lines.append(
        f"10MA: {result.uptrend_ma10:.2f}%, "
        f"Slope: {result.uptrend_slope:+.4f}, "
        f"Trend: {result.uptrend_trend.upper()}"
    )
    lines.append("")

    if result.sectors:
        lines.append("--- Sector Summary ---")
        overbought = [s for s in result.sectors if s.get("status", "").lower() == "overbought"]
        oversold = [s for s in result.sectors if s.get("status", "").lower() == "oversold"]
        uptrend_sectors = [
            s for s in result.sectors if s.get("trend", "").lower() in ("up", "uptrend")
        ]
        downtrend_sectors = [
            s for s in result.sectors if s.get("trend", "").lower() in ("down", "downtrend")
        ]

        if overbought:
            ob_str = ", ".join(
                f"{s['sector']} ({s['ratio']:.1f}%)" if s["ratio"] else s["sector"]
                for s in overbought
            )
            lines.append(f"Overbought: {ob_str}")
        if oversold:
            os_str = ", ".join(
                f"{s['sector']} ({s['ratio']:.1f}%)" if s["ratio"] else s["sector"]
                for s in oversold
            )
            lines.append(f"Oversold: {os_str}")
        if uptrend_sectors:
            up_str = ", ".join(
                f"{s['sector']} ({s['ratio']:.1f}%)" if s["ratio"] else s["sector"]
                for s in uptrend_sectors
            )
            lines.append(f"Uptrend: {up_str}")
        if downtrend_sectors:
            dn_str = ", ".join(
                f"{s['sector']} ({s['ratio']:.1f}%)" if s["ratio"] else s["sector"]
                for s in downtrend_sectors
            )
            lines.append(f"Downtrend: {dn_str}")

    lines.append("")
    lines.append("=" * 60)
    return "\n".join(lines)


def format_json(result: AnalysisResult) -> str:
    """Format analysis result as JSON."""
    return json.dumps(asdict(result), indent=2, ensure_ascii=False)


def _threshold_range(value: float, thresholds: list) -> str:
    """Return a human-readable description of the threshold range."""
    for i, (threshold, _) in enumerate(thresholds):
        if value >= threshold:
            if i == 0:
                return f">={threshold}%"
            else:
                upper = thresholds[i - 1][0]
                return f"{threshold}-{upper}%"
    last_threshold = thresholds[-1][0]
    return f"<{last_threshold}%"


# --- CLI ---


def main():
    parser = argparse.ArgumentParser(
        description="Fetch and analyze Indian market breadth data"
    )
    parser.add_argument("--json", action="store_true", help="Output in JSON format")
    parser.add_argument(
        "--days",
        type=int,
        default=1,
        help="Number of recent days to analyze (default: 1)",
    )
    args = parser.parse_args()

    try:
        breadth_rows = fetch_breadth_data()
        uptrend_rows = fetch_uptrend_data()
        sector_rows = fetch_sector_data()

        if not breadth_rows and not uptrend_rows:
            print(
                "WARNING: No data sources returned data.\n"
                "Indian market breadth web-scraping sources are not yet fully configured.\n"
                "Please use chart image analysis as the primary data source.\n"
                "\n"
                "To use this script, configure data source URLs in the script or\n"
                "provide breadth chart images for visual analysis.",
                file=sys.stderr,
            )
            sys.exit(1)

        result = analyze(breadth_rows, uptrend_rows, sector_rows, days=args.days)

        if args.json:
            print(format_json(result))
        else:
            print(format_human(result))

    except urllib.error.URLError as e:
        print(f"ERROR: Failed to fetch data: {e}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"ERROR: Data analysis failed: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
