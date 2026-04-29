"""Emit JSON and Markdown reports for VCP screen results."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


IST = ZoneInfo("Asia/Kolkata")
SCHEMA_VERSION = "1.0"


def _timestamp() -> str:
    return datetime.now(IST).strftime("%Y-%m-%d_%H%M%S")


def _generated_at_iso() -> str:
    return datetime.now(IST).isoformat(timespec="seconds")


def write_reports(
    output_dir: Path,
    payload: dict,
    top_n: int | None,
) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    ts = _timestamp()
    base = f"vcp_screen_{ts}"
    json_path = output_dir / f"{base}.json"
    md_path = output_dir / f"{base}.md"

    ranked: list[dict] = payload.get("ranked", [])
    if top_n is not None and top_n > 0:
        ranked = ranked[:top_n]

    out_json = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": _generated_at_iso(),
        "timezone": "Asia/Kolkata",
        **{k: v for k, v in payload.items() if k != "ranked"},
        "ranked": ranked,
    }

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(out_json, f, indent=2, ensure_ascii=False)

    lines = [
        "# Indian VCP Screener — Results",
        "",
        f"- **Generated (IST)**: {out_json['generated_at']}",
        f"- **Universe**: {payload.get('universe_note', 'N/A')}",
        f"- **Benchmark**: {payload.get('benchmark', 'NIFTY 50')}",
        f"- **Candidates in table**: {len(ranked)}",
        "",
        "## Ranked candidates",
        "",
        "| Rank | Symbol | Score | Pivot (₹) | Stop (₹) | Risk % | RS rank | RS score | Contractions |",
        "|------|--------|-------|-----------|----------|--------|---------|----------|---------------|",
    ]
    for i, row in enumerate(ranked, start=1):
        sym = row.get("symbol", "")
        sc = row.get("composite", "")
        piv = row.get("pivot_price", "") or ""
        stp = row.get("stop_price", "") or ""
        rk = row.get("risk_pct", "")
        if rk == "" or rk is None:
            rks = ""
        else:
            rks = str(rk)
        rsr = row.get("rs_rank", "")
        rs = row.get("relative_strength_score", "")
        nc = row.get("contractions_count", "")
        lines.append(
            f"| {i} | {sym} | {sc} | {piv} | {stp} | {rks} | {rsr} | {rs} | {nc} |"
        )

    lines.extend(
        [
            "",
            "## Component weights",
            "",
            "| Component | Weight |",
            "|-----------|--------|",
            "| Trend Template | 20% |",
            "| VCP pattern | 30% |",
            "| Volume | 15% |",
            "| Pivot proximity | 20% |",
            "| Relative strength | 15% |",
            "",
            "See `references/scoring_system.md` for interpretation.",
        ]
    )

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    return json_path, md_path
