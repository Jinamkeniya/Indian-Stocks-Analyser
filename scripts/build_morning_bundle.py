#!/usr/bin/env python3
"""Daily Morning Scan — bundle builder.

Runs Phase 1 (Context) + Phase 2 (Risk) + Phase 3 (Exposure Gate) sub-skill
scripts in sequence, picks up their JSON outputs from ``reports/``, and
stitches everything into a single ``reports/morning_scan_bundle_<DATE>.json``
file. Also reads the last 5 prior bundles to populate a rolling regime
tracker the agent can render in the morning report.

The agent reads ONE bundle JSON instead of hunting for 10 latest files. The
agent still owns the narrative (Phase 6 of daily-morning-scan), exposure
interpretation, sector trend-flip detection, and idea generation (Phase 4-5).

Design principles:
- Stdlib + subprocess only (no third-party deps in this orchestrator).
- Each sub-skill failure is isolated: bundle marks it ``status: FAILED`` with
  ``error`` and continues. Never fail the whole run because one upstream
  skill is offline.
- All sub-skills run with PYTHONPATH=.claude/skills/_shared so they can
  import ``nse_data_client``.
- File naming patterns are pinned by inspection of upstream scripts.

Usage:
    python3 scripts/build_morning_bundle.py
    python3 scripts/build_morning_bundle.py --output-dir reports/
    python3 scripts/build_morning_bundle.py --skip-economic --skip-earnings
    python3 scripts/build_morning_bundle.py --history-runs 7

Run from repo root.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import traceback
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS = REPO_ROOT / ".claude" / "skills"
SHARED = SKILLS / "_shared"
DEFAULT_REPORTS = REPO_ROOT / "reports"

IST = timezone(timedelta(hours=5, minutes=30))


def ist_now() -> datetime:
    return datetime.now(IST)


def today_iso() -> str:
    return ist_now().date().isoformat()


def load_json_safe(path: Path) -> dict | list | None:
    """Read JSON, return None on any error."""
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def latest_match(reports: Path, prefix: str, suffix: str = ".json") -> Path | None:
    """Return the most recently modified file matching ``prefix*suffix``."""
    candidates = sorted(
        reports.glob(f"{prefix}*{suffix}"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return candidates[0] if candidates else None


def run_subskill(
    label: str,
    cmd: list[str],
    *,
    cwd: Path = REPO_ROOT,
    timeout: int = 240,
    capture_stdout: bool = False,
) -> dict:
    """Invoke a sub-skill script, capture its result, return a status dict."""
    env = os.environ.copy()
    pythonpath = str(SHARED)
    if env.get("PYTHONPATH"):
        pythonpath = pythonpath + os.pathsep + env["PYTHONPATH"]
    env["PYTHONPATH"] = pythonpath

    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        return {
            "status": "FAILED",
            "label": label,
            "error": f"timeout after {timeout}s",
            "cmd": cmd,
            "stderr": (exc.stderr or "")[-500:] if exc.stderr else "",
        }
    except Exception as exc:  # pragma: no cover - defensive
        return {
            "status": "FAILED",
            "label": label,
            "error": f"{type(exc).__name__}: {exc}",
            "cmd": cmd,
        }

    result: dict = {
        "label": label,
        "cmd": cmd,
        "returncode": proc.returncode,
        "stderr_tail": (proc.stderr or "")[-500:],
    }
    if proc.returncode != 0:
        result["status"] = "FAILED"
        result["error"] = f"exit {proc.returncode}"
        return result

    result["status"] = "OK"
    if capture_stdout:
        result["stdout"] = proc.stdout
    return result


def _wrap_with_path(run: dict, *, json_path: Path | None, data) -> dict:
    """Common wrapping: attach json_path + parsed data to a run-result dict."""
    return {
        **run,
        "json_path": str(json_path) if json_path else None,
        "data": data,
    }


def _collect_economic_calendar(reports: Path, today: str, args) -> dict:
    if args.skip_economic:
        return {"status": "SKIPPED", "reason": "--skip-economic flag"}
    api_key = os.environ.get("FMP_API_KEY", "")
    if not api_key:
        return {"status": "SKIPPED", "reason": "FMP_API_KEY not set"}
    econ_path = reports / f"economic_calendar_{today}.json"
    cmd = [
        sys.executable,
        str(SKILLS / "economic-calendar-fetcher" / "scripts" / "get_economic_calendar.py"),
        "--api-key", api_key,
        "--format", "json",
        "--output", str(econ_path),
    ]
    run = run_subskill("economic_calendar", cmd, timeout=60)
    data = load_json_safe(econ_path) if run["status"] == "OK" else None
    return _wrap_with_path(run, json_path=econ_path if data is not None else None, data=data)


def _collect_earnings_calendar(reports: Path, today: str, args) -> dict:
    if args.skip_earnings:
        return {"status": "SKIPPED", "reason": "--skip-earnings flag"}
    start = today
    end = (ist_now().date() + timedelta(days=7)).isoformat()
    earn_path = reports / f"earnings_data_{today}.json"
    cmd = [
        sys.executable,
        str(SKILLS / "earnings-calendar" / "scripts" / "fetch_earnings_india.py"),
        start, end,
    ]
    run = run_subskill("earnings_calendar", cmd, timeout=120, capture_stdout=True)
    data: list | None = None
    if run["status"] == "OK" and run.get("stdout"):
        try:
            data = json.loads(run["stdout"])
            earn_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except Exception as exc:
            run["status"] = "FAILED"
            run["error"] = f"could not parse stdout JSON: {exc}"
    run.pop("stdout", None)  # drop heavy field from bundle
    return {
        **run,
        "json_path": str(earn_path) if data is not None else None,
        "count": len(data) if isinstance(data, list) else None,
        "data": data[:50] if isinstance(data, list) else None,  # cap size
    }


def _collect_market_environment(reports: Path, today: str, args) -> dict:
    if args.skip_environment:
        return {"status": "SKIPPED", "reason": "--skip-environment flag"}
    cmd = [
        sys.executable,
        str(SKILLS / "indian-market-environment" / "scripts" / "market_environment.py"),
        "--output-dir", str(reports),
        "--json",
    ]
    if args.skip_gift:
        cmd.append("--skip-gift")
    run = run_subskill("market_environment", cmd, timeout=180)
    json_path: Path | None = None
    data = None
    if run["status"] == "OK":
        candidate = reports / f"market_environment_{today}.json"
        json_path = candidate if candidate.exists() else latest_match(reports, "market_environment_")
        data = load_json_safe(json_path) if json_path else None
    return _wrap_with_path(run, json_path=json_path, data=data)


def _collect_breadth(reports: Path) -> dict:
    breadth_latest = reports / "breadth_latest.json"
    if breadth_latest.exists():
        return {
            "status": "OK",
            "source": "breadth_latest.json (manually maintained)",
            "json_path": str(breadth_latest),
            "data": load_json_safe(breadth_latest),
        }
    return {
        "status": "MISSING",
        "reason": "no breadth_latest.json; agent should fetch via market-news / web-search",
    }


def collect_phase1(reports: Path, today: str, args) -> dict:
    """Phase 1: economic calendar, earnings calendar, market environment, breadth."""
    return {
        "economic_calendar": _collect_economic_calendar(reports, today, args),
        "earnings_calendar": _collect_earnings_calendar(reports, today, args),
        "market_environment": _collect_market_environment(reports, today, args),
        "breadth": _collect_breadth(reports),
        # News stays an agent task (WebSearch); bundle does not attempt collection.
        "news": {
            "status": "AGENT_TASK",
            "reason": "agent runs indian-market-news-analyst via WebSearch; bundle does not collect",
        },
    }


def _resolve_dated_or_latest(reports: Path, dated_name: str, latest_prefix: str) -> Path | None:
    """Return ``reports/dated_name`` if it exists, else most recent ``latest_prefix*.json``."""
    dated = reports / dated_name
    if dated.exists():
        return dated
    return latest_match(reports, latest_prefix)


def _collect_sector_rotation(reports: Path, today: str, args) -> dict:
    if args.skip_sector:
        return {"status": "SKIPPED", "reason": "--skip-sector flag"}
    cmd = [
        sys.executable,
        str(SKILLS / "indian-sector-analyst" / "scripts" / "analyze_sector_rotation.py"),
        "--json", "--save",
        "--output-dir", str(reports) + os.sep,
    ]
    run = run_subskill("sector_rotation", cmd, timeout=180)
    json_path = _resolve_dated_or_latest(reports, f"sector_rotation_{today}.json", "sector_rotation_")
    data = load_json_safe(json_path) if json_path and json_path.exists() else None
    return _wrap_with_path(run, json_path=json_path if json_path and json_path.exists() else None, data=data)


def _collect_macro_regime(reports: Path, today: str, args) -> dict:
    if args.skip_macro:
        return {"status": "SKIPPED", "reason": "--skip-macro flag"}
    cmd = [
        sys.executable,
        str(SKILLS / "indian-macro-regime-detector" / "scripts" / "macro_regime_detector.py"),
        "--output-dir", str(reports),
        "--json",
    ]
    run = run_subskill("macro_regime", cmd, timeout=240)
    json_path = _resolve_dated_or_latest(reports, f"macro_regime_{today}.json", "macro_regime_")
    data = load_json_safe(json_path) if json_path and json_path.exists() else None
    return _wrap_with_path(run, json_path=json_path if json_path and json_path.exists() else None, data=data)


def _collect_top_detector(reports: Path, args) -> dict:
    if args.skip_top:
        return {"status": "SKIPPED", "reason": "--skip-top flag"}
    cmd = [
        sys.executable,
        str(SKILLS / "indian-market-top-detector" / "scripts" / "market_top_detector.py"),
        "--output-dir", str(reports),
    ]
    run = run_subskill("top_detector", cmd, timeout=240)
    json_path = latest_match(reports, "indian_market_top_detector_")
    data = load_json_safe(json_path) if json_path else None
    return _wrap_with_path(run, json_path=json_path, data=data)


def _collect_ftd(reports: Path, args) -> dict:
    if args.skip_ftd:
        return {"status": "SKIPPED", "reason": "--skip-ftd flag"}
    cmd = [
        sys.executable,
        str(SKILLS / "indian-ftd-detector" / "scripts" / "ftd_detector.py"),
        "--output-dir", str(reports),
    ]
    run = run_subskill("ftd_detector", cmd, timeout=180)
    json_path = latest_match(reports, "ftd_detector_")
    data = load_json_safe(json_path) if json_path else None
    return _wrap_with_path(run, json_path=json_path, data=data)


def collect_phase2(reports: Path, today: str, args) -> dict:
    """Phase 2: sector rotation, macro regime, market top detector, FTD."""
    return {
        "sector_rotation": _collect_sector_rotation(reports, today, args),
        "macro_regime": _collect_macro_regime(reports, today, args),
        "top_detector": _collect_top_detector(reports, args),
        "ftd_detector": _collect_ftd(reports, args),
    }


def collect_phase3(reports: Path, phase1: dict, phase2: dict, args) -> dict:
    """Phase 3: exposure coach (consumes Phase 1+2 JSON paths)."""
    if args.skip_exposure:
        return {"exposure_coach": {"status": "SKIPPED", "reason": "--skip-exposure flag"}}

    breadth_path = phase1.get("breadth", {}).get("json_path")
    sector_path = phase2.get("sector_rotation", {}).get("json_path")
    top_path = phase2.get("top_detector", {}).get("json_path")
    ftd_path = phase2.get("ftd_detector", {}).get("json_path")

    cmd = [
        sys.executable,
        str(SKILLS / "indian-exposure-coach" / "scripts" / "calculate_exposure.py"),
        "--output-dir", str(reports),
    ]
    if breadth_path:
        cmd += ["--breadth", breadth_path]
    if sector_path:
        cmd += ["--sector", sector_path]
    if top_path:
        cmd += ["--top-risk", top_path]
    if ftd_path:
        cmd += ["--ftd", ftd_path]

    run = run_subskill("exposure_coach", cmd, timeout=60)
    json_path = latest_match(reports, "exposure_posture_")
    data = load_json_safe(json_path) if json_path else None
    return {
        "exposure_coach": {
            **run,
            "json_path": str(json_path) if json_path else None,
            "data": data,
        }
    }


def extract_history(reports: Path, history_runs: int, today: str) -> dict:
    """Read up to N prior morning_scan_bundle JSONs to power the regime tracker.

    For each prior bundle we extract a compact row: date, ceiling,
    recommendation, cycle phase, top-detector composite, defensive sub-score,
    sector composite — exactly the fields the rolling tracker table needs.
    """
    bundles = sorted(
        reports.glob("morning_scan_bundle_*.json"),
        key=lambda p: p.name,
        reverse=True,
    )
    rows: list[dict] = []
    for path in bundles:
        # Skip today's bundle (we're building it; if running again same day,
        # the history should still reflect prior days only).
        if today in path.name:
            continue
        b = load_json_safe(path)
        if not isinstance(b, dict):
            continue
        rows.append(_row_from_bundle(b))
        if len(rows) >= history_runs:
            break
    # Oldest-first for display
    rows.reverse()
    return {"last_runs": rows, "count": len(rows)}


def _safe_get(obj, *path, default=None):
    """Walk a nested dict path; return default on any miss / non-dict node."""
    cur = obj
    for key in path:
        if not isinstance(cur, dict):
            return default
        cur = cur.get(key)
        if cur is None:
            return default
    return cur


def _cycle_label(sector_data: dict | None) -> str | None:
    cycle = _safe_get(sector_data, "cycle_phase") or _safe_get(sector_data, "market_cycle")
    if isinstance(cycle, dict):
        return f"{cycle.get('phase', '?')} ({cycle.get('confidence', '?')})"
    return str(cycle) if cycle else None


def _sector_composite(sector_data: dict | None) -> float | int | None:
    if not isinstance(sector_data, dict):
        return None
    return (
        sector_data.get("composite_score")
        or _safe_get(sector_data, "scores", "composite")
        or sector_data.get("risk_regime_score")
    )


def _row_from_bundle(b: dict) -> dict:
    """Compact row used by the rolling regime tracker table."""
    sec = _safe_get(b, "phase2", "sector_rotation", "data")
    top = _safe_get(b, "phase2", "top_detector", "data") or {}
    p3 = _safe_get(b, "phase3", "exposure_coach", "data") or {}

    return {
        "date": b.get("date"),
        "ceiling": p3.get("exposure_ceiling_pct"),
        "recommendation": p3.get("recommendation"),
        "bias": p3.get("bias"),
        "participation": p3.get("participation"),
        "cycle": _cycle_label(sec),
        "top_detector": _safe_get(top, "scorer", "composite_score"),
        "defensive_sub": _safe_get(top, "components", "defensive_rotation", "score"),
        "sector_composite": _sector_composite(sec),
    }


def build_bundle(args) -> Path:
    reports = Path(args.output_dir).resolve()
    reports.mkdir(parents=True, exist_ok=True)

    today = today_iso()
    started = ist_now().isoformat()

    print(f"[build_morning_bundle] starting at {started} (IST)", file=sys.stderr)
    print(f"[build_morning_bundle] reports dir: {reports}", file=sys.stderr)

    phase1 = collect_phase1(reports, today, args)
    phase2 = collect_phase2(reports, today, args)
    phase3 = collect_phase3(reports, phase1, phase2, args)
    history = extract_history(reports, args.history_runs, today)

    finished = ist_now().isoformat()
    bundle = {
        "schema_version": "1.0",
        "kind": "daily-morning-scan-bundle",
        "date": today,
        "started_at": started,
        "finished_at": finished,
        "elapsed_seconds": (
            datetime.fromisoformat(finished) - datetime.fromisoformat(started)
        ).total_seconds(),
        "phase1": phase1,
        "phase2": phase2,
        "phase3": phase3,
        "history": history,
        "summary": _summarize(phase1, phase2, phase3, history),
    }

    out_path = reports / f"morning_scan_bundle_{today}.json"
    out_path.write_text(json.dumps(bundle, indent=2, default=str), encoding="utf-8")
    print(f"[build_morning_bundle] wrote {out_path}", file=sys.stderr)
    return out_path


def _summarize(phase1: dict, phase2: dict, phase3: dict, history: dict) -> dict:
    """Top-level snapshot the agent reads first to decide what's healthy."""
    statuses = {}
    for phase, items in (("phase1", phase1), ("phase2", phase2), ("phase3", phase3)):
        for k, v in items.items():
            statuses[f"{phase}.{k}"] = v.get("status", "UNKNOWN") if isinstance(v, dict) else "UNKNOWN"

    p3 = (phase3.get("exposure_coach") or {}).get("data") or {}
    return {
        "exposure_ceiling_pct": p3.get("exposure_ceiling_pct"),
        "recommendation": p3.get("recommendation"),
        "bias": p3.get("bias"),
        "participation": p3.get("participation"),
        "confidence": p3.get("confidence"),
        "history_rows": history.get("count", 0),
        "subskill_status": statuses,
        "failures": [k for k, v in statuses.items() if v == "FAILED"],
        "skipped": [k for k, v in statuses.items() if v == "SKIPPED"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build the daily morning scan bundle (Phase 1+2+3 outputs in one JSON).",
    )
    parser.add_argument("--output-dir", default=str(DEFAULT_REPORTS), help="Reports directory (default: %(default)s)")
    parser.add_argument("--history-runs", type=int, default=5, help="Prior bundles to include in regime tracker (default: 5)")
    parser.add_argument("--skip-economic", action="store_true", help="Skip economic calendar (FMP)")
    parser.add_argument("--skip-earnings", action="store_true", help="Skip earnings calendar")
    parser.add_argument("--skip-environment", action="store_true", help="Skip indian-market-environment")
    parser.add_argument("--skip-sector", action="store_true", help="Skip indian-sector-analyst")
    parser.add_argument("--skip-macro", action="store_true", help="Skip indian-macro-regime-detector")
    parser.add_argument("--skip-top", action="store_true", help="Skip indian-market-top-detector")
    parser.add_argument("--skip-ftd", action="store_true", help="Skip indian-ftd-detector")
    parser.add_argument("--skip-exposure", action="store_true", help="Skip indian-exposure-coach")
    parser.add_argument("--skip-gift", action="store_true", help="Pass --skip-gift to market-environment")
    args = parser.parse_args()

    try:
        out_path = build_bundle(args)
    except Exception:
        traceback.print_exc()
        return 1

    print(str(out_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
