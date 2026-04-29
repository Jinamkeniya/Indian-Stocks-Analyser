#!/usr/bin/env python3
"""JSON + Markdown reports for Indian FTD detector (IST timestamps, Nifty points)."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def ist_now() -> datetime:
    return datetime.now(IST)


def build_payload(
    market_state: dict[str, Any],
    post_ftd: dict[str, Any],
    bars_nifty: int,
    bars_bank: int,
    api_stats: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble serializable report dict."""
    ts = ist_now()
    ts_file = ts.strftime("%Y-%m-%d_%H%M%S")
    ts_iso = ts.strftime("%Y-%m-%d %H:%M:%S %Z")

    nifty_h = post_ftd.get("nifty") or {}
    bank_h = post_ftd.get("bank_nifty") or {}
    n_score = nifty_h.get("quality_score")
    b_score = bank_h.get("quality_score")
    combined_scores = [s for s in (n_score, b_score) if s is not None]
    combined_conservative = min(combined_scores) if combined_scores else None

    return {
        "meta": {
            "generated_at_ist": ts_iso,
            "filename_timestamp": ts_file,
            "bars_nifty": bars_nifty,
            "bars_bank": bars_bank,
            "api_stats": api_stats or {},
        },
        "market_state": market_state,
        "post_ftd_health": post_ftd,
        "summary": {
            "headline_regime": market_state.get("headline_regime"),
            "dual_confirmation": market_state.get("dual_confirmation"),
            "nifty_state": market_state.get("nifty", {}).get("state"),
            "bank_nifty_state": market_state.get("bank_nifty", {}).get("state"),
            "quality_score_nifty": n_score,
            "quality_score_bank_nifty": b_score,
            "quality_score_conservative_min": combined_conservative,
        },
    }


def _md_table_row(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def render_markdown(payload: dict[str, Any]) -> str:
    meta = payload["meta"]
    ms = payload["market_state"]
    pf = payload["post_ftd_health"]
    summ = payload["summary"]
    lines: list[str] = []

    lines.append("# Indian Follow-Through Day (FTD) Detector Report")
    lines.append("")
    lines.append(f"**Generated (IST):** {meta['generated_at_ist']}")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(_md_table_row(["Field", "Value"]))
    lines.append(_md_table_row(["---", "---"]))
    lines.append(_md_table_row(["Regime headline", str(summ.get("headline_regime", ""))]))
    lines.append(
        _md_table_row(["Dual FTD confirmation", str(summ.get("dual_confirmation"))])
    )
    lines.append(_md_table_row(["Nifty 50 state", str(summ.get("nifty_state", ""))]))
    lines.append(
        _md_table_row(["Bank Nifty state", str(summ.get("bank_nifty_state", ""))])
    )
    lines.append(
        _md_table_row(
            ["Quality score (Nifty)", str(summ.get("quality_score_nifty", "n/a"))]
        )
    )
    lines.append(
        _md_table_row(
            [
                "Quality score (Bank Nifty)",
                str(summ.get("quality_score_bank_nifty", "n/a")),
            ]
        )
    )
    lines.append(
        _md_table_row(
            [
                "Conservative score (min)",
                str(summ.get("quality_score_conservative_min", "n/a")),
            ]
        )
    )
    lines.append("")

    for label, key in (("Nifty 50", "nifty"), ("Bank Nifty", "bank_nifty")):
        ia = ms.get(key, {})
        ph = pf.get("nifty" if key == "nifty" else "bank_nifty", {})
        lines.append(f"## {label}")
        lines.append("")
        lines.append(f"- **State:** `{ia.get('state')}`")
        lines.append(
            f"- **Swing high:** {ia.get('swing_high_date')} @ **{ia.get('swing_high_close')}** (close, points)"
        )
        lines.append(
            f"- **Swing low:** {ia.get('swing_low_date')} @ **{ia.get('swing_low_close')}** (close, points)"
        )
        lines.append(f"- **Decline (high to low):** {ia.get('decline_pct')}%")
        lines.append(f"- **Down days in decline:** {ia.get('down_days_in_decline')}")
        lines.append(f"- **Days since swing low:** {ia.get('days_since_swing_low')}")
        ftd = ia.get("ftd")
        if ftd:
            lines.append(
                f"- **FTD session:** {ftd.get('date')} | close **{ftd.get('close')}** | "
                f"low **{ftd.get('low')}** | day move **+{ftd.get('pct_change')}%** | tier **{ftd.get('tier')}**"
            )
        else:
            lines.append("- **FTD session:** none in current window")
        for note in ia.get("notes") or []:
            lines.append(f"  - {note}")
        lines.append("")
        lines.append("### Post-FTD health")
        lines.append("")
        pt = ph.get("power_trend") or {}
        lines.append(f"- **Applicable:** {ph.get('applicable')}")
        lines.append(
            f"- **Distribution days after FTD:** {ph.get('distribution_days_after_ftd')}"
        )
        lines.append(f"- **Distribution fail (≥5):** {ph.get('distribution_fail')}")
        lines.append(
            f"- **Invalidated (close < FTD low):** {ph.get('invalidated_below_ftd_low')}"
        )
        lines.append(f"- **Power trend active:** {pt.get('active')}")
        if pt.get("ema21") is not None:
            lines.append(
                f"  - 21 EMA: **{pt.get('ema21')}** | 50 SMA: **{pt.get('sma50')}** | "
                f"last close: **{pt.get('price')}**"
            )
        lines.append(f"- **Quality score:** {ph.get('quality_score')}")
        lines.append(f"- **Exposure guidance:** {ph.get('exposure_guidance')}")
        for note in ph.get("notes") or []:
            lines.append(f"  - {note}")
        lines.append("")

    lines.append("## Data")
    lines.append("")
    lines.append(f"- Nifty bars used: **{meta.get('bars_nifty')}**")
    lines.append(f"- Bank Nifty bars used: **{meta.get('bars_bank')}**")
    stats = meta.get("api_stats") or {}
    if stats:
        lines.append(f"- API calls (client): **{stats.get('api_calls_made', 'n/a')}**")
    lines.append("")
    lines.append(
        "*Points are index levels (Nifty 50 / Nifty Bank). Not investment advice.*"
    )
    return "\n".join(lines)


def write_reports(payload: dict[str, Any], output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    ts = payload["meta"]["filename_timestamp"]
    base = output_dir / f"ftd_detector_{ts}"
    json_path = base.with_suffix(".json")
    md_path = base.with_suffix(".md")

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(render_markdown(payload))

    return json_path, md_path
