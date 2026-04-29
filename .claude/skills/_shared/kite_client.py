#!/usr/bin/env python3
"""Zerodha Kite Connect client for Indian portfolio loading.

Provides a single entry point `load_portfolio()` that all consumer scripts
call. Defaults to fetching live holdings from Kite Connect (free Personal
API). On any failure (token expired, network error, missing credentials,
empty holdings), falls back gracefully to the CSV snapshot at
`portfolios/my_holdings_pm.csv`.

Daily auth lifecycle
--------------------
Kite access tokens expire every day at ~6 AM IST and the free Personal API
does not support refresh tokens. This module performs a fully automated
TOTP-based login when no valid cached token is present for the current
calendar day. Tokens are cached at `.kite/token_<YYYY-MM-DD>.json` (the
`.kite/` directory is gitignored).

Required environment variables (see `.env`)
-------------------------------------------
- KITE_API_KEY        — issued by developers.kite.trade
- KITE_API_SECRET     — issued by developers.kite.trade
- KITE_USER_ID        — Zerodha client ID (e.g. AB1234)
- KITE_PASSWORD       — Kite web login password
- KITE_TOTP_SECRET    — Base32 secret printed when enabling External TOTP

Schema returned by `load_portfolio()`
-------------------------------------
A list of dicts (or `None` if `no_portfolio=True`) with keys:
    symbol, quantity, avg_cost, buy_date, sector, account_type, quantity_long_term

Buy-date overlay
----------------
Kite's `holdings()` API does not return the original purchase date — only the
weighted-average price. To preserve STCG/LTCG accuracy, this module merges
live holdings with an optional overlay at `portfolios/buy_dates.json`
(symbol -> ISO date). The overlay can be bootstrapped from the existing CSV
via `scripts/seed_buy_dates_from_csv.py`.

Dependencies: kiteconnect, pyotp, requests
"""
from __future__ import annotations

import csv
import json
import logging
import os
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Optional

try:
    import requests
except ImportError:
    requests = None  # type: ignore

try:
    import pyotp
except ImportError:
    pyotp = None  # type: ignore

try:
    from kiteconnect import KiteConnect
    from kiteconnect import exceptions as kite_exceptions
except ImportError:
    KiteConnect = None  # type: ignore
    kite_exceptions = None  # type: ignore


REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CSV_FALLBACK = REPO_ROOT / "portfolios" / "my_holdings_pm.csv"
TOKEN_CACHE_DIR = REPO_ROOT / ".kite"
BUY_DATES_OVERLAY = REPO_ROOT / "portfolios" / "buy_dates.json"

KITE_LOGIN_URL = "https://kite.zerodha.com/api/login"
KITE_TWOFA_URL = "https://kite.zerodha.com/api/twofa"
KITE_DEV_LOGIN_URL = "https://kite.trade/connect/login"
REQUEST_TOKEN_PARAM = "request_token="

REQUIRED_ENV_VARS = (
    "KITE_API_KEY",
    "KITE_API_SECRET",
    "KITE_USER_ID",
    "KITE_PASSWORD",
    "KITE_TOTP_SECRET",
)

logger = logging.getLogger(__name__)


class KiteAuthError(RuntimeError):
    """Raised when Kite authentication or token exchange fails."""


# ---------------------------------------------------------------------------
# Environment helpers
# ---------------------------------------------------------------------------

def _load_dotenv_if_present() -> None:
    """Lightweight `.env` loader (no python-dotenv dependency).

    Reads `KEY=value` lines from `<repo_root>/.env` into `os.environ` if the
    key is not already set. Lines starting with `#` are ignored.
    """
    env_path = REPO_ROOT / ".env"
    if not env_path.is_file():
        return
    try:
        for raw in env_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            key, _, val = line.partition("=")
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val
    except Exception as e:
        logger.debug("dotenv load skipped: %s", e)


def _missing_env_vars() -> list[str]:
    _load_dotenv_if_present()
    return [k for k in REQUIRED_ENV_VARS if not os.environ.get(k, "").strip()]


# ---------------------------------------------------------------------------
# Token cache
# ---------------------------------------------------------------------------

def _today_token_path() -> Path:
    return TOKEN_CACHE_DIR / f"token_{date.today().isoformat()}.json"


def _load_cached_token() -> Optional[str]:
    path = _today_token_path()
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        token = data.get("access_token")
        return token if token else None
    except Exception as e:
        logger.debug("cached token unreadable: %s", e)
        return None


def _save_cached_token(access_token: str) -> None:
    TOKEN_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = _today_token_path()
    payload = {
        "access_token": access_token,
        "saved_at": datetime.now().isoformat(timespec="seconds"),
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def _cleanup_old_token_files(keep_days: int = 7) -> None:
    if not TOKEN_CACHE_DIR.is_dir():
        return
    today_iso = date.today().isoformat()
    for f in TOKEN_CACHE_DIR.glob("token_*.json"):
        try:
            stem_date = f.stem.replace("token_", "")
            if stem_date == today_iso:
                continue
            d = datetime.fromisoformat(stem_date).date()
            if (date.today() - d).days > keep_days:
                f.unlink(missing_ok=True)
        except Exception:
            continue


# ---------------------------------------------------------------------------
# Auto-login (TOTP)
# ---------------------------------------------------------------------------

def _extract_request_token(sess: "requests.Session", api_key: str) -> str:
    """Walk Kite's dev-login redirect chain and return the request_token.

    Kite's `kite.trade/connect/login?api_key=...` issues a 302 chain that
    eventually points at the app's registered redirect URL with
    `?request_token=<TOKEN>` appended. We walk the chain manually instead
    of letting `requests` auto-follow, because the registered redirect URL
    (e.g. `http://localhost:3000/redirect`) is typically a dead address —
    we just need the token from the `Location` header.
    """
    current = KITE_DEV_LOGIN_URL
    params = {"api_key": api_key}
    for _ in range(10):
        try:
            resp = sess.get(current, params=params, allow_redirects=False, timeout=15)
        except requests.RequestException as e:
            raise KiteAuthError(
                f"Step 3 (dev login) HTTP failure at {current}: {e}"
            ) from e
        params = None
        if resp.status_code in (301, 302, 303, 307, 308):
            location = resp.headers.get("Location") or resp.headers.get("location")
            if not location:
                raise KiteAuthError(
                    f"Step 3 (dev login) returned {resp.status_code} with no Location header"
                )
            if REQUEST_TOKEN_PARAM in location:
                return location.split(REQUEST_TOKEN_PARAM, 1)[1].split("&", 1)[0]
            current = requests.compat.urljoin(current, location)
            continue
        if REQUEST_TOKEN_PARAM in resp.url:
            return resp.url.split(REQUEST_TOKEN_PARAM, 1)[1].split("&", 1)[0]
        raise KiteAuthError(
            f"Step 3 (dev login) terminated at {resp.url} with status "
            f"{resp.status_code} and no request_token. "
            f"Common causes: invalid api_key, redirect URL mismatch in Kite app dashboard."
        )
    raise KiteAuthError("Step 3 (dev login): too many redirects (>10) without request_token.")


def _auto_login_with_totp() -> str:
    """Fully automated Kite login using TOTP. Returns a fresh access_token.

    Flow:
      1. POST credentials to /api/login -> request_id
      2. POST TOTP + request_id to /api/twofa
      3. GET /connect/login (with cookies from steps 1-2) -> redirected URL
         contains `request_token` query param
      4. Exchange request_token for access_token via KiteConnect.generate_session
    """
    missing = _missing_env_vars()
    if missing:
        raise KiteAuthError(
            f"Missing required environment variables: {', '.join(missing)}. "
            f"Populate them in .env and retry."
        )
    if requests is None:
        raise KiteAuthError("`requests` not installed. Run: pip install requests")
    if pyotp is None:
        raise KiteAuthError("`pyotp` not installed. Run: pip install pyotp")
    if KiteConnect is None:
        raise KiteAuthError("`kiteconnect` not installed. Run: pip install kiteconnect")

    api_key = os.environ["KITE_API_KEY"].strip()
    api_secret = os.environ["KITE_API_SECRET"].strip()
    user_id = os.environ["KITE_USER_ID"].strip()
    password = os.environ["KITE_PASSWORD"]
    totp_secret = os.environ["KITE_TOTP_SECRET"].strip().replace(" ", "").upper()

    try:
        totp_value = pyotp.TOTP(totp_secret).now()
    except Exception as e:
        raise KiteAuthError(f"Invalid KITE_TOTP_SECRET: {e}") from e

    sess = requests.Session()
    sess.headers.update({
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
    })

    try:
        r1 = sess.post(KITE_LOGIN_URL, data={"user_id": user_id, "password": password}, timeout=15)
        r1.raise_for_status()
        login_data = r1.json().get("data") or {}
        request_id = login_data.get("request_id")
        if not request_id:
            raise KiteAuthError(
                f"Step 1 (login) returned no request_id. Response: {r1.text[:300]}"
            )
    except requests.RequestException as e:
        raise KiteAuthError(f"Step 1 (login) HTTP failure: {e}") from e
    except ValueError as e:
        raise KiteAuthError(f"Step 1 (login) returned non-JSON: {e}") from e

    try:
        r2 = sess.post(
            KITE_TWOFA_URL,
            data={
                "user_id": user_id,
                "request_id": request_id,
                "twofa_value": totp_value,
                "twofa_type": "totp",
                "skip_session": "",
            },
            timeout=15,
        )
        r2.raise_for_status()
    except requests.RequestException as e:
        raise KiteAuthError(
            f"Step 2 (TOTP) HTTP failure: {e}. "
            f"Common cause: TOTP drift or wrong KITE_TOTP_SECRET."
        ) from e

    request_token = _extract_request_token(sess, api_key)

    kite = KiteConnect(api_key=api_key)
    try:
        data = kite.generate_session(request_token, api_secret=api_secret)
    except Exception as e:
        raise KiteAuthError(
            f"Step 4 (generate_session) failed: {e}. "
            f"Verify KITE_API_KEY and KITE_API_SECRET match the developer dashboard."
        ) from e

    access_token = data.get("access_token") if isinstance(data, dict) else None
    if not access_token:
        raise KiteAuthError(f"generate_session returned no access_token: {data}")

    return access_token


# ---------------------------------------------------------------------------
# Authenticated client
# ---------------------------------------------------------------------------

def get_authenticated_kite() -> "KiteConnect":
    """Return a KiteConnect instance with a valid access_token.

    Tries cached token first; on failure or absence runs auto-login via TOTP.
    """
    if KiteConnect is None:
        raise KiteAuthError("`kiteconnect` not installed. Run: pip install kiteconnect")

    _load_dotenv_if_present()
    api_key = os.environ.get("KITE_API_KEY", "").strip()
    if not api_key:
        raise KiteAuthError("KITE_API_KEY not set. See .env.")

    kite = KiteConnect(api_key=api_key)
    cached = _load_cached_token()
    if cached:
        try:
            kite.set_access_token(cached)
            kite.profile()
            return kite
        except Exception as e:
            logger.info("cached Kite token rejected, re-authenticating: %s", e)

    fresh = _auto_login_with_totp()
    kite.set_access_token(fresh)
    _save_cached_token(fresh)
    _cleanup_old_token_files()
    return kite


# ---------------------------------------------------------------------------
# Buy-date overlay
# ---------------------------------------------------------------------------

def _load_buy_dates_overlay() -> dict[str, str]:
    if not BUY_DATES_OVERLAY.is_file():
        return {}
    try:
        data = json.loads(BUY_DATES_OVERLAY.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return {str(k).upper().strip(): str(v).strip() for k, v in data.items() if v}
    except Exception as e:
        logger.debug("buy_dates overlay unreadable: %s", e)
    return {}


def _normalize_holding(row: dict, buy_dates: dict[str, str]) -> Optional[dict]:
    """Convert a single Kite holdings row to repo-standard schema.

    Returns None when the row is unusable (zero quantity or zero avg_price).
    """
    sym = (row.get("tradingsymbol") or "").strip().upper()
    if not sym:
        return None
    try:
        qty = int(row.get("quantity") or 0)
        avg = float(row.get("average_price") or 0.0)
    except (TypeError, ValueError):
        return None
    if qty <= 0 or avg <= 0:
        return None

    exchange = (row.get("exchange") or "").strip().upper()
    account_type = "demat" if exchange in ("NSE", "BSE") else (exchange.lower() or "demat")
    qty_long_term = 0
    try:
        qty_long_term = int(row.get("t1_quantity") or 0)
    except (TypeError, ValueError):
        qty_long_term = 0

    return {
        "symbol": sym,
        "quantity": qty,
        "avg_cost": avg,
        "buy_date": buy_dates.get(sym),
        "sector": None,
        "account_type": account_type,
        "quantity_long_term": qty_long_term,
        "exchange": exchange or None,
    }


# ---------------------------------------------------------------------------
# CSV fallback
# ---------------------------------------------------------------------------

def _load_csv_fallback(csv_path: Path) -> list[dict]:
    rows: list[dict] = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            sym = (r.get("symbol") or r.get("Symbol") or "").strip().upper()
            if not sym:
                continue
            try:
                qty = int(float(r.get("quantity") or r.get("Quantity") or 0))
                avg = float(r.get("avg_cost") or r.get("AvgCost") or 0)
            except (TypeError, ValueError):
                continue
            if qty <= 0 or avg <= 0:
                continue
            qty_lt_raw = r.get("quantity_long_term") or "0"
            try:
                qty_lt = int(float(qty_lt_raw)) if qty_lt_raw else 0
            except (TypeError, ValueError):
                qty_lt = 0
            rows.append({
                "symbol": sym,
                "quantity": qty,
                "avg_cost": avg,
                "buy_date": (r.get("buy_date") or r.get("BuyDate") or "").strip() or None,
                "sector": (r.get("sector") or r.get("Sector") or "").strip() or None,
                "account_type": (r.get("account_type") or "demat").strip() or "demat",
                "quantity_long_term": qty_lt,
                "exchange": None,
            })
    return rows


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def load_portfolio(
    no_portfolio: bool = False,
    source: str = "auto",
    csv_fallback: Optional[Path] = None,
    verbose: bool = True,
) -> Optional[list[dict]]:
    """Load the user's portfolio with the configured source strategy.

    Parameters
    ----------
    no_portfolio:
        If True, skip portfolio loading entirely and return None. Used when
        the caller wants generic (non-portfolio-aware) analysis.
    source:
        One of {"auto", "kite", "csv"}.
        - "auto" (default): try Kite, fall back to CSV on any failure.
        - "kite": Kite only; raises KiteAuthError on failure.
        - "csv": skip Kite entirely; read from `csv_fallback`.
    csv_fallback:
        Path to the CSV snapshot. Defaults to
        `portfolios/my_holdings_pm.csv` at the repo root.
    verbose:
        Print a single summary line about the source chosen.
    """
    if no_portfolio:
        if verbose:
            print("[kite_client] portfolio disabled (no_portfolio=True) — generic mode", file=sys.stderr)
        return None

    if source not in ("auto", "kite", "csv"):
        raise ValueError(f"Invalid source: {source!r}. Must be one of auto|kite|csv.")

    csv_path = Path(csv_fallback) if csv_fallback else DEFAULT_CSV_FALLBACK
    csv_path = csv_path.expanduser().resolve()

    if source == "csv":
        if not csv_path.is_file():
            raise FileNotFoundError(f"CSV fallback not found at {csv_path}")
        rows = _load_csv_fallback(csv_path)
        if verbose:
            print(f"[kite_client] source=csv  rows={len(rows)}  path={csv_path}", file=sys.stderr)
        return rows

    try:
        kite = get_authenticated_kite()
        kite_rows = kite.holdings() or []
        buy_dates = _load_buy_dates_overlay()
        normalized: list[dict] = []
        for r in kite_rows:
            n = _normalize_holding(r, buy_dates)
            if n is not None:
                normalized.append(n)
        if not normalized:
            raise KiteAuthError("Kite returned zero holdings. Account may be empty or filtered.")
        if verbose:
            print(
                f"[kite_client] source=kite rows={len(normalized)}  "
                f"buy_dates_overlay={len(buy_dates)}",
                file=sys.stderr,
            )
        return normalized
    except KiteAuthError as e:
        if source == "kite":
            raise
        if verbose:
            print(f"[kite_client] Kite failed ({e}); falling back to CSV", file=sys.stderr)
    except Exception as e:
        if source == "kite":
            raise KiteAuthError(f"Kite holdings fetch failed: {e}") from e
        if verbose:
            print(f"[kite_client] Kite error ({type(e).__name__}: {e}); falling back to CSV", file=sys.stderr)

    if not csv_path.is_file():
        raise FileNotFoundError(
            f"Kite failed and CSV fallback missing at {csv_path}. "
            f"Either fix Kite credentials or place a snapshot CSV at the path."
        )
    rows = _load_csv_fallback(csv_path)
    if verbose:
        print(
            f"[kite_client] source=csv (fallback) rows={len(rows)} path={csv_path}",
            file=sys.stderr,
        )
    return rows


__all__ = [
    "KiteAuthError",
    "load_portfolio",
    "get_authenticated_kite",
    "DEFAULT_CSV_FALLBACK",
    "BUY_DATES_OVERLAY",
]
