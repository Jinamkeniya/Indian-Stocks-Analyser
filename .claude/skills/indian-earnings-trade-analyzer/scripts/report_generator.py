"""Emit schema_version 1.0 JSON and ranked markdown report."""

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
        key=lambda r: (-r["composite_score"], r["symbol"]),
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
        "# Indian earnings trade analyzer — ranked results",
        "",
        f"- **Generated (IST)**: {payload['generated_at']}",
        f"- **Schema**: {payload['schema_version']}",
        "",
        "## Ranked candidates",
        "",
        "| Rank | Symbol | Earnings date | Gap % | Composite | Grade | Gap | PreTrend | Vol | MA200 | MA50 |",
        "|------|--------|---------------|-------|-----------|-------|-----|----------|-----|-------|------|",
    ]
    for i, r in enumerate(rows, start=1):
        c = r["components"]
        d = r.get("details") or {}
        gap_pct = d.get("gap_size", {}).get("gap_pct", "")
        lines.append(
            f"| {i} | {r['symbol']} | {r['earnings_date']} | {gap_pct} | "
            f"{r['composite_score']} | {r['grade']} | "
            f"{c.get('gap_size', '')} | {c.get('pre_earnings_trend', '')} | "
            f"{c.get('volume_trend', '')} | {c.get('ma200', '')} | {c.get('ma50', '')} |"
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
    stem = f"earnings_trade_analysis_{_file_ts()}"
    json_path = output_dir / f"{stem}.json"
    md_path = output_dir / f"{stem}.md"
    write_json(json_path, payload)
    write_markdown(md_path, payload)
    return json_path, md_path
