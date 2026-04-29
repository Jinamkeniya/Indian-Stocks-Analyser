# Position Evaluation Framework

For each top holding, produce a HOLD / ADD / TRIM / SELL recommendation using a weighted signal from valuation, technicals, thesis integrity, and position sizing.

## Decision Matrix (simplified)

| Signal | HOLD | ADD | TRIM | SELL |
|--------|------|-----|------|------|
| Trend | Uptrend / Sideways | Uptrend (strong) | Uptrend (overextended) | Downtrend (confirmed) |
| Weight | 2-12% | < 3% in uptrend | > 12% | Any weight w/ broken thesis |
| Unrealized P&L | Mixed | Any (especially small losses to average down only if thesis intact) | > +50% with tech weakness | < −20% with confirmed downtrend |
| MA50 position | Above or within 3% | Well above (strong trend) | Broke MA50 | Below both MA50 and MA200 |
| Sector exposure | Within 25% sector cap | Sector uninvested / underweight | Sector > 30% | Sector in structural decline |
| Thesis | Intact | Strengthened | Weakened at margin | Invalidated |

## Trigger Rules (used by script)

### TRIM triggers (in order of precedence)
1. **Position weight > 15%** → TRIM down to 10%
2. **Sector weight > 35%** → TRIM one or more positions to bring sector to 30%
3. **Unrealized gain > 50% AND closing below MA50** → harvest partial profit (consider LTCG if >1 year held to optimize tax)
4. **Price at 52-week high AND weekly volume drying up / climactic** → partial trim (half the position)

### SELL triggers (confirmation required, not single-signal)
1. **Thesis invalidated**: earnings miss + guidance cut + sector derating together
2. **Confirmed downtrend**: price < MA50 < MA200 AND sector rotation against the position (check `indian-sector-analyst`)
3. **Credit / accounting concerns**: rating downgrade (CRISIL/ICRA), auditor red flags (use `indian-dividend-review-monitor` T3/T4 triggers for dividend names)
4. **Regulatory / governance**: SEBI adverse action, SFIO / ED investigation, material adverse SEBI Reg 30 disclosure

### ADD triggers
1. **Position < 3% AND uptrend intact AND broader market healthy** (check `indian-exposure-coach` = NEW_ENTRY_ALLOWED)
2. **Confirmed setup**: VCP pivot break (`indian-vcp-screener`) or PEAD breakout (`indian-pead-screener`) already aligned with our position
3. **Mean-reversion opportunity in strong uptrend**: holding a core winner; 10-15% pullback from high with MA50 support holding

### HOLD (default)
Any position where neither TRIM nor SELL nor ADD triggers fire. HOLD positions should still be **monitored** for thesis changes at least every 90 days or on earnings.

## Rationale Quality

Every recommendation must include:
- **Signal trigger(s)** (e.g., "weight 18%, MA50 broke")
- **Next review date** (earnings, sector rotation event, or 90 days default)
- **Optional companion skill** to invoke next (e.g., `indian-stock-analysis` for fundamentals refresh, `indian-position-sizer` for exact trim size)

## India-Specific Context

- **Earnings calendar volatility**: Indian companies announce results across a 45-day window (mostly late January/April/July/October). A HOLD on the eve of earnings may warrant a partial pre-earnings trim for binary names.
- **Ex-dividend / ex-bonus effects**: short-term price drops are NOT thesis breakers; adjust avg cost mentally.
- **Circuit filters**: Be aware of upper circuit lockouts when trimming thin-liquid mid/small caps — may require staging the sale.
