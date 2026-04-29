#!/usr/bin/env python3
"""Indian Market Environment — pre-market briefing snapshot.

Fetches India + global + currency + commodity + rates + FII/DII data and
produces a concise Markdown briefing.

No API keys required. GIFT Nifty fetched via web scrape (best-effort).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field, asdict
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / ".claude" / "skills" / "_shared"))

try:
    from nse_data_client import NSEDataClient  # type: ignore
except Exception as e:
    print(f"ERROR: cannot import NSEDataClient: {e}", file=sys.stderr)
    sys.exit(1)

try:
    import requests
except ImportError:
    requests = None


GLOBAL_SYMBOLS = {
    "S&P 500": "^GSPC",
    "Nasdaq": "^IXIC",
    "Dow": "^DJI",
    "FTSE 100": "^FTSE",
    "DAX": "^GDAXI",
    "Stoxx 600": "^STOXX",
    "Nikkei 225": "^N225",
    "Hang Seng": "^HSI",
    "Shanghai": "000001.SS",
    "KOSPI": "^KS11",
}

INDIAN_INDICES = [
    ("Nifty 50", "NIFTY 50"),
    ("Bank Nifty", "NIFTY BANK"),
    ("Nifty Next 50", "NIFTY NEXT 50"),
    ("Nifty Midcap 150", "NIFTY MIDCAP 150"),
    ("Nifty Smallcap 250", "NIFTY SMLCAP 250"),
    ("Sensex", "SENSEX"),
    ("India VIX", "INDIA VIX"),
]

COMMODITIES = {
    "Brent Crude": "BZ=F",
    "WTI Crude": "CL=F",
    "Gold (USD)": "GC=F",
    "Silver (USD)": "SI=F",
    "Copper (USD)": "HG=F",
}

CURRENCIES = {
    "USD/INR": "USDINR=X",
    "EUR/INR": "EURINR=X",
    "GBP/INR": "GBPINR=X",
    "JPY/INR": "JPYINR=X",
}


@dataclass
class IndexSnapshot:
    name: str
    symbol: str
    close: Optional[float] = None
    change: Optional[float] = None
    change_pct: Optional[float] = None
    date: Optional[str] = None
    fifty_two_w_high: Optional[float] = None
    fifty_two_w_low: Optional[float] = None


@dataclass
class EnvSnapshot:
    as_of: str
    indian_indices: list[IndexSnapshot] = field(default_factory=list)
    global_indices: list[IndexSnapshot] = field(default_factory=list)
    currencies: list[IndexSnapshot] = field(default_factory=list)
    commodities: list[IndexSnapshot] = field(default_factory=list)
    india_vix: Optional[float] = None
    india_vix_20d_avg: Optional[float] = None
    gift_nifty: Optional[dict] = None
    nifty_prior_close: Optional[float] = None
    fii_flows: Optional[dict] = None
    dii_flows: Optional[dict] = None
    india_10y: Optional[float] = None
    verdict: str = ""
    bias: str = "NEUTRAL"
    warnings: list[str] = field(default_factory=list)


def fetch_index_snapshot(client: NSEDataClient, name: str, symbol: str) -> IndexSnapshot:
    snap = IndexSnapshot(name=name, symbol=symbol)
    quote = client.get_quote(symbol)
    if not quote:
        hist = client.get_historical_prices(symbol, days=30)
        if hist and len(hist) >= 2:
            snap.close = hist[0]["close"]
            snap.change = hist[0]["close"] - hist[1]["close"]
            snap.change_pct = round(snap.change / hist[1]["close"] * 100, 2) if hist[1]["close"] else None
            snap.date = hist[0]["date"]
        return snap
    snap.close = quote.get("close") or quote.get("price")
    snap.change = quote.get("change")
    snap.change_pct = quote.get("changesPercentage")
    snap.date = quote.get("date")
    snap.fifty_two_w_high = quote.get("yearHigh")
    snap.fifty_two_w_low = quote.get("yearLow")
    return snap


def fetch_gift_nifty() -> Optional[dict]:
    """Best-effort scrape of GIFT Nifty (previously SGX Nifty).

    GIFT Nifty trades on NSE IX in Gandhinagar (GIFT City). We attempt
    a few public sources; if all fail, return None.
    """
    if requests is None:
        return None
    sources = [
        "https://www.moneycontrol.com/stocksmarketsindia/sgxnifty.php",
        "https://www.nse-ix.com/",
    ]
    for url in sources:
        try:
            resp = requests.get(url, timeout=5, headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
            })
            if resp.status_code != 200:
                continue
            text = resp.text
            # Look for numeric index value patterns (e.g., "Nifty Future" near a number)
            # Heuristic search — may not always match; failure → return None gracefully
            m = re.search(r"(?:GIFT|SGX)\s*Nifty.{0,200}?(\d{2},\d{3}(?:\.\d+)?|\d{5}(?:\.\d+)?)", text, re.I | re.S)
            if m:
                val_str = m.group(1).replace(",", "")
                try:
                    val = float(val_str)
                    if 15000 <= val <= 50000:  # sanity check for Nifty levels
                        return {"value": val, "source": url, "ts": datetime.now().isoformat()}
                except ValueError:
                    pass
        except Exception:
            continue
    return None


def fetch_india_10y_proxy(client: NSEDataClient) -> Optional[float]:
    """Best-effort India 10Y G-Sec yield."""
    snap = client.get_quote("^INDG10YR")
    if snap and snap.get("close"):
        return round(float(snap["close"]), 2)
    return None


def fetch_fii_dii(client: NSEDataClient) -> tuple[Optional[dict], Optional[dict]]:
    data = client.get_fii_dii_data()
    if not data:
        return None, None
    fii = dii = None
    # NSE API returns a list of dicts with category, equityFlow, etc.
    if isinstance(data, list):
        for rec in data:
            cat = rec.get("category", "").upper()
            if "FII" in cat and "FUTURES" not in cat:
                fii = rec
            elif "DII" in cat and "FUTURES" not in cat:
                dii = rec
    elif isinstance(data, dict):
        for key in ("FIIData", "DIIData"):
            val = data.get(key)
            if val:
                if "FII" in key:
                    fii = val
                else:
                    dii = val
    return fii, dii


def compute_india_vix_context(client: NSEDataClient) -> tuple[Optional[float], Optional[float]]:
    hist = client.get_historical_prices("INDIA VIX", days=40)
    if not hist:
        return None, None
    closes = [r["close"] for r in sorted(hist, key=lambda x: x["date"])]
    if not closes:
        return None, None
    latest = closes[-1]
    if len(closes) >= 20:
        avg20 = sum(closes[-20:]) / 20
    else:
        avg20 = sum(closes) / len(closes)
    return round(latest, 2), round(avg20, 2)


def compute_verdict(env: EnvSnapshot) -> tuple[str, str]:
    """Return (verdict_text, bias)."""
    risk_on = 0
    risk_off = 0
    notes: list[str] = []

    if env.india_vix is not None and env.india_vix_20d_avg is not None:
        if env.india_vix < env.india_vix_20d_avg * 0.9:
            risk_on += 1
            notes.append(f"VIX {env.india_vix:.1f} below 20-day avg {env.india_vix_20d_avg:.1f} → complacency / risk-on")
        elif env.india_vix > env.india_vix_20d_avg * 1.2:
            risk_off += 2
            notes.append(f"VIX {env.india_vix:.1f} spiking above 20-day avg {env.india_vix_20d_avg:.1f} → risk-off")
        if env.india_vix > 25:
            risk_off += 1
            notes.append(f"VIX {env.india_vix:.1f} above 25 → fear regime")

    # GIFT Nifty delta
    if env.gift_nifty and env.nifty_prior_close:
        delta = env.gift_nifty["value"] - env.nifty_prior_close
        delta_pct = delta / env.nifty_prior_close * 100
        if delta_pct > 0.5:
            risk_on += 1
            notes.append(f"GIFT Nifty {delta_pct:+.2f}% vs prior close → positive open bias")
        elif delta_pct < -0.5:
            risk_off += 1
            notes.append(f"GIFT Nifty {delta_pct:+.2f}% vs prior close → gap-down open")

    # USD/INR
    usd_inr = next((c for c in env.currencies if c.name == "USD/INR"), None)
    if usd_inr and usd_inr.close:
        if usd_inr.close > 85.5:
            risk_off += 1
            notes.append(f"USD/INR ₹{usd_inr.close:.2f} elevated (>85.5) → INR weakness, FII outflow pressure")
        elif usd_inr.close < 82.0:
            risk_on += 1
            notes.append(f"USD/INR ₹{usd_inr.close:.2f} below 82 → INR strength, FII-friendly")

    # Crude
    brent = next((c for c in env.commodities if c.name == "Brent Crude"), None)
    if brent and brent.close:
        if brent.close > 95:
            risk_off += 1
            notes.append(f"Brent ${brent.close:.1f}/bbl > $95 → inflation / OMC margin headwind")
        elif brent.close < 70:
            risk_on += 1
            notes.append(f"Brent ${brent.close:.1f}/bbl < $70 → favourable for Indian macro")

    # FII
    if env.fii_flows:
        try:
            eq_flow_str = str(env.fii_flows.get("netValue") or env.fii_flows.get("buyValue") or "")
            # naive parse — keep qualitative
            if any(x in eq_flow_str for x in ("-", "−")):
                notes.append("FII net outflow on last session")
                risk_off += 1
            elif eq_flow_str and eq_flow_str.replace(".", "", 1).replace(",", "").lstrip("-").isdigit():
                if float(eq_flow_str.replace(",", "")) > 1500:
                    notes.append(f"FII net inflow ₹{eq_flow_str} Cr on last session")
                    risk_on += 1
        except Exception:
            pass

    # US close overnight influence
    sp = next((g for g in env.global_indices if g.name == "S&P 500"), None)
    if sp and sp.change_pct is not None:
        if sp.change_pct > 0.7:
            risk_on += 1
        elif sp.change_pct < -0.7:
            risk_off += 1

    if risk_on > risk_off + 1:
        bias = "RISK-ON"
    elif risk_off > risk_on + 1:
        bias = "RISK-OFF"
    else:
        bias = "NEUTRAL / MIXED"

    summary_parts = [f"Overall bias: **{bias}**."]
    if notes:
        summary_parts.append("Key drivers: " + "; ".join(notes[:3]) + ".")
    return " ".join(summary_parts), bias


def build_snapshot(skip_gift: bool) -> EnvSnapshot:
    client = NSEDataClient()
    env = EnvSnapshot(as_of=date.today().isoformat())

    for name, sym in INDIAN_INDICES:
        snap = fetch_index_snapshot(client, name, sym)
        env.indian_indices.append(snap)
        if name == "Nifty 50":
            env.nifty_prior_close = snap.close

    for name, sym in GLOBAL_SYMBOLS.items():
        env.global_indices.append(fetch_index_snapshot(client, name, sym))

    for name, sym in CURRENCIES.items():
        env.currencies.append(fetch_index_snapshot(client, name, sym))

    for name, sym in COMMODITIES.items():
        env.commodities.append(fetch_index_snapshot(client, name, sym))

    env.india_vix, env.india_vix_20d_avg = compute_india_vix_context(client)
    env.india_10y = fetch_india_10y_proxy(client)
    env.fii_flows, env.dii_flows = fetch_fii_dii(client)

    if not skip_gift:
        env.gift_nifty = fetch_gift_nifty()
        if env.gift_nifty is None:
            env.warnings.append("GIFT Nifty fetch failed — check moneycontrol manually.")

    env.verdict, env.bias = compute_verdict(env)
    return env


def render_markdown(env: EnvSnapshot) -> str:
    lines = []
    lines.append("# Indian Market Environment — Pre-Market Briefing")
    lines.append("")
    lines.append(f"**As of:** {env.as_of} (IST)")
    lines.append(f"**Bias:** {env.bias}")
    lines.append("")
    lines.append("## Verdict")
    lines.append("")
    lines.append(env.verdict)
    lines.append("")

    if env.warnings:
        lines.append("**Warnings:**")
        for w in env.warnings:
            lines.append(f"- {w}")
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## India Snapshot")
    lines.append("")
    lines.append("| Index | Close | Δ | Δ % | 52w High | 52w Low |")
    lines.append("|-------|-------|---|-----|----------|---------|")
    for s in env.indian_indices:
        close = f"{s.close:,.2f}" if s.close is not None else "—"
        chg = f"{s.change:+,.2f}" if s.change is not None else "—"
        chg_pct = f"{s.change_pct:+.2f}%" if s.change_pct is not None else "—"
        high = f"{s.fifty_two_w_high:,.2f}" if s.fifty_two_w_high is not None else "—"
        low = f"{s.fifty_two_w_low:,.2f}" if s.fifty_two_w_low is not None else "—"
        lines.append(f"| {s.name} | {close} | {chg} | {chg_pct} | {high} | {low} |")
    lines.append("")
    if env.india_vix is not None:
        lines.append(f"**India VIX**: {env.india_vix:.2f} (20-day avg: {env.india_vix_20d_avg:.2f})")
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## Overnight & Pre-Open")
    lines.append("")
    if env.gift_nifty and env.nifty_prior_close:
        delta = env.gift_nifty["value"] - env.nifty_prior_close
        delta_pct = delta / env.nifty_prior_close * 100
        lines.append(f"- **GIFT Nifty**: {env.gift_nifty['value']:,.2f} ({delta:+,.2f}, {delta_pct:+.2f}% vs prior Nifty close)")
        lines.append("")
    lines.append("### Global Indices")
    lines.append("")
    lines.append("| Market | Close | Δ | Δ % |")
    lines.append("|--------|-------|---|-----|")
    for s in env.global_indices:
        close = f"{s.close:,.2f}" if s.close is not None else "—"
        chg = f"{s.change:+,.2f}" if s.change is not None else "—"
        chg_pct = f"{s.change_pct:+.2f}%" if s.change_pct is not None else "—"
        lines.append(f"| {s.name} | {close} | {chg} | {chg_pct} |")
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## Currency & Commodity")
    lines.append("")
    lines.append("### Currencies (INR cross rates)")
    lines.append("")
    lines.append("| Pair | Level | Δ % |")
    lines.append("|------|-------|-----|")
    for s in env.currencies:
        lvl = f"{s.close:,.2f}" if s.close is not None else "—"
        chg_pct = f"{s.change_pct:+.2f}%" if s.change_pct is not None else "—"
        lines.append(f"| {s.name} | {lvl} | {chg_pct} |")
    lines.append("")
    lines.append("### Commodities")
    lines.append("")
    lines.append("| Commodity | Level | Δ % |")
    lines.append("|-----------|-------|-----|")
    for s in env.commodities:
        lvl = f"{s.close:,.2f}" if s.close is not None else "—"
        chg_pct = f"{s.change_pct:+.2f}%" if s.change_pct is not None else "—"
        lines.append(f"| {s.name} | {lvl} | {chg_pct} |")
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## Rates & Institutional Flows")
    lines.append("")
    if env.india_10y is not None:
        lines.append(f"- **India 10Y G-Sec yield**: {env.india_10y:.2f}%")
    if env.fii_flows:
        buy = env.fii_flows.get("buyValue", "n/a")
        sell = env.fii_flows.get("sellValue", "n/a")
        net = env.fii_flows.get("netValue", "n/a")
        dt = env.fii_flows.get("date", "n/a")
        lines.append(f"- **FII equity flows** ({dt}): buy ₹{buy} Cr / sell ₹{sell} Cr / **net ₹{net} Cr**")
    if env.dii_flows:
        buy = env.dii_flows.get("buyValue", "n/a")
        sell = env.dii_flows.get("sellValue", "n/a")
        net = env.dii_flows.get("netValue", "n/a")
        dt = env.dii_flows.get("date", "n/a")
        lines.append(f"- **DII equity flows** ({dt}): buy ₹{buy} Cr / sell ₹{sell} Cr / **net ₹{net} Cr**")
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## Key Levels to Watch")
    lines.append("")
    nifty = next((x for x in env.indian_indices if x.name == "Nifty 50"), None)
    if nifty and nifty.close:
        lines.append(f"- **Nifty 50**: {nifty.close:,.0f}")
        lines.append(f"  - Support (rough): {(nifty.close * 0.99):,.0f} (-1%), {(nifty.close * 0.975):,.0f} (-2.5%)")
        lines.append(f"  - Resistance (rough): {(nifty.close * 1.01):,.0f} (+1%), {(nifty.close * 1.025):,.0f} (+2.5%)")
    bn = next((x for x in env.indian_indices if x.name == "Bank Nifty"), None)
    if bn and bn.close:
        lines.append(f"- **Bank Nifty**: {bn.close:,.0f} — watch 1% / 2% bands around current level")
    usd_inr = next((c for c in env.currencies if c.name == "USD/INR"), None)
    if usd_inr and usd_inr.close:
        lines.append(f"- **USD/INR**: {usd_inr.close:.2f} — alert > 85.5 (INR weakness risk), alert < 82.0 (INR strength)")
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## Calendar Notes")
    lines.append("")
    lines.append("Run `economic-calendar-fetcher` skill or the `earnings-calendar` skill for a detailed next-7-day agenda. "
                 "Prioritize RBI MPC decisions, India CPI/WPI/IIP release days, Union Budget, and quarterly results days.")
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("*Snapshot generated by `indian-market-environment`. Verify all signals before acting.*")
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Indian Market Environment snapshot")
    ap.add_argument("--output-dir", default="reports")
    ap.add_argument("--skip-gift", action="store_true", help="Skip GIFT Nifty scrape")
    ap.add_argument("--json", action="store_true")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    env = build_snapshot(skip_gift=args.skip_gift)

    md_path = output_dir / f"market_environment_{env.as_of}.md"
    md_path.write_text(render_markdown(env), encoding="utf-8")
    print(f"Wrote {md_path}")

    if args.json:
        json_path = output_dir / f"market_environment_{env.as_of}.json"
        serializable = asdict(env)
        json_path.write_text(json.dumps(serializable, indent=2, default=str), encoding="utf-8")
        print(f"Wrote {json_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
