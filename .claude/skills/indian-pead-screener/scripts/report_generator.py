"""Emit schema_version 1.0 JSON and markdown for PEAD screener."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
SCHEMA_VERSION = "1.0"


def _ist_now_iso() -> str:
    return datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST")


def _file_ts() -> str:
    return datetime.now(IST).strftime("%Y-%m-%d_%H%M%S")


def build_payload(
    results: list[dict],
    *,
    filtered_out: list[dict],
    options: dict,
) -> dict:
    ranked = sorted(
        results,
        key=lambda r: (-float(r["composite_score"]), r["symbol"]),
    )
    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": _ist_now_iso(),
        "options": options,
        "candidates_ranked": ranked,
        "filtered_out": filtered_out,
    }


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)


def write_markdown(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = payload["candidates_ranked"]
    lines = [
        "# Indian PEAD screener — weekly post-earnings setups",
        "",
        f"- **Generated (IST)**: {payload['generated_at']}",
        f"- **Schema**: {payload['schema_version']}",
        "",
        "Stages: **MONITORING** → **SIGNAL_READY** (red week) → **BREAKOUT** (close > red high) → **EXPIRED** (>5 weeks from earnings week).",
        "",
        "## Ranked candidates",
        "",
        "| Rank | Symbol | Earnings | Stage | Wks | Composite | Setup | Breakout | Liq | RR sc | Entry | Stop | Target | 2R |",
        "|------|--------|----------|-------|-----|-----------|-------|----------|-----|-------|-------|------|--------|-----|",
    ]
    for i, r in enumerate(rows, start=1):
        c = r["components"]
        rr = r.get("risk_reward") or {}
        entry = rr.get("entry_inr", "")
        stop = rr.get("stop_inr", "")
        tgt = rr.get("target_inr", "")
        rratio = rr.get("reward_risk_ratio", "")
        lines.append(
            f"| {i} | {r['symbol']} | {r['earnings_date']} | {r['stage']} | "
            f"{r['weeks_since_earnings']} | {r['composite_score']} | "
            f"{c.get('setup_quality', '')} | {c.get('breakout_strength', '')} | "
            f"{c.get('liquidity', '')} | {c.get('risk_reward', '')} | "
            f"{entry} | {stop} | {tgt} | {rratio} |"
        )

    lines.extend(["", "## Levels (INR)", ""])
    for r in rows:
        rr = r.get("risk_reward") or {}
        lines.append(
            f"- **{r['symbol']}** ({r['stage']}): entry {rr.get('entry_inr', '—')}, "
            f"stop {rr.get('stop_inr', '—')}, target {rr.get('target_inr', '—')}, "
            f"R:R {rr.get('reward_risk_ratio', '—')}, risk % of entry "
            f"{rr.get('risk_pct_of_entry', '—')}"
        )

    fo = payload.get("filtered_out") or []
    if fo:
        lines.extend(["", "## Filtered out", ""])
        for item in fo:
            lines.append(
                f"- **{item.get('symbol', '?')}** ({item.get('earnings_date', '')}): "
                f"{item.get('reason', 'unknown')}"
            )

    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def write_reports(output_dir: Path, payload: dict) -> tuple[Path, Path]:
    stem = f"pead_screen_{_file_ts()}"
    json_path = output_dir / f"{stem}.json"
    md_path = output_dir / f"{stem}.md"
    write_json(json_path, payload)
    write_markdown(md_path, payload)
    return json_path, md_path
