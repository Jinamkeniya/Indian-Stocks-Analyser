# Entry, stop, target, and expiry — PEAD weekly (NSE)

## Levels (INR)

Assume the **first red weekly candle** after the earnings week is identified (`first_red`).

| Level | Rule |
|--------|------|
| **Entry** | **High** of the first red week (breakout trigger: sustained trade / close above this level in live trading — the screener flags when **last daily close** is above this high). |
| **Stop** | **Low** of the same first red week. |
| **Target** | **Entry + 2 × (Entry − Stop)** — i.e. **2R** reward if R = entry − stop per share. |

**Reward:risk** in this template is **2:1** by construction when the target formula is used.

## Stage transitions

1. **MONITORING** — Within 5 weeks from earnings week; no red post-earnings week yet.
2. **SIGNAL_READY** — Red week exists; price still **at or below** red week high.
3. **BREAKOUT** — Price **above** red week high (per latest daily close in the screener).
4. **EXPIRED** — **More than 5 weeks** since the Monday of the earnings week — stop tracking this PEAD instance in the default model.

## Expiry (5 weeks)

The five-week cutoff is a **discipline parameter**: PEAD edges decay and new information dominates. If a name is **EXPIRED**, either drop the setup or re-run from a new catalyst with a fresh `earnings_date`.

## Liquidity (pre-trade)

Before committing capital, the screener enforces minimum **ADV (INR)**, **average volume** (shares), and **price**:

- Average daily value (≈ average of close × volume) ≥ **₹10 Cr**
- Average volume ≥ **2,00,000** shares
- Price ≥ **₹100**

Names failing these are **filtered out** of ranked output (see CLI).

## Position sizing (indian-position-sizer)

1. Use **stop** = red week **low**; **risk per share** = **entry − stop** (at the reference entry level).
2. Pass that risk and portfolio parameters into **indian-position-sizer** to obtain share count and INR notional.
3. If actual fill is above the theoretical entry (slippage), recompute effective R or reduce size.

## Operational notes

- **Intraday** traders may use the same levels on daily or 75m charts; this skill’s **canonical** timeframe is **weekly** aggregation.
- **Gap through** the stop on the open: treat as **stopped** for risk accounting unless your playbook explicitly handles gap risk (separate buffer).
- **Multiple red weeks** before breakout: this model uses only the **first** red week for levels; revisiting the pattern is a deliberate extension.

## Disclaimer

Rules describe the **screener’s mechanical mapping** from OHLCV to levels. They are not personalized investment advice. Apply compliance, tax, and broker constraints independently.
