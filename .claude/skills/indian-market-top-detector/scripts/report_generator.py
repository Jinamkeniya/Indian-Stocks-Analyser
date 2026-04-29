"""JSON and Markdown report generation."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


def _ist_now() -> datetime:
    return datetime.now(ZoneInfo("Asia/Kolkata"))


def write_reports(
    output_dir: Path,
    payload: dict,
    prefix: str = "indian_market_top_detector",
) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    ts = _ist_now().strftime("%Y-%m-%d_%H%M%S")
    json_path = output_dir / f"{prefix}_{ts}.json"
    md_path = output_dir / f"{prefix}_{ts}.md"

    payload_out = dict(payload)
    payload_out["report_generated_at_ist"] = _ist_now().isoformat()

    json_path.write_text(
        json.dumps(payload_out, indent=2, default=str),
        encoding="utf-8",
    )

    sc = payload_out.get("scorer") or {}
    comp = payload_out.get("components") or {}

    lines = [
        "# Indian Market Top Detector Report",
        "",
        f"**Generated (IST):** {payload_out['report_generated_at_ist']}",
        "",
        "## Summary",
        "",
        f"| Field | Value |",
        f"| --- | --- |",
        f"| Composite score (0–100) | **{sc.get('composite_score', '—')}** |",
        f"| Risk zone | **{sc.get('risk_zone', '—')}** |",
        "",
        "### Recommended risk-budget action",
        "",
        f"{sc.get('recommended_action', '')}",
        "",
        "## Component breakdown",
        "",
        "| Component | Score |",
        "| --- | ---: |",
    ]
    for name, block in comp.items():
        lines.append(f"| {name.replace('_', ' ').title()} | {block.get('score', '—')} |")

    lines.extend([
        "",
        "## Weights",
        "",
    ])
    for k, w in (sc.get("weights") or {}).items():
        lines.append(f"- **{k}:** {w * 100:.0f}%")

    lines.extend([
        "",
        "## Detail (JSON keys)",
        "",
        "See companion `.json` for full structured output (distribution counts, sector returns, technical flags, sentiment inputs).",
        "",
        "---",
        "*INR for prices where shown; methodology in skill `references/`.*",
    ])

    md_path.write_text("\n".join(lines), encoding="utf-8")
    return json_path, md_path
