"""Moving average helpers. Series are lists of floats in chronological order (oldest first)."""


def calc_sma(data: list[float], period: int) -> list[float]:
    if period <= 0 or len(data) < period:
        return []
    out: list[float] = []
    for i in range(period - 1, len(data)):
        window = data[i - period + 1 : i + 1]
        out.append(sum(window) / period)
    return out


def calc_ema(data: list[float], period: int) -> list[float]:
    if period <= 0 or len(data) < period:
        return []
    k = 2.0 / (period + 1)
    out: list[float] = []
    sma_seed = sum(data[:period]) / period
    out.append(sma_seed)
    for price in data[period:]:
        prev = out[-1]
        out.append(price * k + prev * (1.0 - k))
    return out
