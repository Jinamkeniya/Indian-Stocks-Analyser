"""Tests for get_economic_calendar.py"""

import json
import os
import sys
from datetime import datetime, timedelta

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from get_economic_calendar import (
    filter_by_country,
    format_event_output,
    get_api_key,
    validate_date_range,
)

# ---------------------------------------------------------------------------
# Sample fixtures — Indian economic events
# ---------------------------------------------------------------------------

SAMPLE_EVENTS = [
    {
        "date": "2026-02-07 04:00:00",
        "country": "IN",
        "event": "RBI Interest Rate Decision",
        "currency": "INR",
        "previous": 6.5,
        "estimate": 6.25,
        "actual": None,
        "change": None,
        "impact": "High",
        "changePercentage": None,
    },
    {
        "date": "2026-02-12 12:00:00",
        "country": "IN",
        "event": "CPI YoY",
        "currency": "INR",
        "previous": 5.22,
        "estimate": 5.10,
        "actual": None,
        "change": None,
        "impact": "High",
        "changePercentage": None,
    },
]

SAMPLE_MIXED_EVENTS = [
    {
        "date": "2026-02-07 04:00:00",
        "country": "IN",
        "event": "RBI Interest Rate Decision",
        "currency": "INR",
        "previous": 6.5,
        "estimate": 6.25,
        "actual": None,
        "change": None,
        "impact": "High",
        "changePercentage": None,
    },
    {
        "date": "2026-02-07 14:30:00",
        "country": "US",
        "event": "Non-Farm Payrolls",
        "currency": "USD",
        "previous": 200,
        "estimate": 210,
        "actual": None,
        "change": None,
        "impact": "High",
        "changePercentage": None,
    },
    {
        "date": "2026-02-12 12:00:00",
        "country": "IN",
        "event": "CPI YoY",
        "currency": "INR",
        "previous": 5.22,
        "estimate": 5.10,
        "actual": None,
        "change": None,
        "impact": "High",
        "changePercentage": None,
    },
    {
        "date": "2026-02-16 10:00:00",
        "country": "EU",
        "event": "ECB Interest Rate Decision",
        "currency": "EUR",
        "previous": 4.0,
        "estimate": 3.75,
        "actual": None,
        "change": None,
        "impact": "High",
        "changePercentage": None,
    },
]


# ---------------------------------------------------------------------------
# get_api_key tests
# ---------------------------------------------------------------------------


class TestGetApiKey:
    def test_returns_key_when_set(self, monkeypatch):
        monkeypatch.setenv("FMP_API_KEY", "test_key_123")
        assert get_api_key() == "test_key_123"

    def test_returns_none_when_not_set(self, monkeypatch):
        monkeypatch.delenv("FMP_API_KEY", raising=False)
        assert get_api_key() is None


# ---------------------------------------------------------------------------
# validate_date_range tests
# ---------------------------------------------------------------------------


class TestValidateDateRange:
    def test_valid_range(self):
        validate_date_range("2026-01-01", "2026-01-31")

    def test_same_day(self):
        validate_date_range("2026-06-15", "2026-06-15")

    def test_max_90_days(self):
        validate_date_range("2026-01-01", "2026-03-31")

    def test_exceeds_90_days(self):
        with pytest.raises(ValueError, match="exceeds maximum of 90 days"):
            validate_date_range("2026-01-01", "2026-06-01")

    def test_start_after_end(self):
        with pytest.raises(ValueError, match="after end date"):
            validate_date_range("2026-03-01", "2026-01-01")

    def test_invalid_date_format(self):
        with pytest.raises(ValueError, match="Invalid date format"):
            validate_date_range("01-01-2026", "2026-01-31")

    def test_invalid_date_value(self):
        with pytest.raises(ValueError, match="Invalid date format"):
            validate_date_range("2026-13-01", "2026-14-01")

    def test_past_dates_warns(self, capsys):
        past = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        past_end = (datetime.now() - timedelta(days=20)).strftime("%Y-%m-%d")
        validate_date_range(past, past_end)
        captured = capsys.readouterr()
        assert "in the past" in captured.err


# ---------------------------------------------------------------------------
# filter_by_country tests
# ---------------------------------------------------------------------------


class TestFilterByCountry:
    def test_filter_india(self):
        result = filter_by_country(SAMPLE_MIXED_EVENTS, "IN")
        assert len(result) == 2
        assert all(e["country"] == "IN" for e in result)

    def test_filter_us(self):
        result = filter_by_country(SAMPLE_MIXED_EVENTS, "US")
        assert len(result) == 1
        assert result[0]["event"] == "Non-Farm Payrolls"

    def test_filter_eu(self):
        result = filter_by_country(SAMPLE_MIXED_EVENTS, "EU")
        assert len(result) == 1
        assert result[0]["event"] == "ECB Interest Rate Decision"

    def test_filter_case_insensitive(self):
        result = filter_by_country(SAMPLE_MIXED_EVENTS, "in")
        assert len(result) == 2

    def test_filter_no_match(self):
        result = filter_by_country(SAMPLE_MIXED_EVENTS, "BR")
        assert len(result) == 0

    def test_filter_empty_list(self):
        result = filter_by_country([], "IN")
        assert len(result) == 0


# ---------------------------------------------------------------------------
# format_event_output tests
# ---------------------------------------------------------------------------


class TestFormatEventOutput:
    def test_json_format_roundtrip(self):
        output = format_event_output(SAMPLE_EVENTS, "json")
        parsed = json.loads(output)
        assert len(parsed) == 2
        assert parsed[0]["event"] == "RBI Interest Rate Decision"

    def test_json_empty_list(self):
        output = format_event_output([], "json")
        assert json.loads(output) == []

    def test_text_format_header(self):
        output = format_event_output(SAMPLE_EVENTS, "text")
        assert "Total: 2" in output

    def test_text_format_contains_event_name(self):
        output = format_event_output(SAMPLE_EVENTS, "text")
        assert "RBI Interest Rate Decision" in output
        assert "CPI YoY" in output

    def test_text_format_shows_previous(self):
        output = format_event_output(SAMPLE_EVENTS, "text")
        assert "Previous: 6.5" in output

    def test_text_format_shows_country_india(self):
        output = format_event_output(SAMPLE_EVENTS, "text")
        assert "Country: IN" in output

    def test_text_format_shows_currency_inr(self):
        output = format_event_output(SAMPLE_EVENTS, "text")
        assert "Currency: INR" in output

    def test_text_format_omits_none_actual(self):
        output = format_event_output(SAMPLE_EVENTS, "text")
        assert "Actual:" not in output

    def test_text_format_shows_actual_when_present(self):
        events = [
            {
                "date": "2026-02-12 12:00:00",
                "country": "IN",
                "event": "CPI YoY",
                "currency": "INR",
                "previous": 5.22,
                "estimate": 5.10,
                "actual": 4.95,
                "change": -0.27,
                "impact": "High",
                "changePercentage": -5.172,
            }
        ]
        output = format_event_output(events, "text")
        assert "Actual: 4.95" in output
        assert "Change: -0.27" in output
        assert "Change %: -5.172%" in output

    def test_unknown_format_raises(self):
        with pytest.raises(ValueError, match="Unknown output format"):
            format_event_output([], "csv")
