#!/usr/bin/env python3
"""One-time Zerodha Kite Connect setup verifier.

Usage:
    python3 scripts/kite_setup.py                  # full check (auth + holdings)
    python3 scripts/kite_setup.py --check-env      # only verify env vars
    python3 scripts/kite_setup.py --reset-token    # clear today's cached token

What this does:
  1. Loads .env at the repo root.
  2. Confirms all 5 required env vars (KITE_API_KEY, KITE_API_SECRET,
     KITE_USER_ID, KITE_PASSWORD, KITE_TOTP_SECRET) are populated.
  3. Reminds you to set the redirect URL to http://127.0.0.1 in the Kite
     developer dashboard.
  4. Performs a fresh TOTP-based login (or uses today's cached token).
  5. Calls kite.profile() and kite.holdings() and prints a small summary.

Run this ONCE after filling .env. After this, every consumer skill
(portfolio-manager, dividend-monitor, etc.) will load holdings transparently
via the cached daily token.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / ".claude" / "skills" / "_shared"))

try:
    import kite_client  # type: ignore
except Exception as e:
    print(f"ERROR: cannot import kite_client: {e}", file=sys.stderr)
    sys.exit(1)


GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"
BOLD = "\033[1m"


def _ok(msg: str) -> None:
    print(f"  {GREEN}[OK]{RESET} {msg}")


def _warn(msg: str) -> None:
    print(f"  {YELLOW}[WARN]{RESET} {msg}")


def _err(msg: str) -> None:
    print(f"  {RED}[FAIL]{RESET} {msg}")


def _info(msg: str) -> None:
    print(f"  {BLUE}[..]{RESET} {msg}")


def _section(title: str) -> None:
    print(f"\n{BOLD}{title}{RESET}")
    print("-" * max(len(title), 60))


def check_env() -> bool:
    _section("Step 1 — Environment variables")
    missing = kite_client._missing_env_vars()
    if missing:
        _err(f"Missing or empty: {', '.join(missing)}")
        print()
        print(f"  Edit {REPO_ROOT / '.env'} and add:")
        for k in missing:
            print(f"    {k}=...")
        print()
        print("  Then re-run this script.")
        return False
    for k in kite_client.REQUIRED_ENV_VARS:
        _ok(f"{k} is set")
    return True


def remind_redirect_url() -> None:
    _section("Step 2 — Redirect URL reminder")
    _info("Confirm in https://developers.kite.trade/apps that your Kite app has")
    _info("ANY valid redirect URL registered (e.g. http://localhost:3000/redirect,")
    _info("http://127.0.0.1, http://127.0.0.1:8000). The auto-login flow walks the")
    _info("redirect chain manually to extract request_token from the Location header,")
    _info("so the redirect URL does NOT need to be a running server.")


def check_dependencies() -> bool:
    _section("Step 3 — Python dependencies")
    ok = True
    deps = [
        ("kiteconnect", "kiteconnect"),
        ("pyotp", "pyotp"),
        ("requests", "requests"),
    ]
    for mod, pkg in deps:
        try:
            __import__(mod)
            _ok(f"{pkg} installed")
        except ImportError:
            _err(f"{pkg} NOT installed. Run: pip install {pkg}")
            ok = False
    return ok


def run_auth_check(force_fresh: bool = False) -> bool:
    _section("Step 4 — Authentication")
    if force_fresh:
        token_path = kite_client._today_token_path()
        if token_path.is_file():
            token_path.unlink(missing_ok=True)
            _info("Cleared cached token to force fresh login.")

    cached = kite_client._load_cached_token()
    if cached:
        _info("Found cached token for today; validating with kite.profile()...")
    else:
        _info("No cached token — running TOTP auto-login (this calls Zerodha live).")

    try:
        kite = kite_client.get_authenticated_kite()
    except kite_client.KiteAuthError as e:
        _err(f"Authentication failed: {e}")
        return False
    except Exception as e:
        _err(f"Unexpected error: {type(e).__name__}: {e}")
        return False

    try:
        profile = kite.profile()
    except Exception as e:
        _err(f"kite.profile() failed: {e}")
        return False

    user_name = profile.get("user_name") or profile.get("user_shortname") or "<unknown>"
    user_id = profile.get("user_id") or "<unknown>"
    email = profile.get("email") or "<unknown>"
    _ok(f"Logged in as {user_name} ({user_id}, {email})")
    return True


def run_holdings_check() -> bool:
    _section("Step 5 — Holdings sanity check")
    try:
        rows = kite_client.load_portfolio(source="kite", verbose=False)
    except kite_client.KiteAuthError as e:
        _err(f"load_portfolio(source=kite) failed: {e}")
        return False
    except Exception as e:
        _err(f"Unexpected error: {type(e).__name__}: {e}")
        return False

    if not rows:
        _warn("Kite returned 0 holdings. Account may be empty.")
        return True

    _ok(f"Fetched {len(rows)} holdings from Kite Connect")
    print()
    header = f"  {'#':>2}  {'Symbol':<12}  {'Qty':>6}  {'Avg Cost':>11}  {'Sector':<14}"
    print(header)
    print("  " + "-" * (len(header) - 2))
    for i, row in enumerate(rows[:5], start=1):
        sym = row["symbol"]
        qty = row["quantity"]
        avg = row["avg_cost"]
        sector = row.get("sector") or "-"
        print(f"  {i:>2}  {sym:<12}  {qty:>6}  {avg:>11.2f}  {sector:<14}")
    if len(rows) > 5:
        print(f"  ... and {len(rows) - 5} more")
    return True


def buy_dates_overlay_status() -> None:
    _section("Step 6 — Buy-date overlay (optional, for STCG/LTCG accuracy)")
    overlay = kite_client.BUY_DATES_OVERLAY
    if overlay.is_file():
        try:
            data = json.loads(overlay.read_text(encoding="utf-8"))
            n = len(data) if isinstance(data, dict) else 0
            _ok(f"Buy-date overlay present at {overlay} ({n} entries)")
        except Exception as e:
            _warn(f"Buy-date overlay unreadable: {e}")
    else:
        _warn(f"No overlay at {overlay}")
        _info("Kite's holdings() API does not return purchase dates.")
        _info("To preserve STCG/LTCG accuracy, run:")
        _info(f"  python3 {REPO_ROOT / 'scripts' / 'seed_buy_dates_from_csv.py'}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Zerodha Kite Connect setup.")
    parser.add_argument("--check-env", action="store_true",
                        help="Only verify env vars; do not call Zerodha.")
    parser.add_argument("--reset-token", action="store_true",
                        help="Clear today's cached token before running auth check.")
    args = parser.parse_args()

    print(f"{BOLD}Zerodha Kite Connect — Setup Verifier{RESET}")
    print(f"Repo root: {REPO_ROOT}")

    if not check_env():
        return 1
    remind_redirect_url()

    if args.check_env:
        return 0

    if not check_dependencies():
        return 1

    if not run_auth_check(force_fresh=args.reset_token):
        return 1

    if not run_holdings_check():
        return 1

    buy_dates_overlay_status()

    print()
    print(f"{GREEN}{BOLD}All checks passed.{RESET} Kite Connect is ready.")
    print(f"Token cached at {kite_client._today_token_path()}")
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
