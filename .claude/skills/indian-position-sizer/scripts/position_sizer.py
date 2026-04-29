"""Position sizer for Indian stock trades (NSE/BSE).

Calculates risk-based position sizes using Fixed Fractional, ATR-based,
or Kelly Criterion methods. All values in INR.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from datetime import datetime


@dataclass
class SizingParameters:
    account_size: float
    entry_price: float | None = None
    stop_price: float | None = None
    risk_pct: float | None = None
    atr: float | None = None
    atr_multiplier: float = 2.0
    win_rate: float | None = None
    avg_win: float | None = None
    avg_loss: float | None = None
    max_position_pct: float | None = None
    max_sector_pct: float | None = None
    sector: str | None = None
    current_sector_exposure: float = 0.0
    lot_size: int | None = None


def validate_parameters(params: SizingParameters) -> None:
    if params.account_size <= 0:
        raise ValueError("account_size must be positive")
    if params.entry_price is not None and params.entry_price <= 0:
        raise ValueError("entry_price must be positive")
    if params.stop_price is not None and params.entry_price is not None:
        if params.stop_price >= params.entry_price:
            raise ValueError("stop_price must be below entry_price for long trades")
    if params.risk_pct is not None and params.risk_pct <= 0:
        raise ValueError("risk_pct must be positive")
    if params.atr is not None and params.atr <= 0:
        raise ValueError("atr must be positive")
    if params.win_rate is not None:
        if params.win_rate <= 0 or params.win_rate > 1.0:
            raise ValueError("win_rate must be between 0 (exclusive) and 1.0 (inclusive)")
    if params.avg_win is not None and params.avg_win <= 0:
        raise ValueError("avg_win must be positive")
    if params.avg_loss is not None and params.avg_loss <= 0:
        raise ValueError("avg_loss must be positive")


def calculate_fixed_fractional(params: SizingParameters) -> dict:
    risk_per_share = params.entry_price - params.stop_price
    inr_risk = params.account_size * params.risk_pct / 100
    shares = int(inr_risk / risk_per_share)
    return {
        "method": "fixed_fractional",
        "shares": shares,
        "risk_per_share": round(risk_per_share, 2),
        "inr_risk": round(inr_risk, 2),
        "stop_price": params.stop_price,
    }


def calculate_atr_based(params: SizingParameters) -> dict:
    stop_distance = params.atr * params.atr_multiplier
    stop_price = round(params.entry_price - stop_distance, 2)
    risk_per_share = stop_distance
    inr_risk = params.account_size * params.risk_pct / 100
    shares = int(inr_risk / risk_per_share)
    return {
        "method": "atr_based",
        "shares": shares,
        "risk_per_share": round(risk_per_share, 2),
        "inr_risk": round(inr_risk, 2),
        "stop_price": stop_price,
        "atr": params.atr,
        "atr_multiplier": params.atr_multiplier,
    }


def calculate_kelly(params: SizingParameters) -> dict:
    w = params.win_rate
    r = params.avg_win / params.avg_loss
    kelly_pct = w - (1 - w) / r
    kelly_pct = max(0.0, kelly_pct) * 100
    half_kelly_pct = kelly_pct / 2
    return {
        "method": "kelly",
        "kelly_pct": round(kelly_pct, 2),
        "half_kelly_pct": round(half_kelly_pct, 2),
    }


def apply_constraints(shares: int, params: SizingParameters) -> tuple[int, list[dict], str | None]:
    constraints: list[dict] = []
    candidates = [shares]
    binding: str | None = None

    if params.max_position_pct is not None and params.entry_price:
        max_by_pos = int(params.account_size * params.max_position_pct / 100 / params.entry_price)
        constraints.append({
            "type": "max_position_pct",
            "limit": params.max_position_pct,
            "max_shares": max_by_pos,
            "binding": False,
        })
        candidates.append(max_by_pos)

    if params.max_sector_pct is not None and params.entry_price:
        remaining_pct = params.max_sector_pct - params.current_sector_exposure
        remaining_inr = remaining_pct / 100 * params.account_size
        max_by_sector = max(0, int(remaining_inr / params.entry_price))
        constraints.append({
            "type": "max_sector_pct",
            "limit": params.max_sector_pct,
            "current": params.current_sector_exposure,
            "max_shares": max_by_sector,
            "binding": False,
        })
        candidates.append(max_by_sector)

    final = max(0, min(candidates))

    for c in constraints:
        if c["max_shares"] == final and final < shares:
            c["binding"] = True
            binding = c["type"]

    # Lot size adjustment for F&O
    if params.lot_size and params.lot_size > 1 and final > 0:
        final = (final // params.lot_size) * params.lot_size

    return final, constraints, binding


def calculate_position(params: SizingParameters) -> dict:
    validate_parameters(params)

    is_kelly_mode = params.win_rate is not None
    has_entry = params.entry_price is not None

    result: dict = {"schema_version": "1.0", "currency": "INR", "parameters": {}}

    if is_kelly_mode and not has_entry:
        kelly = calculate_kelly(params)
        result["mode"] = "budget"
        result["parameters"] = {
            "win_rate": params.win_rate,
            "avg_win": params.avg_win,
            "avg_loss": params.avg_loss,
            "account_size": params.account_size,
        }
        result["calculations"] = {"kelly": kelly, "fixed_fractional": None, "atr_based": None}
        budget = params.account_size * kelly["half_kelly_pct"] / 100
        result["recommended_risk_budget"] = round(budget, 2)
        result["recommended_risk_budget_pct"] = kelly["half_kelly_pct"]
        result["note"] = "To calculate shares, re-run with --entry and --stop"
        return result

    result["mode"] = "shares"
    result["parameters"] = {"entry_price": params.entry_price, "account_size": params.account_size}

    calculations: dict = {"fixed_fractional": None, "atr_based": None, "kelly": None}
    risk_shares = 0

    if is_kelly_mode:
        kelly = calculate_kelly(params)
        calculations["kelly"] = kelly
        budget = params.account_size * kelly["half_kelly_pct"] / 100
        if params.stop_price:
            risk_per_share = params.entry_price - params.stop_price
            risk_shares = int(budget / risk_per_share)
            result["parameters"]["stop_price"] = params.stop_price
        else:
            risk_shares = int(budget / params.entry_price)
    elif params.atr is not None:
        atr_result = calculate_atr_based(params)
        calculations["atr_based"] = atr_result
        risk_shares = atr_result["shares"]
        result["parameters"]["stop_price"] = atr_result["stop_price"]
        result["parameters"]["risk_pct"] = params.risk_pct
    else:
        ff_result = calculate_fixed_fractional(params)
        calculations["fixed_fractional"] = ff_result
        risk_shares = ff_result["shares"]
        result["parameters"]["stop_price"] = params.stop_price
        result["parameters"]["risk_pct"] = params.risk_pct

    result["calculations"] = calculations

    final_shares, constraints, binding = apply_constraints(risk_shares, params)
    result["constraints_applied"] = constraints
    result["final_recommended_shares"] = final_shares
    result["final_position_value"] = round(final_shares * params.entry_price, 2)

    if params.stop_price:
        risk_per_share = params.entry_price - params.stop_price
        result["final_risk_inr"] = round(final_shares * risk_per_share, 2)
        result["final_risk_pct"] = round(
            final_shares * risk_per_share / params.account_size * 100, 2
        )
    elif params.atr:
        risk_per_share = params.atr * params.atr_multiplier
        result["final_risk_inr"] = round(final_shares * risk_per_share, 2)
        result["final_risk_pct"] = round(
            final_shares * risk_per_share / params.account_size * 100, 2
        )
    else:
        result["final_risk_inr"] = None
        result["final_risk_pct"] = None
        result["risk_note"] = "Stop-loss not defined. Specify --stop to calculate risk."

    result["binding_constraint"] = binding
    if params.lot_size:
        result["lot_size"] = params.lot_size

    return result


def _fmt_inr(value: float) -> str:
    """Format INR with Indian comma notation (lakhs/crores)."""
    if value >= 1_00_00_000:
        return f"₹{value / 1_00_00_000:.2f} Cr"
    elif value >= 1_00_000:
        return f"₹{value / 1_00_000:.2f} L"
    else:
        return f"₹{value:,.2f}"


def generate_markdown_report(result: dict) -> str:
    lines = [
        "# Position Sizing Report (INR)",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S IST')}",
        f"**Mode:** {result['mode']}",
        "",
        "## Parameters",
    ]
    for k, v in result.get("parameters", {}).items():
        display_v = _fmt_inr(v) if isinstance(v, (int, float)) and k in ("account_size", "entry_price", "stop_price") else v
        lines.append(f"- **{k}:** {display_v}")
    lines.append("")

    if result["mode"] == "budget":
        kelly = result["calculations"]["kelly"]
        lines.append("## Kelly Criterion")
        lines.append(f"- Full Kelly: {kelly['kelly_pct']}%")
        lines.append(f"- Half Kelly (recommended): {kelly['half_kelly_pct']}%")
        lines.append(f"- **Recommended Risk Budget:** {_fmt_inr(result['recommended_risk_budget'])}")
        lines.append(f"  ({result['recommended_risk_budget_pct']}% of account)")
        lines.append("")
        lines.append(f"*{result['note']}*")
    else:
        lines.append("## Calculations")
        for method, calc in result.get("calculations", {}).items():
            if calc:
                lines.append(f"### {method.replace('_', ' ').title()}")
                for k, v in calc.items():
                    if k != "method":
                        lines.append(f"- {k}: {v}")
                lines.append("")

        if result.get("constraints_applied"):
            lines.append("## Constraints")
            for c in result["constraints_applied"]:
                binding_label = " **[BINDING]**" if c.get("binding") else ""
                lines.append(f"- {c['type']}: limit={c['limit']}%, max_shares={c['max_shares']}{binding_label}")
            lines.append("")

        lines.append("## Final Recommendation")
        lines.append(f"- **Shares:** {result['final_recommended_shares']}")
        lines.append(f"- **Position Value:** {_fmt_inr(result['final_position_value'])}")
        if result.get("final_risk_inr") is not None:
            lines.append(f"- **Risk:** {_fmt_inr(result['final_risk_inr'])} ({result['final_risk_pct']}%)")
        if result.get("risk_note"):
            lines.append(f"- **Note:** {result['risk_note']}")
        if result.get("binding_constraint"):
            lines.append(f"- **Binding Constraint:** {result['binding_constraint']}")
        if result.get("lot_size"):
            lines.append(f"- **F&O Lot Size:** {result['lot_size']} (shares rounded to lot)")

    return "\n".join(lines) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Calculate risk-based position sizes for Indian stock trades (INR)")
    parser.add_argument("--account-size", type=float, required=True, help="Total account value in INR")
    parser.add_argument("--entry", type=float, help="Entry price per share (INR)")
    parser.add_argument("--stop", type=float, help="Stop-loss price per share (INR)")
    parser.add_argument("--risk-pct", type=float, help="Risk percentage per trade (e.g. 1.0 for 1%%)")
    parser.add_argument("--atr", type=float, help="Average True Range value")
    parser.add_argument("--atr-multiplier", type=float, default=2.0, help="ATR multiplier for stop distance")
    parser.add_argument("--win-rate", type=float, help="Historical win rate (0-1) for Kelly")
    parser.add_argument("--avg-win", type=float, help="Average win amount for Kelly")
    parser.add_argument("--avg-loss", type=float, help="Average loss amount for Kelly")
    parser.add_argument("--max-position-pct", type=float, help="Max single position as %% of account")
    parser.add_argument("--max-sector-pct", type=float, help="Max sector exposure as %% of account")
    parser.add_argument("--sector", type=str, help="Sector name for concentration check")
    parser.add_argument("--current-sector-exposure", type=float, default=0.0, help="Current sector exposure %%")
    parser.add_argument("--lot-size", type=int, help="F&O lot size (shares rounded to multiples)")
    parser.add_argument("--output-dir", type=str, default="reports/", help="Output directory")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.risk_pct is not None and args.win_rate is not None:
        parser.error("Use either risk-pct mode OR kelly mode, not both")
    if args.win_rate is not None:
        if args.avg_win is None or args.avg_loss is None:
            parser.error("Kelly mode requires --win-rate, --avg-win, and --avg-loss")
    elif args.risk_pct is not None:
        if args.entry is None:
            parser.error("Risk-pct mode requires --entry")
        if args.stop is None and args.atr is None:
            parser.error("Risk-pct mode requires either --stop or --atr")
    else:
        parser.error("Must specify either --risk-pct or --win-rate mode")

    params = SizingParameters(
        account_size=args.account_size,
        entry_price=args.entry,
        stop_price=args.stop,
        risk_pct=args.risk_pct,
        atr=args.atr,
        atr_multiplier=args.atr_multiplier,
        win_rate=args.win_rate,
        avg_win=args.avg_win,
        avg_loss=args.avg_loss,
        max_position_pct=args.max_position_pct,
        max_sector_pct=args.max_sector_pct,
        sector=args.sector,
        current_sector_exposure=args.current_sector_exposure,
        lot_size=args.lot_size,
    )

    try:
        result = calculate_position(params)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    os.makedirs(args.output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")

    json_path = os.path.join(args.output_dir, f"position_sizer_{timestamp}.json")
    with open(json_path, "w") as f:
        json.dump(result, f, indent=2)
    print(f"JSON report: {json_path}")

    md_report = generate_markdown_report(result)
    md_path = os.path.join(args.output_dir, f"position_sizer_{timestamp}.md")
    with open(md_path, "w") as f:
        f.write(md_report)
    print(f"Markdown report: {md_path}")

    if result["mode"] == "shares":
        print(f"\nFinal: {result['final_recommended_shares']} shares @ {_fmt_inr(params.entry_price)}")
        print(f"Position: {_fmt_inr(result['final_position_value'])}")
        if result.get("final_risk_inr") is not None:
            print(f"Risk: {_fmt_inr(result['final_risk_inr'])} ({result['final_risk_pct']}%)")
    else:
        print(f"\nRecommended risk budget: {_fmt_inr(result['recommended_risk_budget'])}")


if __name__ == "__main__":
    main()
