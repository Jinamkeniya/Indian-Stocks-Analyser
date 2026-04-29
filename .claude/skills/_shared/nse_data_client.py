#!/usr/bin/env python3
"""NSE Data Client for Indian market skills.

Provides unified access to NSE OHLCV data, India VIX, FII/DII flows,
and index constituent lists using openchart (primary) and yfinance (fallback).

Dependencies: openchart, yfinance, requests
"""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import date, datetime, timedelta
from typing import Optional

try:
    from openchart import NSEData
except ImportError:
    NSEData = None

try:
    import yfinance as yf
except ImportError:
    yf = None

try:
    import requests
except ImportError:
    requests = None


NIFTY_50_SYMBOL = "NIFTY 50"
NIFTY_BANK_SYMBOL = "NIFTY BANK"
INDIA_VIX_SYMBOL = "INDIA VIX"

NSE_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
    "Accept": "application/json",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.nseindia.com/",
}

NIFTY_SECTORAL_INDICES = [
    "NIFTY BANK",
    "NIFTY IT",
    "NIFTY PHARMA",
    "NIFTY FMCG",
    "NIFTY AUTO",
    "NIFTY METAL",
    "NIFTY REALTY",
    "NIFTY ENERGY",
    "NIFTY INFRA",
    "NIFTY PSU BANK",
    "NIFTY PVT BANK",
    "NIFTY MEDIA",
    "NIFTY FIN SERVICE",
    "NIFTY COMMODITIES",
    "NIFTY CONSUMPTION",
    "NIFTY HEALTHCARE",
    "NIFTY MNC",
    "NIFTY PSE",
]


class NSEDataClient:
    """Client for Indian market data with rate limiting and caching."""

    RATE_LIMIT_DELAY = 0.5

    def __init__(self):
        self.cache: dict = {}
        self.last_call_time = 0.0
        self.api_calls_made = 0
        self._nse_session: Optional[object] = None
        self._openchart: Optional[object] = None

        if NSEData is not None:
            try:
                self._openchart = NSEData()
            except Exception:
                pass

    def _rate_limit(self):
        elapsed = time.time() - self.last_call_time
        if elapsed < self.RATE_LIMIT_DELAY:
            time.sleep(self.RATE_LIMIT_DELAY - elapsed)
        self.last_call_time = time.time()
        self.api_calls_made += 1

    def _get_nse_session(self):
        """Get or create an NSE session with cookies."""
        if requests is None:
            return None
        if self._nse_session is None:
            self._nse_session = requests.Session()
            self._nse_session.headers.update(NSE_HEADERS)
            try:
                self._nse_session.get("https://www.nseindia.com/", timeout=10)
            except Exception:
                pass
        return self._nse_session

    def get_historical_prices(
        self, symbol: str, days: int = 365, segment: str = "EQ"
    ) -> Optional[list[dict]]:
        """Fetch historical OHLCV data for a symbol.

        Returns list of dicts with keys: date, open, high, low, close, volume
        sorted from most recent to oldest.
        """
        cache_key = f"hist_{symbol}_{days}_{segment}"
        if cache_key in self.cache:
            return self.cache[cache_key]

        data = self._fetch_openchart(symbol, days, segment)
        if data is None:
            data = self._fetch_yfinance(symbol, days)

        if data:
            self.cache[cache_key] = data
        return data

    def _fetch_openchart(
        self, symbol: str, days: int, segment: str
    ) -> Optional[list[dict]]:
        if self._openchart is None:
            return None
        self._rate_limit()
        try:
            end = datetime.now()
            start = end - timedelta(days=days)
            seg = "IDX" if self._is_index(symbol) else segment
            df = self._openchart.historical(
                symbol=symbol,
                segment=seg,
                start=start.strftime("%d-%m-%Y"),
                end=end.strftime("%d-%m-%Y"),
            )
            if df is None or df.empty:
                return None
            records = []
            for _, row in df.iterrows():
                records.append({
                    "date": str(row.get("date", row.name))[:10],
                    "open": float(row.get("open", row.get("Open", 0))),
                    "high": float(row.get("high", row.get("High", 0))),
                    "low": float(row.get("low", row.get("Low", 0))),
                    "close": float(row.get("close", row.get("Close", 0))),
                    "volume": int(row.get("volume", row.get("Volume", 0))),
                })
            records.sort(key=lambda x: x["date"], reverse=True)
            return records
        except Exception as e:
            print(f"WARNING: openchart failed for {symbol}: {e}", file=sys.stderr)
            return None

    def _fetch_yfinance(self, symbol: str, days: int) -> Optional[list[dict]]:
        if yf is None:
            return None
        self._rate_limit()
        try:
            yf_symbol = self._to_yfinance_symbol(symbol)
            ticker = yf.Ticker(yf_symbol)
            end = datetime.now()
            start = end - timedelta(days=days)
            df = ticker.history(start=start, end=end)
            if df is None or df.empty:
                return None
            records = []
            for idx, row in df.iterrows():
                records.append({
                    "date": str(idx)[:10],
                    "open": float(row["Open"]),
                    "high": float(row["High"]),
                    "low": float(row["Low"]),
                    "close": float(row["Close"]),
                    "volume": int(row["Volume"]),
                })
            records.sort(key=lambda x: x["date"], reverse=True)
            return records
        except Exception as e:
            print(f"WARNING: yfinance failed for {symbol}: {e}", file=sys.stderr)
            return None

    def get_quote(self, symbol: str) -> Optional[dict]:
        """Fetch current quote for a symbol."""
        cache_key = f"quote_{symbol}"
        if cache_key in self.cache:
            return self.cache[cache_key]

        history = self.get_historical_prices(symbol, days=10)
        if history and len(history) > 0:
            latest = history[0]
            quote = {
                "symbol": symbol,
                "price": latest["close"],
                "open": latest["open"],
                "high": latest["high"],
                "low": latest["low"],
                "close": latest["close"],
                "volume": latest["volume"],
                "date": latest["date"],
            }
            if len(history) > 1:
                quote["previousClose"] = history[1]["close"]
                quote["change"] = latest["close"] - history[1]["close"]
                quote["changesPercentage"] = round(
                    (latest["close"] - history[1]["close"]) / history[1]["close"] * 100, 2
                )
            # Calculate year high/low from available data
            all_highs = [d["high"] for d in history]
            all_lows = [d["low"] for d in history]
            quote["yearHigh"] = max(all_highs) if all_highs else latest["high"]
            quote["yearLow"] = min(all_lows) if all_lows else latest["low"]
            self.cache[cache_key] = quote
            return quote
        return None

    def get_india_vix(self) -> Optional[float]:
        """Fetch current India VIX value."""
        quote = self.get_quote(INDIA_VIX_SYMBOL)
        if quote:
            return quote["close"]

        session = self._get_nse_session()
        if session:
            try:
                resp = session.get(
                    "https://www.nseindia.com/api/allIndices", timeout=10
                )
                if resp.status_code == 200:
                    data = resp.json()
                    for idx in data.get("data", []):
                        if "VIX" in idx.get("index", "").upper():
                            return float(idx.get("last", 0))
            except Exception:
                pass
        return None

    def get_fii_dii_data(self) -> Optional[dict]:
        """Fetch FII/DII activity data from NSE."""
        session = self._get_nse_session()
        if session is None:
            return None
        try:
            self._rate_limit()
            resp = session.get(
                "https://www.nseindia.com/api/fiidiiActivity", timeout=10
            )
            if resp.status_code == 200:
                return resp.json()
        except Exception:
            pass
        return None

    def get_index_constituents(self, index_name: str = "NIFTY 50") -> Optional[list[str]]:
        """Fetch constituent symbols for an NSE index."""
        session = self._get_nse_session()
        if session is None:
            return None
        try:
            self._rate_limit()
            url = f"https://www.nseindia.com/api/equity-stockIndices?index={index_name.upper().replace(' ', '%20')}"
            resp = session.get(url, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                symbols = []
                for item in data.get("data", []):
                    sym = item.get("symbol", "")
                    if sym and sym != index_name:
                        symbols.append(sym)
                return symbols
        except Exception:
            pass
        return None

    def get_nse_put_call_ratio(self) -> Optional[float]:
        """Fetch NSE options put/call ratio."""
        session = self._get_nse_session()
        if session is None:
            return None
        try:
            self._rate_limit()
            resp = session.get(
                "https://www.nseindia.com/api/option-chain-indices?symbol=NIFTY",
                timeout=10,
            )
            if resp.status_code == 200:
                data = resp.json()
                total_put_oi = 0
                total_call_oi = 0
                for record in data.get("records", {}).get("data", []):
                    if "PE" in record:
                        total_put_oi += record["PE"].get("openInterest", 0)
                    if "CE" in record:
                        total_call_oi += record["CE"].get("openInterest", 0)
                if total_call_oi > 0:
                    return round(total_put_oi / total_call_oi, 3)
        except Exception:
            pass
        return None

    def get_api_stats(self) -> dict:
        return {
            "api_calls_made": self.api_calls_made,
            "cache_entries": len(self.cache),
        }

    @staticmethod
    def _is_index(symbol: str) -> bool:
        index_keywords = [
            "NIFTY", "SENSEX", "BANK NIFTY", "VIX", "INDIA VIX",
            "NIFTY BANK", "NIFTY IT", "NIFTY PHARMA", "NIFTY FMCG",
            "NIFTY AUTO", "NIFTY METAL", "NIFTY REALTY", "NIFTY ENERGY",
            "NIFTY INFRA", "NIFTY PSU", "NIFTY PVT", "NIFTY MEDIA",
            "NIFTY FIN", "NIFTY COMMODITIES", "NIFTY CONSUMPTION",
            "NIFTY HEALTHCARE", "NIFTY MNC", "NIFTY PSE",
            "NIFTY NEXT 50", "NIFTY MIDCAP", "NIFTY SMLCAP",
        ]
        upper = symbol.upper()
        return any(kw in upper for kw in index_keywords)

    _YFINANCE_INDEX_MAP = {
        "NIFTY 50": "^NSEI",
        "NIFTY": "^NSEI",
        "NIFTY BANK": "^NSEBANK",
        "BANK NIFTY": "^NSEBANK",
        "INDIA VIX": "^INDIAVIX",
        "SENSEX": "^BSESN",
        "NIFTY IT": "^CNXIT",
        "NIFTY PHARMA": "^CNXPHARMA",
        "NIFTY FMCG": "^CNXFMCG",
        "NIFTY AUTO": "^CNXAUTO",
        "NIFTY METAL": "^CNXMETAL",
        "NIFTY REALTY": "^CNXREALTY",
        "NIFTY ENERGY": "^CNXENERGY",
        "NIFTY INFRA": "^CNXINFRA",
        "NIFTY PSU BANK": "^CNXPSUBANK",
        "NIFTY MEDIA": "^CNXMEDIA",
        "NIFTY FIN SERVICE": "^CNXFIN",
        "NIFTY HEALTHCARE": "NIFTY_HEALTHCARE.NS",
        "NIFTY PVT BANK": "NIFTY_PVT_BANK.NS",
    }

    @staticmethod
    def _to_yfinance_symbol(symbol: str) -> str:
        upper = symbol.upper().strip()
        mapped = NSEDataClient._YFINANCE_INDEX_MAP.get(upper)
        if mapped:
            return mapped
        if upper.startswith("^") or upper.endswith(".NS") or upper.endswith(".BO"):
            return upper
        return f"{upper}.NS"
