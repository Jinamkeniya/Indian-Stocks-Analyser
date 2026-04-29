"""O'Neil-style distribution days on Nifty 50 and Bank Nifty (dual-index, 25-session window)."""

from __future__ import annotations

WINDOW = 25
MIN_DOWN_PCT = 0.2


def _to_chrono(records: list[dict]) -> list[dict]:
    if not records:
        return []
    return sorted(records, key=lambda r: r["date"])


def _distribution_flags_for_index(records: list[dict]) -> list[bool]:
    """One bool per session (chrono order): True if that day is a distribution day."""
    ch = _to_chrono(records)
    if len(ch) < 2:
        return [False] * len(ch)
    flags = [False]
    for i in range(1, len(ch)):
        prev, curr = ch[i - 1], ch[i]
        pc, cc = prev["close"], curr["close"]
        pv, cv = prev["volume"], curr["volume"]
        down_pct = (pc - cc) / pc * 100.0 if pc else 0.0
        is_dist = down_pct >= MIN_DOWN_PCT and cv > pv and cc < pc
        flags.append(is_dist)
    return flags


def _count_in_last_window(flags: list[bool], window: int) -> int:
    tail = flags[-window:] if len(flags) >= window else flags
    return sum(1 for f in tail if f)


def _clustering_bonus(flags: list[bool], window: int) -> float:
    """Extra 0–25 if many distribution days cluster in short spans."""
    tail = flags[-window:] if len(flags) >= window else flags
    if len(tail) < 5:
        return 0.0
    best = 0
    for i in range(len(tail)):
        block = 0
        for j in range(i, min(i + 5, len(tail))):
            if tail[j]:
                block += 1
        best = max(best, block)
    return min(25.0, best * 8.0)


def analyze_distribution_days(
    nifty_records: list[dict] | None,
    bank_records: list[dict] | None,
) -> dict:
    """
    Returns dict with per-index counts, clustering bonus, combined score 0–100.
    Higher score = more distribution / topping risk.
    """
    nifty_f = _distribution_flags_for_index(nifty_records or [])
    bank_f = _distribution_flags_for_index(bank_records or [])

    n_cnt = _count_in_last_window(nifty_f, WINDOW)
    b_cnt = _count_in_last_window(bank_f, WINDOW)
    n_clust = _clustering_bonus(nifty_f, WINDOW)
    b_clust = _clustering_bonus(bank_f, WINDOW)

    # Raw count score: 4+ days often cited as elevated; cap contribution
    count_part = min(50.0, (n_cnt + b_cnt) * 6.0)
    cluster_part = min(25.0, (n_clust + b_clust) / 2.0)
    dual_bonus = 10.0 if n_cnt >= 2 and b_cnt >= 2 else 0.0
    score = min(100.0, count_part + cluster_part + dual_bonus)

    return {
        "nifty_distribution_days_25d": n_cnt,
        "bank_nifty_distribution_days_25d": b_cnt,
        "nifty_clustering_bonus": round(n_clust, 1),
        "bank_nifty_clustering_bonus": round(b_clust, 1),
        "dual_index_both_active": n_cnt >= 2 and b_cnt >= 2,
        "score": round(score, 1),
        "window_sessions": WINDOW,
        "min_down_pct": MIN_DOWN_PCT,
        "volume_rule": "higher_than_previous_session",
    }
