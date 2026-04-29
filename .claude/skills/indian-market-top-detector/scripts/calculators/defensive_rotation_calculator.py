"""Defensive vs offensive Nifty sectoral relative strength (10/20/40 sessions)."""

from __future__ import annotations

DEFENSIVE = ("NIFTY FMCG", "NIFTY PHARMA", "NIFTY HEALTHCARE")
OFFENSIVE = ("NIFTY BANK", "NIFTY IT", "NIFTY AUTO")
HORIZONS = (10, 20, 40)


def _chrono(records: list[dict]) -> list[dict]:
    return sorted(records or [], key=lambda r: r["date"])


def _return_over_sessions(ch: list[dict], sessions: int) -> float | None:
    if len(ch) < sessions + 1:
        return None
    old = ch[-(sessions + 1)]["close"]
    new = ch[-1]["close"]
    if not old:
        return None
    return (new - old) / old * 100.0


def _avg_returns(client_histories: dict[str, list[dict]], symbols: tuple[str, ...]) -> dict[int, float | None]:
    out: dict[int, float | None] = {}
    for h in HORIZONS:
        vals = []
        for sym in symbols:
            ch = _chrono(client_histories.get(sym) or [])
            r = _return_over_sessions(ch, h)
            if r is not None:
                vals.append(r)
        out[h] = sum(vals) / len(vals) if vals else None
    return out


def analyze_defensive_rotation(client_histories: dict[str, list[dict]]) -> dict:
    """
    Higher score when defensive sectors outperform offensive over 10/20/40d
    (classic late-cycle rotation).
    """
    def_avg = _avg_returns(client_histories, DEFENSIVE)
    off_avg = _avg_returns(client_histories, OFFENSIVE)

    weights = [0.5, 0.3, 0.2]
    num = 0.0
    den = 0.0
    for i, h in enumerate(HORIZONS):
        d, o = def_avg.get(h), off_avg.get(h)
        if d is not None and o is not None:
            w = weights[i]
            num += (d - o) * w
            den += w

    if den <= 0:
        return {
            "defensive_avg_returns": def_avg,
            "offensive_avg_returns": off_avg,
            "weighted_spread_pct": None,
            "score": 15.0,
            "note": "insufficient_history",
        }

    weighted_spread = num / den
    # spread > 0 => defensives leading
    if weighted_spread >= 3.0:
        score = 90.0
    elif weighted_spread >= 1.5:
        score = 70.0
    elif weighted_spread >= 0.5:
        score = 50.0
    elif weighted_spread >= 0:
        score = 35.0
    elif weighted_spread >= -1.5:
        score = 20.0
    else:
        score = 10.0

    return {
        "defensive_symbols": list(DEFENSIVE),
        "offensive_symbols": list(OFFENSIVE),
        "defensive_avg_returns_pct": {k: round(v, 2) if v is not None else None for k, v in def_avg.items()},
        "offensive_avg_returns_pct": {k: round(v, 2) if v is not None else None for k, v in off_avg.items()},
        "weighted_spread_pct": round(weighted_spread, 2),
        "score": round(min(100.0, score), 1),
    }
