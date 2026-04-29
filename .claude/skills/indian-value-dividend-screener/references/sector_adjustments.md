# Sector-Specific Threshold Adjustments

The default thresholds work across a broad universe, but individual sectors behave differently. Consider these overrides when running the screener for a specific sector.

## IT Sector

Default works well, but note:
- P/E typically 20-30 (TCS, Infosys sometimes > 30)
- Yields 1.5-3%
- RoE 25-45% (very high)
- D/E near zero

Typical pass-throughs: TCS, Infosys, HCL Tech, Wipro, Tech Mahindra (when below 20x), LTIMindtree, Coforge (mid), Persistent.

## FMCG Sector

Default will filter out most FMCG; they trade at P/E 40-70 and P/B 8-15 (far above defaults).

For FMCG-specific screening:
- `--max-pe 50`
- `--max-pb 12`
- `--min-yield 1.0`

Pass-throughs: ITC (only truly cheap FMCG), Marico/Dabur at corrections, Godrej Consumer.

Most HUL, Nestle, Britannia will still fail — they are quality-growth, not value-yield.

## Pharma

Typical pharma P/E 20-30, yields 1-2%. Some issues:
- CIPLA, Dr Reddy's, Sun Pharma often in default range
- Indoco, Natco, smaller names may fail D/E
- Biocon has cyclical profitability

Cross-check with pharma sector regulatory status (USFDA warning letters, price controls).

## Auto

Cyclical — be careful at peak earnings (low P/E trap).
- Maruti, M&M, Bajaj-Auto, Hero MotoCorp typically in range
- Tata Motors — JLR swings make results lumpy
- Eicher Motors premium (P/E 25-35) — may fail default P/E
- Ashok Leyland — passes in trough years

Cross-check auto cycle phase with `indian-sector-analyst`.

## Metals / Mining

Classic value-trap sector. Default will surface many at peak earnings.
- Coal India: passes consistently (government-mandated payouts)
- Tata Steel, JSW Steel, Hindalco, Vedanta: pass at peak, exit quickly
- ONGC: passes on high crude but sensitive to windfall tax

Recommended approach: use `indian-sector-analyst` Metal sector rotation as a gate; buy metals in Stage 2 (broadening) regime, avoid in Concentration/Contraction.

## Power / Utilities

Stable high-yielders that pass default easily.
- NTPC, Power Grid, Adani Power, Tata Power, Adani Green (yield too low for default)
- PSU hydros (NHPC, SJVN) — often pass

Watch for regulatory equity returns for regulated utilities (ROE fixed by CERC at ~15.5%).

## Banking / NBFC (excluded by default)

If user passes `--include-financials`:
- Large private banks (HDFC Bank, ICICI Bank, Kotak, Axis) — usually pass yield and RoE, but D/E is structurally high — screener's D/E filter won't catch this if yfinance reports D/E for banks properly (sometimes it does not).
- PSU banks (SBI, PNB, BOB, Canara Bank): yield ≥ 3%, P/ABV 0.8-1.5, RoE 12-16%
- NBFCs (Bajaj Finance, Shriram Finance, Cholamandalam) — often high RoE (20%+) but volatile payouts

Use a specialized bank screener for these rather than overloading this one.

## Capital Goods / Infra

- L&T: cyclical, often passes in up years
- Siemens, ABB, Honeywell — usually premium
- Kalpataru, KEC, Power Mech — smaller; might pass

## Real Estate / Realty

Rarely meets yield threshold. Skip or use separate tools.

## Cement

- UltraTech, ACC, Dalmia, Shree Cement — premium (P/E 30-50); may fail
- Ramco Cement, India Cements — smaller; variable

## Telecom

- Bharti Airtel: yield 0.3-0.5% (fails); growth story
- Vodafone Idea: no dividends
- Telecom is not dividend-valueland in India

## Chemicals / Specialty

- Pidilite: premium (P/E 70+)
- UPL, Coromandel, SRF, PI Industries — cyclical
- Deepak Nitrite: premium
- Aarti Industries: variable

Most fail default P/E.

## Oil Marketing (BPCL / IOC / HPCL)

Classic default-passers. But watch for:
- Subsidy burden / government under-recoveries
- Windfall tax (introduced July 2022)
- Quarterly margin volatility with crude

## PSU (General)

Coal India, Container Corp, GAIL, Power Grid, NTPC — reliable payers.
New-age PSU: LIC (post-IPO), IRFC, Railway PSUs — yield-focused.

## Sector-Specific Minimum Yield Overrides

Some sectors reward very high yield; adjust if screening that sector alone:
- **Power / PSU utilities**: `--min-yield 4.0`
- **Oil & Gas PSU**: `--min-yield 4.0`
- **Mining (Coal India)**: `--min-yield 5.0`
- **Banks / NBFCs (include-financials)**: `--min-yield 2.0`
