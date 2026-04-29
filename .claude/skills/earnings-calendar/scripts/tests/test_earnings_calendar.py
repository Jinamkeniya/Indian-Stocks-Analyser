"""Tests for Indian Earnings Calendar scripts.

Covers:
- IndianEarningsCalendar helper methods (no API calls)
- Date validation
- Report generation (generate_report.py pure functions)
"""

import pytest
from fetch_earnings_india import IndianEarningsCalendar, validate_date
from generate_report import (
    calculate_summary_stats,
    format_revenue_inr,
    generate_report,
    get_day_name,
    group_by_date,
)

# ── Fixtures ──────────────────────────────────────────────────────────


@pytest.fixture
def client():
    """Indian earnings client with no FMP key (no API calls made)."""
    return IndianEarningsCalendar(fmp_api_key=None)


@pytest.fixture
def client_with_fmp():
    """Indian earnings client with dummy FMP key (no API calls made)."""
    return IndianEarningsCalendar(fmp_api_key="dummy-key")


@pytest.fixture
def sample_earnings():
    """Sample Indian earnings data for testing."""
    return [
        {
            "symbol": "RELIANCE",
            "companyName": "Reliance Industries Limited",
            "date": "2026-04-15",
            "marketCap": 252_000_000_000,
            "marketCapFormatted": "₹2.1L Cr",
            "sector": "Energy",
            "industry": "Oil & Gas Refining & Marketing",
            "purpose": "To consider and approve Q4 FY26 results",
            "exchange": "NSE",
            "source": "NSE",
        },
        {
            "symbol": "TCS",
            "companyName": "Tata Consultancy Services",
            "date": "2026-04-14",
            "marketCap": 180_000_000_000,
            "marketCapFormatted": "₹1.5L Cr",
            "sector": "Information Technology",
            "industry": "IT Services",
            "purpose": "Quarterly Financial Results",
            "exchange": "NSE",
            "source": "NSE",
        },
        {
            "symbol": "HDFCBANK",
            "companyName": "HDFC Bank Limited",
            "date": "2026-04-14",
            "marketCap": 150_000_000_000,
            "marketCapFormatted": "₹1.3L Cr",
            "sector": "Financial Services",
            "industry": "Banks",
            "purpose": "To approve audited financial results",
            "exchange": "NSE",
            "source": "NSE",
        },
    ]


# ── format_market_cap ─────────────────────────────────────────────────


class TestFormatMarketCap:
    def test_lakh_crore(self, client):
        assert "L Cr" in client.format_market_cap(252_000_000_000)

    def test_crore(self, client):
        assert "Cr" in client.format_market_cap(10_000_000_000)

    def test_zero(self, client):
        assert client.format_market_cap(0) == "N/A"


# ── process_earnings ─────────────────────────────────────────────────


class TestProcessEarnings:
    def test_deduplicates_symbols(self, client):
        earnings = [
            {"symbol": "RELIANCE.NS", "date": "2026-04-15", "companyName": "Reliance"},
            {"symbol": "RELIANCE.BO", "date": "2026-04-15", "companyName": "Reliance"},
        ]
        result = client.process_earnings(earnings)
        assert len(result) == 1
        assert result[0]["symbol"] == "RELIANCE"

    def test_strips_exchange_suffix(self, client):
        earnings = [
            {"symbol": "TCS.NS", "date": "2026-04-14", "companyName": "TCS"},
        ]
        result = client.process_earnings(earnings)
        assert result[0]["symbol"] == "TCS"

    def test_preserves_fields(self, client):
        earnings = [
            {
                "symbol": "INFY",
                "companyName": "Infosys",
                "date": "2026-04-14",
                "sector": "Technology",
                "purpose": "Q4 Results",
                "exchange": "NSE",
            },
        ]
        result = client.process_earnings(earnings)
        assert result[0]["companyName"] == "Infosys"
        assert result[0]["sector"] == "Technology"
        assert result[0]["purpose"] == "Q4 Results"


# ── sort_earnings ─────────────────────────────────────────────────────


class TestSortEarnings:
    def test_sorted_by_date_then_mcap(self, client):
        earnings = [
            {"date": "2026-04-15", "marketCap": 100},
            {"date": "2026-04-14", "marketCap": 200},
            {"date": "2026-04-14", "marketCap": 500},
        ]
        result = client.sort_earnings(earnings)
        assert result[0]["date"] == "2026-04-14"
        assert result[0]["marketCap"] == 500
        assert result[1]["marketCap"] == 200
        assert result[2]["date"] == "2026-04-15"


# ── enrich_with_profiles ─────────────────────────────────────────────


class TestEnrichWithProfiles:
    def test_enriches_with_fmp_profile(self, client):
        earnings = [{"symbol": "RELIANCE", "companyName": "Reliance"}]
        profiles = {
            "RELIANCE": {
                "mktCap": 252_000_000_000,
                "sector": "Energy",
                "industry": "Oil & Gas",
                "exchangeShortName": "NSE",
                "companyName": "Reliance Industries Limited",
            },
        }
        result = client.enrich_with_profiles(earnings, profiles)
        assert result[0]["marketCap"] == 252_000_000_000
        assert result[0]["sector"] == "Energy"

    def test_handles_ns_suffix_lookup(self, client):
        earnings = [{"symbol": "TCS", "companyName": "TCS"}]
        profiles = {
            "TCS.NS": {
                "mktCap": 180_000_000_000,
                "sector": "Technology",
                "industry": "IT Services",
                "exchangeShortName": "NSE",
            },
        }
        result = client.enrich_with_profiles(earnings, profiles)
        assert result[0]["marketCap"] == 180_000_000_000

    def test_handles_missing_profile(self, client):
        earnings = [{"symbol": "SMALLCO", "companyName": "Small Co"}]
        profiles = {}
        result = client.enrich_with_profiles(earnings, profiles)
        assert result[0]["marketCap"] == 0
        assert result[0]["sector"] == "N/A"


# ── validate_date ─────────────────────────────────────────────────────


class TestValidateDate:
    def test_valid_date(self):
        assert validate_date("2026-04-14") is True

    def test_invalid_format(self):
        assert validate_date("14-04-2026") is False
        assert validate_date("2026/04/14") is False

    def test_invalid_date(self):
        assert validate_date("2026-13-01") is False
        assert validate_date("not-a-date") is False


# ── Report generation helpers ─────────────────────────────────────────


class TestGroupByDate:
    def test_groups_correctly(self, sample_earnings):
        result = group_by_date(sample_earnings)
        assert "2026-04-14" in result
        assert "2026-04-15" in result
        assert len(result["2026-04-14"]) == 2
        assert len(result["2026-04-15"]) == 1

    def test_empty_input(self):
        assert group_by_date([]) == {}


class TestFormatRevenueInr:
    def test_lakh_crore(self):
        assert "L Cr" in format_revenue_inr(1_500_000_000_000)

    def test_crore(self):
        assert "Cr" in format_revenue_inr(10_000_000_000)

    def test_none(self):
        assert format_revenue_inr(None) == "N/A"

    def test_zero(self):
        assert format_revenue_inr(0) == "N/A"


class TestGetDayName:
    def test_known_date(self):
        result = get_day_name("2026-04-14")
        assert "Tuesday" in result
        assert "April" in result


class TestCalculateSummaryStats:
    def test_stats(self, sample_earnings):
        stats = calculate_summary_stats(sample_earnings)
        assert stats["total"] == 3
        assert stats["peak_count"] == 2

    def test_sector_distribution(self, sample_earnings):
        stats = calculate_summary_stats(sample_earnings)
        assert stats["sectors"]["Energy"] == 1
        assert stats["sectors"]["Information Technology"] == 1
        assert stats["sectors"]["Financial Services"] == 1


class TestGenerateReport:
    def test_report_contains_companies(self, sample_earnings):
        report = generate_report(sample_earnings)
        assert "RELIANCE" in report
        assert "TCS" in report
        assert "HDFCBANK" in report

    def test_empty_earnings(self):
        report = generate_report([])
        assert "No earnings data available" in report

    def test_report_has_indian_context(self, sample_earnings):
        report = generate_report(sample_earnings)
        assert "NSE" in report
        assert "BSE" in report
        assert "IST" in report
        assert "Cr" in report

    def test_report_has_sections(self, sample_earnings):
        report = generate_report(sample_earnings)
        assert "Executive Summary" in report
        assert "Key Observations" in report
        assert "Sector Distribution" in report
        assert "Indian Market Timing Reference" in report
