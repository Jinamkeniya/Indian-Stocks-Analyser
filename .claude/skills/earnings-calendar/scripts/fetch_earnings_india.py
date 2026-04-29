#!/usr/bin/env python3
"""
Indian Earnings Calendar Fetcher

Retrieves upcoming quarterly results announcements for Indian stocks (NSE/BSE)
using the india-corp-actions package (free, no API key) and enriches with
company profile data from FMP API.

Usage:
    # Primary mode: india-corp-actions (no API key needed)
    python fetch_earnings_india.py 2026-03-23 2026-03-30

    # With FMP enrichment (market cap, sector)
    export FMP_API_KEY="your-key"
    python fetch_earnings_india.py 2026-03-23 2026-03-30

    # With FMP API key as argument
    python fetch_earnings_india.py 2026-03-23 2026-03-30 YOUR_FMP_KEY

    # Help
    python fetch_earnings_india.py --help
"""

import json
import os
import sys
from datetime import datetime
from typing import Optional

import requests


class IndianEarningsCalendar:
    """Indian Earnings Calendar client using NSE board meetings data + FMP for enrichment"""

    FMP_BASE_URL = "https://financialmodelingprep.com/api/v3"
    NSE_BASE_URL = "https://www.nseindia.com"
    MIN_MARKET_CAP = 5_000_00_00_000  # ₹5,000 Cr (approx $600M) — mid-cap threshold for India
    INDIAN_EXCHANGES = ["NSE", "BSE"]

    NSE_HEADERS = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.nseindia.com/",
    }

    def __init__(self, fmp_api_key: Optional[str] = None):
        self.fmp_api_key = fmp_api_key
        self._nse_session = None

    def _get_nse_session(self) -> requests.Session:
        """Create an NSE session with required cookies"""
        if self._nse_session is None:
            self._nse_session = requests.Session()
            self._nse_session.headers.update(self.NSE_HEADERS)
            try:
                self._nse_session.get(self.NSE_BASE_URL, timeout=10)
            except Exception:
                pass
        return self._nse_session

    def fetch_board_meetings_nse(self) -> Optional[list[dict]]:
        """
        Fetch upcoming board meetings from NSE for quarterly results.
        NSE board meetings page lists companies announcing results.

        Returns:
            List of board meeting entries or None on error
        """
        session = self._get_nse_session()
        url = f"{self.NSE_BASE_URL}/api/corporate-board-meetings?index=equities"

        try:
            response = session.get(url, timeout=30)
            if response.status_code != 200:
                print(f"⚠️  NSE API returned status {response.status_code}", file=sys.stderr)
                return None

            data = response.json()
            print(f"✓ Retrieved {len(data)} board meeting entries from NSE", file=sys.stderr)
            return data

        except requests.exceptions.Timeout:
            print("⚠️  NSE API timeout", file=sys.stderr)
            return None
        except Exception as e:
            print(f"⚠️  NSE API error: {str(e)}", file=sys.stderr)
            return None

    def fetch_earnings_india_corp_actions(self, start_date: str, end_date: str) -> Optional[list[dict]]:
        """
        Fetch upcoming quarterly results using india-corp-actions package.

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            List of upcoming results entries or None on error
        """
        try:
            from india_corp_actions import IndiaCorpActions

            client = IndiaCorpActions()

            print("✓ Using india-corp-actions package for results calendar...", file=sys.stderr)

            df = client.get_board_meetings()

            if df is None or df.empty:
                print("⚠️  No board meetings data returned", file=sys.stderr)
                return []

            results = []
            for _, row in df.iterrows():
                symbol = str(row.get("symbol", "")).strip()
                company_name = str(row.get("company_name", symbol)).strip()
                purpose = str(row.get("details", "")).strip().lower()

                if not any(kw in purpose for kw in ["financial result", "quarterly", "results", "result"]):
                    continue

                meeting_date_raw = row.get("bm_date") or row.get("ex_date") or row.get("record_date")
                if meeting_date_raw is None:
                    continue

                if hasattr(meeting_date_raw, "strftime"):
                    meeting_date = meeting_date_raw.strftime("%Y-%m-%d")
                else:
                    meeting_date = str(meeting_date_raw).strip()
                    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d-%b-%Y", "%d/%m/%Y"):
                        try:
                            meeting_date = datetime.strptime(meeting_date, fmt).strftime("%Y-%m-%d")
                            break
                        except ValueError:
                            continue

                if meeting_date < start_date or meeting_date > end_date:
                    continue

                results.append({
                    "symbol": symbol,
                    "companyName": company_name,
                    "date": meeting_date,
                    "purpose": str(row.get("details", "")).strip(),
                    "source": "NSE",
                })

            print(f"✓ Found {len(results)} quarterly results announcements", file=sys.stderr)
            return results

        except ImportError:
            print("⚠️  india-corp-actions package not installed", file=sys.stderr)
            print("Install: pip install india-corp-actions", file=sys.stderr)
            return None
        except Exception as e:
            print(f"⚠️  india-corp-actions error: {str(e)}", file=sys.stderr)
            return None

    def fetch_nse_board_meetings_direct(self, start_date: str, end_date: str) -> Optional[list[dict]]:
        """
        Directly fetch board meetings from NSE API (fallback if india-corp-actions unavailable).

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            List of board meeting entries filtered for results or None on error
        """
        session = self._get_nse_session()
        url = f"{self.NSE_BASE_URL}/api/corporate-board-meetings?index=equities"

        try:
            response = session.get(url, timeout=30)
            if response.status_code != 200:
                print(f"⚠️  NSE API returned status {response.status_code}", file=sys.stderr)
                return None

            data = response.json()
            if not isinstance(data, list):
                print("⚠️  Unexpected NSE API response format", file=sys.stderr)
                return None

            results = []
            for entry in data:
                purpose = str(entry.get("bm_purpose", "")).lower()
                if not any(kw in purpose for kw in ["financial result", "quarterly", "results", "result"]):
                    continue

                meeting_date = entry.get("bm_date", "")
                if isinstance(meeting_date, str):
                    for fmt in ("%d-%b-%Y", "%Y-%m-%d", "%d-%m-%Y"):
                        try:
                            meeting_date = datetime.strptime(meeting_date, fmt).strftime("%Y-%m-%d")
                            break
                        except ValueError:
                            continue

                if meeting_date < start_date or meeting_date > end_date:
                    continue

                results.append({
                    "symbol": entry.get("bm_symbol", entry.get("symbol", "")),
                    "companyName": entry.get("bm_company", entry.get("company_name", "")),
                    "date": meeting_date,
                    "purpose": entry.get("bm_purpose", ""),
                    "source": "NSE",
                })

            print(f"✓ Retrieved {len(results)} results announcements from NSE direct API", file=sys.stderr)
            return results

        except requests.exceptions.Timeout:
            print("⚠️  NSE API timeout", file=sys.stderr)
            return None
        except Exception as e:
            print(f"⚠️  NSE direct API error: {str(e)}", file=sys.stderr)
            return None

    def fetch_earnings_fmp(self, start_date: str, end_date: str) -> Optional[list[dict]]:
        """
        Fetch Indian earnings from FMP API (covers NSE-listed companies with .NS suffix).

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            List of earnings announcements or None on error
        """
        if not self.fmp_api_key:
            print("⚠️  FMP API key not available, skipping FMP data", file=sys.stderr)
            return None

        url = f"{self.FMP_BASE_URL}/earning_calendar"
        params = {"from": start_date, "to": end_date}

        try:
            response = requests.get(
                url, params=params, headers={"apikey": self.fmp_api_key}, timeout=30
            )

            if response.status_code == 401:
                print("⚠️  FMP: Invalid API key", file=sys.stderr)
                return None

            if response.status_code == 429:
                print("⚠️  FMP: Rate limit exceeded", file=sys.stderr)
                return None

            response.raise_for_status()
            data = response.json()

            if isinstance(data, dict) and "Error Message" in data:
                print(f"⚠️  FMP API Error: {data['Error Message']}", file=sys.stderr)
                return None

            indian_earnings = [
                e for e in data
                if e.get("symbol", "").endswith(".NS") or e.get("symbol", "").endswith(".BO")
            ]

            print(f"✓ FMP: Found {len(indian_earnings)} Indian earnings (from {len(data)} total)", file=sys.stderr)
            return indian_earnings

        except Exception as e:
            print(f"⚠️  FMP API error: {str(e)}", file=sys.stderr)
            return None

    def fetch_company_profiles_fmp(self, symbols: list[str]) -> dict[str, dict]:
        """
        Fetch company profiles from FMP API for market cap and sector data.
        Tries both NSE suffix (.NS) and plain symbol.

        Args:
            symbols: List of NSE ticker symbols (without suffix)

        Returns:
            Dictionary mapping symbol to profile data
        """
        if not self.fmp_api_key:
            return {}

        profiles = {}
        batch_size = 50

        nse_symbols = [f"{s}.NS" for s in symbols if not s.endswith((".NS", ".BO"))]
        all_symbols = nse_symbols + [s for s in symbols if s.endswith((".NS", ".BO"))]

        print(f"✓ Fetching FMP profiles for {len(all_symbols)} Indian companies...", file=sys.stderr)

        for i in range(0, len(all_symbols), batch_size):
            batch = all_symbols[i : i + batch_size]
            symbols_str = ",".join(batch)
            url = f"{self.FMP_BASE_URL}/profile/{symbols_str}"

            try:
                response = requests.get(
                    url, headers={"apikey": self.fmp_api_key}, timeout=30
                )
                response.raise_for_status()

                for profile in response.json():
                    if isinstance(profile, dict):
                        sym = profile.get("symbol", "")
                        base_sym = sym.replace(".NS", "").replace(".BO", "")
                        profiles[base_sym] = profile
                        profiles[sym] = profile

                print(f"  ✓ Batch {i // batch_size + 1}: {len(batch)} profiles", file=sys.stderr)

            except Exception as e:
                print(f"  ⚠️  Batch {i // batch_size + 1} failed: {str(e)}", file=sys.stderr)
                continue

        print(f"✓ Retrieved {len(profiles)} company profiles from FMP", file=sys.stderr)
        return profiles

    def enrich_with_profiles(self, earnings: list[dict], profiles: dict[str, dict]) -> list[dict]:
        """
        Enrich earnings data with FMP profile information (market cap, sector).

        Args:
            earnings: List of earnings announcements
            profiles: Dictionary of company profiles

        Returns:
            Enriched list of earnings
        """
        enriched = []
        for earning in earnings:
            symbol = earning.get("symbol", "")
            profile = profiles.get(symbol) or profiles.get(f"{symbol}.NS")

            if profile:
                earning["marketCap"] = profile.get("mktCap", 0)
                earning["sector"] = profile.get("sector", "N/A")
                earning["industry"] = profile.get("industry", "N/A")
                earning["exchange"] = profile.get("exchangeShortName", "NSE")
                if not earning.get("companyName") or earning["companyName"] == symbol:
                    earning["companyName"] = profile.get("companyName", symbol)
            else:
                earning.setdefault("marketCap", 0)
                earning.setdefault("sector", "N/A")
                earning.setdefault("industry", "N/A")
                earning.setdefault("exchange", "NSE")

            enriched.append(earning)

        return enriched

    def filter_by_market_cap(self, earnings: list[dict]) -> list[dict]:
        """
        Filter earnings by minimum market cap (₹5,000 Cr / ~$600M).
        Companies without market cap data are included to avoid missing important results.

        Args:
            earnings: List of earnings announcements

        Returns:
            Filtered list of earnings
        """
        filtered = []
        no_mcap_count = 0

        for earning in earnings:
            mcap = earning.get("marketCap", 0)
            if mcap == 0:
                no_mcap_count += 1
                filtered.append(earning)
            elif mcap >= self.MIN_MARKET_CAP:
                filtered.append(earning)

        if no_mcap_count > 0:
            print(
                f"  ℹ️  {no_mcap_count} companies without market cap data included",
                file=sys.stderr,
            )

        print(
            f"✓ Filtered to {len(filtered)} mid-cap+ companies (≥₹5,000 Cr)",
            file=sys.stderr,
        )
        return filtered

    def format_market_cap(self, market_cap: float) -> str:
        """
        Format market cap in Indian notation (Cr/L Cr)

        Args:
            market_cap: Market cap in base currency (USD from FMP or INR)

        Returns:
            Formatted string (e.g., "₹3.0L Cr", "₹15,000 Cr")
        """
        inr = market_cap * 85 if market_cap > 0 else 0

        if inr >= 1e12:
            return f"₹{inr / 1e12:.1f}L Cr"
        elif inr >= 1e10:
            return f"₹{inr / 1e7:,.0f} Cr"
        elif inr >= 1e7:
            return f"₹{inr / 1e7:.0f} Cr"
        elif market_cap >= 1e12:
            return f"${market_cap / 1e12:.1f}T"
        elif market_cap >= 1e9:
            return f"${market_cap / 1e9:.1f}B"
        elif market_cap > 0:
            return f"${market_cap / 1e6:.0f}M"
        else:
            return "N/A"

    def process_earnings(self, earnings: list[dict]) -> list[dict]:
        """
        Process and standardize earnings data for Indian market.

        Args:
            earnings: Raw earnings data

        Returns:
            Processed earnings data
        """
        processed = []
        seen_symbols = set()

        for earning in earnings:
            symbol = earning.get("symbol", "").replace(".NS", "").replace(".BO", "")

            if symbol in seen_symbols:
                continue
            seen_symbols.add(symbol)

            market_cap = earning.get("marketCap", 0)
            market_cap_formatted = self.format_market_cap(market_cap)

            processed_earning = {
                "symbol": symbol,
                "companyName": earning.get("companyName", symbol),
                "date": earning.get("date"),
                "marketCap": market_cap,
                "marketCapFormatted": market_cap_formatted,
                "sector": earning.get("sector", "N/A"),
                "industry": earning.get("industry", "N/A"),
                "purpose": earning.get("purpose", "Quarterly Results"),
                "epsEstimated": earning.get("epsEstimated"),
                "revenueEstimated": earning.get("revenueEstimated"),
                "fiscalDateEnding": earning.get("fiscalDateEnding"),
                "exchange": earning.get("exchange", "NSE"),
                "source": earning.get("source", "NSE"),
            }

            processed.append(processed_earning)

        return processed

    def sort_earnings(self, earnings: list[dict]) -> list[dict]:
        """
        Sort earnings by date and market cap (descending).
        Indian market doesn't have BMO/AMC distinction — results are
        announced after market hours or during board meetings.

        Args:
            earnings: Processed earnings data

        Returns:
            Sorted earnings data
        """
        return sorted(
            earnings,
            key=lambda x: (
                x.get("date", ""),
                -x.get("marketCap", 0),
            ),
        )


def get_fmp_api_key() -> Optional[str]:
    """
    Get FMP API key from environment or command line (optional for enrichment).

    Returns:
        API key or None
    """
    if len(sys.argv) >= 4:
        api_key = sys.argv[3]
        print("✓ FMP API key provided via command line argument", file=sys.stderr)
        return api_key

    api_key = os.environ.get("FMP_API_KEY")
    if api_key:
        print("✓ FMP API key loaded from environment variable", file=sys.stderr)
        return api_key

    print("ℹ️  No FMP API key found (optional — used for market cap & sector enrichment)", file=sys.stderr)
    print("  Set FMP_API_KEY env var or pass as 3rd argument for enriched data", file=sys.stderr)
    return None


def validate_date(date_str: str) -> bool:
    """Validate date format (YYYY-MM-DD)"""
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def print_usage():
    """Print usage instructions"""
    print("Indian Earnings Calendar Fetcher", file=sys.stderr)
    print("", file=sys.stderr)
    print("Usage:", file=sys.stderr)
    print("  python fetch_earnings_india.py START_DATE END_DATE [FMP_API_KEY]", file=sys.stderr)
    print("", file=sys.stderr)
    print("Arguments:", file=sys.stderr)
    print("  START_DATE   Start date in YYYY-MM-DD format", file=sys.stderr)
    print("  END_DATE     End date in YYYY-MM-DD format", file=sys.stderr)
    print("  FMP_API_KEY  (Optional) FMP API key for market cap enrichment", file=sys.stderr)
    print("", file=sys.stderr)
    print("Data Sources:", file=sys.stderr)
    print("  Primary:   india-corp-actions package (pip install india-corp-actions)", file=sys.stderr)
    print("  Fallback:  NSE India direct API", file=sys.stderr)
    print("  Enrichment: FMP API for market cap and sector data (optional)", file=sys.stderr)
    print("", file=sys.stderr)
    print("Examples:", file=sys.stderr)
    print("  python fetch_earnings_india.py 2026-03-23 2026-03-30", file=sys.stderr)
    print("  python fetch_earnings_india.py 2026-03-23 2026-03-30 your-fmp-key", file=sys.stderr)
    print("", file=sys.stderr)
    print("Output:", file=sys.stderr)
    print("  JSON data is written to stdout", file=sys.stderr)
    print("  Progress messages are written to stderr", file=sys.stderr)


def main():
    """Main execution"""
    if len(sys.argv) > 1 and sys.argv[1] in ["-h", "--help", "help"]:
        print_usage()
        sys.exit(0)

    if len(sys.argv) < 3:
        print("❌ ERROR: Missing required arguments", file=sys.stderr)
        print("", file=sys.stderr)
        print_usage()
        sys.exit(1)

    start_date = sys.argv[1]
    end_date = sys.argv[2]

    if not validate_date(start_date):
        print(f"❌ ERROR: Invalid start date format: {start_date}", file=sys.stderr)
        print("Expected format: YYYY-MM-DD", file=sys.stderr)
        sys.exit(1)

    if not validate_date(end_date):
        print(f"❌ ERROR: Invalid end date format: {end_date}", file=sys.stderr)
        print("Expected format: YYYY-MM-DD", file=sys.stderr)
        sys.exit(1)

    fmp_api_key = get_fmp_api_key()

    print("", file=sys.stderr)
    print(f"📅 Fetching Indian earnings calendar: {start_date} to {end_date}", file=sys.stderr)
    print("", file=sys.stderr)

    client = IndianEarningsCalendar(fmp_api_key=fmp_api_key)

    # Step 1: Fetch earnings data from primary sources
    print("Step 1: Fetching quarterly results calendar...", file=sys.stderr)
    earnings = client.fetch_earnings_india_corp_actions(start_date, end_date)

    if earnings is None:
        print("  Falling back to NSE direct API...", file=sys.stderr)
        earnings = client.fetch_nse_board_meetings_direct(start_date, end_date)

    # Step 1b: Supplement with FMP data if available
    if fmp_api_key:
        print("", file=sys.stderr)
        print("Step 1b: Checking FMP for additional Indian earnings...", file=sys.stderr)
        fmp_earnings = client.fetch_earnings_fmp(start_date, end_date)
        if fmp_earnings:
            existing_symbols = {e.get("symbol", "").replace(".NS", "").replace(".BO", "") for e in (earnings or [])}
            for fe in fmp_earnings:
                sym = fe.get("symbol", "").replace(".NS", "").replace(".BO", "")
                if sym and sym not in existing_symbols:
                    fe["source"] = "FMP"
                    if earnings is None:
                        earnings = []
                    earnings.append(fe)
                    existing_symbols.add(sym)

    if not earnings:
        print("⚠️  No quarterly results announcements found for date range", file=sys.stderr)
        print(json.dumps([], indent=2))
        sys.exit(0)

    # Step 2: Fetch company profiles for enrichment
    if fmp_api_key:
        print("", file=sys.stderr)
        print("Step 2: Fetching company profiles for enrichment...", file=sys.stderr)
        symbols = list({
            e.get("symbol", "").replace(".NS", "").replace(".BO", "")
            for e in earnings if e.get("symbol")
        })
        profiles = client.fetch_company_profiles_fmp(symbols)

        print("", file=sys.stderr)
        print("Step 3: Enriching with market cap and sector data...", file=sys.stderr)
        earnings = client.enrich_with_profiles(earnings, profiles)
    else:
        print("", file=sys.stderr)
        print("Step 2: Skipping enrichment (no FMP API key)", file=sys.stderr)

    # Step 3: Process earnings data
    print("", file=sys.stderr)
    print("Step 4: Processing earnings data...", file=sys.stderr)
    processed_earnings = client.process_earnings(earnings)

    # Step 4: Sort earnings
    print("", file=sys.stderr)
    print("Step 5: Sorting by date and market cap...", file=sys.stderr)
    sorted_earnings = client.sort_earnings(processed_earnings)

    print(f"✓ Final dataset: {len(sorted_earnings)} companies", file=sys.stderr)

    print("", file=sys.stderr)
    print("✓ Complete! Writing JSON output...", file=sys.stderr)
    print(json.dumps(sorted_earnings, indent=2))


if __name__ == "__main__":
    main()
