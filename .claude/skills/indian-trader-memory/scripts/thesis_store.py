"""Indian Trader Memory — thesis CRUD and index management.

Atomic read/write for thesis YAML files + _index.json.
Ported from the upstream US `trader-memory-core` skill; currency labels are
INR and the schema retains `pnl_dollars` as a semantic field for parity.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import tempfile
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

try:
    import yaml
except ImportError as e:
    raise SystemExit("pyyaml required: pip install pyyaml") from e

try:
    from jsonschema import Draft7Validator, FormatChecker
except ImportError as e:
    raise SystemExit("jsonschema required: pip install jsonschema") from e

logger = logging.getLogger(__name__)

IST = timezone(timedelta(hours=5, minutes=30))

_STATUS_ORDER = ["IDEA", "ENTRY_READY", "ACTIVE", "CLOSED", "INVALIDATED"]
_TERMINAL_STATUSES = {"CLOSED", "INVALIDATED"}

_TYPE_ABBR = {
    "dividend_income": "div",
    "growth_momentum": "grw",
    "mean_reversion": "rev",
    "earnings_drift": "ern",
    "pivot_breakout": "pvt",
}
_VALID_THESIS_TYPES = set(_TYPE_ABBR.keys())

INDEX_FILE = "_index.json"

_SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schemas" / "thesis.schema.json"
_SCHEMA: dict | None = None
_VALID_EXIT_REASONS = {"stop_hit", "target_hit", "time_stop", "invalidated", "manual"}

_FORMAT_CHECKER = FormatChecker()


def _parse_dt(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


@_FORMAT_CHECKER.checks("date-time", raises=ValueError)
def _check_datetime(value):
    if not isinstance(value, str):
        return True
    if " " in value:
        raise ValueError(f"date-time must use 'T' separator: {value}")
    normalized = value.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(normalized)
    except ValueError:
        raise ValueError(f"Invalid date-time: {value}")
    if dt.tzinfo is None:
        raise ValueError(f"date-time must include timezone offset: {value}")
    return True


_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@_FORMAT_CHECKER.checks("date", raises=ValueError)
def _check_date(value):
    if not isinstance(value, str):
        return True
    if not _DATE_RE.match(value):
        raise ValueError(f"date must be YYYY-MM-DD: {value}")
    date.fromisoformat(value)
    return True


def _get_schema() -> dict:
    global _SCHEMA
    if _SCHEMA is None:
        with open(_SCHEMA_PATH) as f:
            _SCHEMA = json.load(f)
    return _SCHEMA


def _ticker_to_slug(ticker: str) -> str:
    """Turn M&M → m-and-m, TATA-MOTORS → tata-motors, LTIM.BO → ltim-bo."""
    t = ticker.strip().lower()
    t = t.replace("&", "-and-")
    t = re.sub(r"[^a-z0-9]+", "-", t)
    t = t.strip("-")
    return t or "xx"


def _validate_thesis(thesis: dict) -> None:
    schema = _get_schema()
    validator = Draft7Validator(schema, format_checker=_FORMAT_CHECKER)
    errors = sorted(validator.iter_errors(thesis), key=lambda e: list(e.path))
    if errors:
        raise ValueError(f"Schema validation failed: {errors[0].message}")

    status = thesis.get("status")

    if status == "ACTIVE":
        entry = thesis.get("entry", {})
        if entry.get("actual_price") is None:
            raise ValueError("ACTIVE thesis requires entry.actual_price")
        if entry.get("actual_date") is None:
            raise ValueError("ACTIVE thesis requires entry.actual_date")

    if status == "CLOSED":
        exit_data = thesis.get("exit", {})
        if exit_data.get("actual_price") is None:
            raise ValueError("CLOSED thesis requires exit.actual_price")
        if exit_data.get("actual_date") is None:
            raise ValueError("CLOSED thesis requires exit.actual_date")
        if exit_data.get("exit_reason") not in _VALID_EXIT_REASONS:
            raise ValueError(f"Invalid exit_reason: {exit_data.get('exit_reason')}")
        entry_date = thesis.get("entry", {}).get("actual_date")
        exit_date = exit_data.get("actual_date")
        if entry_date and exit_date and _parse_dt(exit_date) < _parse_dt(entry_date):
            raise ValueError("exit.actual_date must be >= entry.actual_date")

    if status == "INVALIDATED":
        exit_data = thesis.get("exit", {})
        reason = exit_data.get("exit_reason")
        if reason is not None and reason != "invalidated":
            raise ValueError("INVALIDATED thesis must have exit_reason='invalidated'")

    history = thesis.get("status_history", [])
    for i in range(1, len(history)):
        prev_at = history[i - 1].get("at", "")
        curr_at = history[i].get("at", "")
        if prev_at and curr_at and _parse_dt(curr_at) < _parse_dt(prev_at):
            raise ValueError(
                f"status_history[{i}].at ({curr_at}) is before [{i - 1}] ({prev_at})"
            )
    if history and history[-1]["status"] != thesis["status"]:
        raise ValueError(
            f"status_history[-1].status ({history[-1]['status']}) "
            f"!= thesis.status ({thesis['status']})"
        )


def _now_iso() -> str:
    return datetime.now(IST).isoformat(timespec="seconds")


def _today_str() -> str:
    return datetime.now(IST).strftime("%Y%m%d")


def _generate_thesis_id(ticker: str, thesis_type: str, date_str: str) -> str:
    abbr = _TYPE_ABBR.get(thesis_type)
    if abbr is None:
        raise ValueError(
            f"Unknown thesis_type: {thesis_type}. One of {sorted(_VALID_THESIS_TYPES)}"
        )
    slug = _ticker_to_slug(ticker)
    salt = uuid.uuid4().hex[:8]
    hash4 = hashlib.sha256(f"{slug}_{thesis_type}_{date_str}_{salt}".encode()).hexdigest()[:4]
    return f"th_{slug}_{abbr}_{date_str}_{hash4}"


def _compute_origin_fingerprint(thesis_data: dict) -> str:
    parts = [
        thesis_data.get("ticker", ""),
        thesis_data.get("thesis_type", ""),
        thesis_data.get("thesis_statement", ""),
        thesis_data.get("_source_date", ""),
    ]
    origin = thesis_data.get("origin", {})
    parts.append(origin.get("skill", ""))
    raw = origin.get("raw_provenance", {})
    if raw:
        parts.append(json.dumps(raw, sort_keys=True, default=str))
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:16]


def _find_by_fingerprint(state_dir: Path, fingerprint: str) -> str | None:
    index = _load_index(state_dir)
    for tid, entry in index.get("theses", {}).items():
        if entry.get("origin_fingerprint") == fingerprint:
            return tid
    for yaml_path in state_dir.glob("th_*.yaml"):
        try:
            thesis = yaml.safe_load(yaml_path.read_text())
            if thesis and thesis.get("origin_fingerprint") == fingerprint:
                return thesis["thesis_id"]
        except (OSError, yaml.YAMLError, KeyError):
            continue
    return None


def _atomic_write_yaml(path: Path, data: dict) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            yaml.dump(data, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _atomic_write_json(path: Path, data: dict) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _load_index(state_dir: Path) -> dict:
    idx_path = state_dir / INDEX_FILE
    if idx_path.exists():
        with open(idx_path) as f:
            return json.load(f)
    return {"version": 1, "theses": {}}


def _save_index(state_dir: Path, index: dict) -> None:
    _atomic_write_json(state_dir / INDEX_FILE, index)


def _load_thesis(state_dir: Path, thesis_id: str) -> dict:
    path = state_dir / f"{thesis_id}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Thesis not found: {thesis_id}")
    with open(path) as f:
        return yaml.safe_load(f)


def _save_thesis(state_dir: Path, thesis: dict) -> None:
    _validate_thesis(thesis)
    path = state_dir / f"{thesis['thesis_id']}.yaml"
    _atomic_write_yaml(path, thesis)


def _default_thesis() -> dict:
    return {
        "thesis_id": None,
        "ticker": None,
        "created_at": None,
        "updated_at": None,
        "thesis_type": None,
        "setup_type": None,
        "catalyst": None,
        "status": "IDEA",
        "status_history": [],
        "thesis_statement": None,
        "mechanism_tag": None,
        "evidence": [],
        "kill_criteria": [],
        "confidence": None,
        "confidence_score": None,
        "origin_fingerprint": None,
        "entry": {"target_price": None, "conditions": [], "actual_price": None, "actual_date": None},
        "exit": {
            "stop_loss": None, "stop_loss_pct": None,
            "take_profit": None, "take_profit_rr": None,
            "time_stop_days": None,
            "actual_price": None, "actual_date": None, "exit_reason": None,
        },
        "position": None,
        "market_context": None,
        "monitoring": {
            "review_interval_days": 30,
            "next_review_date": None,
            "last_review_date": None,
            "review_status": "OK",
            "triggers_config": [],
            "alerts": [],
        },
        "origin": {"skill": None, "output_file": None, "screening_grade": None,
                   "screening_score": None, "raw_provenance": {}},
        "linked_reports": [],
        "outcome": {
            "pnl_dollars": None, "pnl_pct": None, "holding_days": None,
            "mae_pct": None, "mfe_pct": None, "mae_mfe_source": None,
            "tax_classification": None,
            "lessons_learned": None,
        },
    }


def _project_index_fields(thesis: dict) -> dict:
    created_date = thesis["created_at"][:10] if thesis["created_at"] else None
    updated_at = thesis.get("updated_at") or thesis["created_at"]
    updated_date = updated_at[:10] if updated_at else None
    return {
        "ticker": thesis["ticker"],
        "status": thesis["status"],
        "thesis_type": thesis["thesis_type"],
        "created_at": created_date,
        "updated_at": updated_date,
        "next_review_date": thesis.get("monitoring", {}).get("next_review_date"),
        "review_status": thesis.get("monitoring", {}).get("review_status", "OK"),
        "origin_fingerprint": thesis.get("origin_fingerprint"),
    }


def _update_index_entry(index: dict, thesis: dict) -> None:
    index["theses"][thesis["thesis_id"]] = _project_index_fields(thesis)


# ---------- Public API ----------

def register(state_dir: Path, thesis_data: dict) -> str:
    required = ["ticker", "thesis_type", "thesis_statement"]
    for f in required:
        if not thesis_data.get(f):
            raise ValueError(f"Missing required field: {f}")

    if thesis_data["thesis_type"] not in _VALID_THESIS_TYPES:
        raise ValueError(f"Invalid thesis_type: {thesis_data['thesis_type']}")

    origin = thesis_data.get("origin", {})
    if not origin.get("skill"):
        raise ValueError("Missing required field: origin.skill")
    if not origin.get("output_file"):
        raise ValueError("Missing required field: origin.output_file")

    state_dir.mkdir(parents=True, exist_ok=True)
    fingerprint = _compute_origin_fingerprint(thesis_data)

    thesis = _default_thesis()
    now = _now_iso()

    source_date = thesis_data.get("_source_date")
    if source_date:
        date_str = source_date.replace("-", "")
        created_at = f"{source_date}T00:00:00+05:30"
        source_base = created_at
    else:
        date_str = _today_str()
        created_at = now
        source_base = now

    thesis_id = _generate_thesis_id(thesis_data["ticker"], thesis_data["thesis_type"], date_str)

    thesis["thesis_id"] = thesis_id
    thesis["ticker"] = thesis_data["ticker"].upper()
    thesis["created_at"] = created_at
    thesis["updated_at"] = now
    thesis["thesis_type"] = thesis_data["thesis_type"]
    thesis["origin_fingerprint"] = fingerprint
    thesis["status"] = "IDEA"
    thesis["status_history"] = [
        {"status": "IDEA", "at": source_base, "reason": thesis_data.get("_register_reason", "registered")}
    ]

    for key in ("setup_type", "catalyst", "thesis_statement", "mechanism_tag",
                "evidence", "kill_criteria", "confidence", "confidence_score"):
        if key in thesis_data:
            thesis[key] = thesis_data[key]

    for nested in ("entry", "exit", "monitoring", "origin"):
        if nested in thesis_data:
            thesis[nested].update(thesis_data[nested])

    if "market_context" in thesis_data:
        thesis["market_context"] = thesis_data["market_context"]

    interval = thesis["monitoring"].get("review_interval_days", 30)
    base_dt = datetime.fromisoformat(source_base)
    next_review = (base_dt + timedelta(days=interval)).strftime("%Y-%m-%d")
    thesis["monitoring"]["next_review_date"] = next_review

    _validate_thesis(thesis)

    existing = _find_by_fingerprint(state_dir, fingerprint)
    if existing:
        logger.info("Idempotent register: %s exists for fp %s", existing, fingerprint[:8])
        return existing

    _save_thesis(state_dir, thesis)
    index = _load_index(state_dir)
    _update_index_entry(index, thesis)
    _save_index(state_dir, index)
    logger.info("Registered thesis %s for %s", thesis_id, thesis["ticker"])
    return thesis_id


def get(state_dir: Path, thesis_id: str) -> dict:
    return _load_thesis(state_dir, thesis_id)


def query(state_dir: Path, *, ticker=None, status=None, thesis_type=None,
          date_from=None, date_to=None) -> list[dict]:
    index = _load_index(state_dir)
    out = []
    for tid, entry in index.get("theses", {}).items():
        if ticker and entry.get("ticker", "").upper() != ticker.upper():
            continue
        if status and entry.get("status") != status:
            continue
        if thesis_type and entry.get("thesis_type") != thesis_type:
            continue
        created = entry.get("created_at", "")
        if date_from and created < date_from:
            continue
        if date_to and created > date_to:
            continue
        out.append({"thesis_id": tid, **entry})
    return out


def update(state_dir: Path, thesis_id: str, fields: dict) -> dict:
    thesis = _load_thesis(state_dir, thesis_id)
    now = _now_iso()
    protected = frozenset({"thesis_id", "created_at", "status", "status_history",
                           "ticker", "thesis_type", "origin_fingerprint"})
    nested = {"entry", "exit", "monitoring", "market_context", "origin", "outcome"}
    for key, value in fields.items():
        if key in protected:
            raise ValueError(f"Cannot update protected field: {key}")
        if key in nested and isinstance(value, dict) and isinstance(thesis.get(key), dict):
            thesis[key].update(value)
        else:
            thesis[key] = value
    thesis["updated_at"] = now
    _save_thesis(state_dir, thesis)
    index = _load_index(state_dir)
    _update_index_entry(index, thesis)
    _save_index(state_dir, index)
    return thesis


def transition(state_dir: Path, thesis_id: str, new_status: str, reason: str) -> dict:
    thesis = _load_thesis(state_dir, thesis_id)
    current = thesis["status"]
    if current in _TERMINAL_STATUSES:
        raise ValueError(f"Cannot transition from terminal status {current}")
    if new_status == "ACTIVE":
        raise ValueError("Use open_position() for ACTIVE (requires price/date)")
    if new_status in _TERMINAL_STATUSES:
        raise ValueError("Use close() for CLOSED or terminate() for INVALIDATED")
    try:
        if _STATUS_ORDER.index(new_status) <= _STATUS_ORDER.index(current):
            raise ValueError(f"Cannot transition backward from {current} to {new_status}")
    except ValueError:
        raise ValueError(f"Invalid status: {new_status}")

    now = _now_iso()
    thesis["status"] = new_status
    thesis["status_history"].append({"status": new_status, "at": now, "reason": reason})
    thesis["updated_at"] = now
    _save_thesis(state_dir, thesis)
    index = _load_index(state_dir)
    _update_index_entry(index, thesis)
    _save_index(state_dir, index)
    logger.info("Transitioned %s: %s → %s (%s)", thesis_id, current, new_status, reason)
    return thesis


def open_position(state_dir: Path, thesis_id: str, actual_price: float,
                  actual_date: str, reason: str = "position opened",
                  shares: int | None = None, event_date: str | None = None) -> dict:
    thesis = _load_thesis(state_dir, thesis_id)
    if thesis["status"] != "ENTRY_READY":
        raise ValueError(f"open_position() requires ENTRY_READY; got {thesis['status']}")
    now = _now_iso()
    thesis["entry"]["actual_price"] = actual_price
    thesis["entry"]["actual_date"] = actual_date
    if shares is not None:
        if thesis["position"] is None:
            thesis["position"] = {}
        thesis["position"]["shares"] = shares
    history_at = event_date or now
    thesis["status"] = "ACTIVE"
    thesis["status_history"].append({"status": "ACTIVE", "at": history_at, "reason": reason})
    thesis["updated_at"] = now
    _save_thesis(state_dir, thesis)
    index = _load_index(state_dir)
    _update_index_entry(index, thesis)
    _save_index(state_dir, index)
    logger.info("Opened position %s at ₹%.2f", thesis_id, actual_price)
    return thesis


def _classify_tax(holding_days: int | None) -> str | None:
    if holding_days is None:
        return None
    return "LTCG" if holding_days >= 365 else "STCG"


def close(state_dir: Path, thesis_id: str, exit_reason: str,
          actual_price: float, actual_date: str,
          event_date: str | None = None) -> dict:
    thesis = _load_thesis(state_dir, thesis_id)
    if thesis["status"] != "ACTIVE":
        raise ValueError(f"Can only close ACTIVE; got {thesis['status']}")
    entry_price = thesis["entry"].get("actual_price")
    entry_date = thesis["entry"].get("actual_date")
    if entry_price is None:
        raise ValueError("Cannot close: entry.actual_price not set")

    thesis["exit"]["actual_price"] = actual_price
    thesis["exit"]["actual_date"] = actual_date
    thesis["exit"]["exit_reason"] = exit_reason

    pnl_unit = actual_price - entry_price
    shares = thesis.get("position", {}).get("shares") if thesis.get("position") else None
    pnl_total = pnl_unit * shares if shares else pnl_unit
    pnl_pct = ((actual_price - entry_price) / entry_price) * 100 if entry_price else None

    holding_days = None
    if entry_date:
        try:
            holding_days = (_parse_dt(actual_date) - _parse_dt(entry_date)).days
        except (ValueError, TypeError):
            pass

    thesis["outcome"]["pnl_dollars"] = round(pnl_total, 2) if pnl_total is not None else None
    thesis["outcome"]["pnl_pct"] = round(pnl_pct, 2) if pnl_pct is not None else None
    thesis["outcome"]["holding_days"] = holding_days
    thesis["outcome"]["tax_classification"] = _classify_tax(holding_days)

    now = _now_iso()
    history_at = event_date or now
    thesis["status"] = "CLOSED"
    thesis["status_history"].append(
        {"status": "CLOSED", "at": history_at, "reason": f"closed: {exit_reason}"}
    )
    thesis["updated_at"] = now
    _save_thesis(state_dir, thesis)
    index = _load_index(state_dir)
    _update_index_entry(index, thesis)
    _save_index(state_dir, index)
    logger.info("Closed %s: %s, P&L=%.2f%%", thesis_id, exit_reason, pnl_pct or 0)
    return thesis


def terminate(state_dir: Path, thesis_id: str, terminal_status: str,
              exit_reason: str, actual_price: float | None = None,
              actual_date: str | None = None, event_date: str | None = None) -> dict:
    if terminal_status == "CLOSED":
        if actual_price is None or actual_date is None:
            raise ValueError("CLOSED requires actual_price and actual_date")
        return close(state_dir, thesis_id, exit_reason, actual_price, actual_date, event_date=event_date)
    if terminal_status != "INVALIDATED":
        raise ValueError(f"terminal_status must be CLOSED or INVALIDATED; got {terminal_status}")
    thesis = _load_thesis(state_dir, thesis_id)
    if thesis["status"] in _TERMINAL_STATUSES:
        raise ValueError(f"Already terminal: {thesis['status']}")

    now = _now_iso()
    if actual_price is not None:
        thesis["exit"]["actual_price"] = actual_price
    if actual_date is not None:
        thesis["exit"]["actual_date"] = actual_date
    thesis["exit"]["exit_reason"] = "invalidated"

    entry_price = thesis["entry"].get("actual_price")
    if entry_price and actual_price:
        pnl_pct = ((actual_price - entry_price) / entry_price) * 100
        pnl_unit = actual_price - entry_price
        shares = thesis.get("position", {}).get("shares") if thesis.get("position") else None
        pnl_total = pnl_unit * shares if shares else pnl_unit
        thesis["outcome"]["pnl_pct"] = round(pnl_pct, 2)
        thesis["outcome"]["pnl_dollars"] = round(pnl_total, 2)
        entry_date = thesis["entry"].get("actual_date")
        if entry_date and actual_date:
            try:
                days = (_parse_dt(actual_date) - _parse_dt(entry_date)).days
                thesis["outcome"]["holding_days"] = days
                thesis["outcome"]["tax_classification"] = _classify_tax(days)
            except (ValueError, TypeError):
                pass

    history_at = event_date or now
    thesis["status"] = "INVALIDATED"
    thesis["status_history"].append(
        {"status": "INVALIDATED", "at": history_at, "reason": f"invalidated: {exit_reason}"}
    )
    thesis["updated_at"] = now
    _save_thesis(state_dir, thesis)
    index = _load_index(state_dir)
    _update_index_entry(index, thesis)
    _save_index(state_dir, index)
    return thesis


def mark_reviewed(state_dir: Path, thesis_id: str, *, review_date: str,
                  outcome: str = "OK", notes: str | None = None) -> dict:
    if outcome not in {"OK", "WARN", "REVIEW"}:
        raise ValueError(f"Invalid outcome: {outcome}")
    thesis = _load_thesis(state_dir, thesis_id)
    if thesis["status"] in _TERMINAL_STATUSES:
        raise ValueError(f"Cannot review terminal thesis ({thesis['status']})")
    interval = thesis["monitoring"].get("review_interval_days", 30)
    review_dt = datetime.fromisoformat(f"{review_date}T00:00:00+05:30")
    next_review = (review_dt + timedelta(days=interval)).strftime("%Y-%m-%d")
    thesis["monitoring"]["last_review_date"] = review_date
    thesis["monitoring"]["next_review_date"] = next_review
    thesis["monitoring"]["review_status"] = outcome
    if notes:
        thesis["monitoring"]["alerts"].append(f"[{review_date}] {outcome}: {notes}")
    thesis["updated_at"] = _now_iso()
    _save_thesis(state_dir, thesis)
    index = _load_index(state_dir)
    _update_index_entry(index, thesis)
    _save_index(state_dir, index)
    return thesis


def attach_position(state_dir: Path, thesis_id: str, position_report_path: str) -> dict:
    """Attach indian-position-sizer JSON to thesis.

    Accepts position-sizer JSON from scripts/position_sizer.py. Reads out
    recommended shares and risk values; labels all amounts as INR.
    """
    report_path = Path(position_report_path)
    if not report_path.exists():
        raise FileNotFoundError(f"Position report not found: {position_report_path}")
    with open(report_path) as f:
        report = json.load(f)

    thesis = _load_thesis(state_dir, thesis_id)
    shares = (report.get("final_recommended_shares")
              or report.get("shares")
              or report.get("recommended_shares"))
    position_value = (report.get("final_position_value")
                      or report.get("position_value_inr")
                      or (shares * (report.get("parameters", {}).get("entry_price", 0)) if shares else None))
    risk_inr = (report.get("final_risk_dollars")  # US label
                or report.get("risk_inr")
                or report.get("risk_amount"))
    risk_pct = (report.get("final_risk_pct")
                or report.get("risk_pct_of_account"))

    sizing_method = report.get("sizing_method")
    if sizing_method is None:
        calcs = report.get("calculations", {})
        for method_key in ("fixed_fractional", "atr_based", "kelly"):
            if calcs.get(method_key) is not None:
                sizing_method = calcs[method_key].get("method", method_key)
                break

    thesis["position"] = {
        "shares": shares,
        "position_value": position_value,
        "risk_dollars": risk_inr,
        "risk_pct_of_account": risk_pct,
        "sizing_method": sizing_method,
        "raw_source": {
            "skill": "indian-position-sizer",
            "file": str(position_report_path),
            "fields": {
                "shares": shares,
                "position_value_inr": position_value,
                "risk_inr": risk_inr,
            },
        },
    }
    thesis["updated_at"] = _now_iso()
    _save_thesis(state_dir, thesis)
    index = _load_index(state_dir)
    _update_index_entry(index, thesis)
    _save_index(state_dir, index)
    return thesis


def link_report(state_dir: Path, thesis_id: str, skill: str, file: str, date_str: str) -> dict:
    thesis = _load_thesis(state_dir, thesis_id)
    thesis["linked_reports"].append({"skill": skill, "file": file, "date": date_str})
    thesis["updated_at"] = _now_iso()
    _save_thesis(state_dir, thesis)
    index = _load_index(state_dir)
    _update_index_entry(index, thesis)
    _save_index(state_dir, index)
    return thesis


def list_active(state_dir: Path) -> list[dict]:
    return query(state_dir, status="ACTIVE")


def list_review_due(state_dir: Path, as_of: str) -> list[dict]:
    as_of_date = date.fromisoformat(as_of)
    index = _load_index(state_dir)
    results = []
    for tid, entry in index.get("theses", {}).items():
        if entry.get("status") in _TERMINAL_STATUSES:
            continue
        nrd = entry.get("next_review_date")
        if nrd:
            try:
                if date.fromisoformat(nrd) <= as_of_date:
                    results.append({"thesis_id": tid, **entry})
            except ValueError:
                logger.warning("Bad next_review_date for %s: %s", tid, nrd)
    return results


def rebuild_index(state_dir: Path) -> dict:
    index = {"version": 1, "theses": {}}
    for yaml_path in sorted(state_dir.glob("th_*.yaml")):
        try:
            thesis = yaml.safe_load(yaml_path.read_text())
            if thesis and "thesis_id" in thesis:
                _validate_thesis(thesis)
                _update_index_entry(index, thesis)
        except Exception as e:
            logger.warning("Skipping invalid %s: %s", yaml_path.name, e)
    _save_index(state_dir, index)
    return index


# ---------- CLI ----------

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Indian Trader Memory — thesis store CLI")
    parser.add_argument("--state-dir", default="state/theses", help="Thesis state dir")
    sub = parser.add_subparsers(dest="command")

    p_list = sub.add_parser("list", help="List theses")
    p_list.add_argument("--ticker")
    p_list.add_argument("--status")
    p_list.add_argument("--type", dest="thesis_type")
    p_list.add_argument("--date-from")
    p_list.add_argument("--date-to")

    p_get = sub.add_parser("get", help="Get thesis by ID")
    p_get.add_argument("thesis_id")

    p_rev = sub.add_parser("review-due", help="Theses due for review")
    p_rev.add_argument("--as-of", default=datetime.now(IST).strftime("%Y-%m-%d"))

    sub.add_parser("rebuild-index", help="Rebuild _index.json")

    p_mr = sub.add_parser("mark-reviewed")
    p_mr.add_argument("thesis_id")
    p_mr.add_argument("--review-date", default=datetime.now(IST).strftime("%Y-%m-%d"))
    p_mr.add_argument("--outcome", default="OK", choices=["OK", "WARN", "REVIEW"])
    p_mr.add_argument("--notes", default=None)

    args = parser.parse_args()
    state_dir = Path(args.state_dir).expanduser().resolve()
    state_dir.mkdir(parents=True, exist_ok=True)

    if args.command == "list":
        print(json.dumps(query(state_dir, ticker=args.ticker, status=args.status,
                               thesis_type=args.thesis_type,
                               date_from=args.date_from, date_to=args.date_to), indent=2))
    elif args.command == "get":
        print(yaml.dump(get(state_dir, args.thesis_id), default_flow_style=False, sort_keys=False))
    elif args.command == "review-due":
        print(json.dumps(list_review_due(state_dir, args.as_of), indent=2))
    elif args.command == "rebuild-index":
        idx = rebuild_index(state_dir)
        print(f"Rebuilt: {len(idx['theses'])} theses")
    elif args.command == "mark-reviewed":
        t = mark_reviewed(state_dir, args.thesis_id,
                          review_date=args.review_date, outcome=args.outcome, notes=args.notes)
        print(f"Reviewed {args.thesis_id}: {args.outcome}, next {t['monitoring']['next_review_date']}")
    else:
        parser.print_help()
