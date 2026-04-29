# India-Anchored Framework

## Why India First

Most US-style market environment briefings lead with the S&P 500 and treat everything else as "rest of world". For an Indian investor this is backwards:
- Indian markets open roughly 10 hours after the US close (US close 1:30 AM IST for regular session)
- The **overnight cue that matters most** is GIFT Nifty, which reflects US + Asia continuation
- Domestic catalysts (RBI MPC, India CPI, Union Budget, quarterly results) dominate on 60–70% of trading days

This skill leads with India and uses global data as **context for today's open**, not the primary story.

## Order of Importance

For a typical trading day (no major global catalyst):

1. **Nifty 50 / Sensex** prior close, trend
2. **Bank Nifty** — ~40% weight driver of Nifty; often moves differently
3. **India VIX** — fear gauge; watch for 20% moves up or sustained levels > 20
4. **GIFT Nifty** — overnight cue for the opening gap
5. **USD/INR** — FII flow driver; > 85 is a structural concern
6. **FII / DII flows** — yesterday's print informs today's setup
7. **US S&P close** — sets a background tone, not a direct catalyst
8. **Asia (Nikkei, Hang Seng)** — early-session direction indicator (during Indian pre-market)
9. **Crude Brent** — input cost (OMC, paints, aviation)
10. **Gold** — safe-haven + INR-weakness signal

## Catalyst-Day Hierarchy

On catalyst days, the order reshuffles:

**RBI MPC day**:
1. RBI decision and statement tone (hawkish/neutral/dovish)
2. Bank Nifty and rate-sensitive sectors (auto, realty, NBFC)
3. 10Y G-Sec reaction
4. INR reaction

**India CPI day** (released 5:30 PM IST):
1. CPI print vs RBI tolerance band (upper 6%, lower 2%, midpoint 4%)
2. Food inflation component (volatile; dominant in headline)
3. Core inflation trend (RBI policy input)
4. Next day's bank/rate-sensitive sector reaction

**Union Budget day** (typically Feb 1):
1. Fiscal deficit target
2. Sectoral allocations (defence, railways, infra, rural)
3. Tax changes (direct + indirect)
4. Capital expenditure announcements
5. Nifty usually whipsaws intraday

**FOMC day** (during Indian morning or overnight):
1. Rate decision and dot-plot
2. Powell statement tone
3. USD/INR reaction
4. IT sector (USD-revenue) implications

**Quarterly results day** (marquee name like RELIANCE / TCS / HDFCBANK):
1. Beat / miss / in-line
2. Guidance
3. Management commentary tone
4. Direct read-across to sector peers

## Signal Interpretation Cheatsheet

| Signal | Level | Interpretation |
|--------|-------|---------------|
| India VIX | < 12 | Complacency — watch for spike setups |
| India VIX | 12-15 | Benign; risk-on supportive |
| India VIX | 15-18 | Normal |
| India VIX | 18-22 | Mildly elevated; be alert |
| India VIX | > 22 | Fear regime; defensive posture |
| GIFT Nifty delta | < −0.5% | Meaningful gap-down likely |
| GIFT Nifty delta | −0.2 to +0.2% | Flat open |
| GIFT Nifty delta | > +0.5% | Meaningful gap-up likely |
| USD/INR | < 82 | INR strength; FII-friendly |
| USD/INR | 82-83.5 | Normal |
| USD/INR | 83.5-85 | Elevated; mild headwind |
| USD/INR | > 85 | INR weakness; FII outflow risk |
| Brent | < $70/bbl | Indian macro tailwind (OMC, paints, aviation) |
| Brent | $70-85 | Neutral |
| Brent | $85-95 | Mild headwind |
| Brent | > $95 | Strong headwind; inflation concern |
| FII net equity (daily) | > +₹2,000 Cr | Strong foreign buying |
| FII net equity (daily) | ±₹500 Cr | Neutral |
| FII net equity (daily) | < −₹2,000 Cr | Heavy foreign selling |

## Verdict Construction

The script assigns +1 / −1 points to several signals and computes a net score:
- Low VIX + positive GIFT Nifty + strong FII inflow + benign Brent → **RISK-ON**
- Spiking VIX + negative GIFT + weak USD/INR + heavy FII outflow → **RISK-OFF**
- Mixed → **NEUTRAL / MIXED**

The verdict is a **briefing tool**, not a trade signal. Always corroborate with `indian-exposure-coach` for exposure decisions.
