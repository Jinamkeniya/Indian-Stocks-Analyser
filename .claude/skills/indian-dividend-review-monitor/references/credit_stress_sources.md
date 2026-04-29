# Credit Stress — Indian Rating Agencies and Proxies (T3)

The Indian equivalent of tracking US credit spreads and S&P downgrades is following **CRISIL, ICRA, CARE Ratings, India Ratings (Fitch affiliate),** and **Brickwork**. Downgrades or negative outlook changes on a dividend-paying company are a strong early warning.

## Primary rating agencies

| Agency | Website | Notable for |
|--------|---------|-------------|
| CRISIL (S&P Global affiliate) | https://www.crisil.com/ | Largest Indian rater; press releases on every action |
| ICRA (Moody's affiliate) | https://www.icra.in/ | Strong in infrastructure, financials |
| CARE Ratings | https://www.careratings.com/ | Broad coverage including SMEs |
| India Ratings (Fitch affiliate) | https://www.indiaratings.co.in/ | Strong in sectoral outlooks |
| Brickwork Ratings | https://www.brickworkratings.com/ | Smaller; monitor for cross-check |

## Rating scale (simplified)

| Long-term | Short-term | Investment grade? |
|-----------|------------|-------------------|
| AAA | A1+ | Highest safety |
| AA / AA+ / AA- | A1+ | High safety |
| A / A+ / A- | A1 | Adequate safety |
| BBB / BBB+ / BBB- | A2 / A3 | Lowest investment grade |
| BB and below | A4 / D | Speculative / Default |

**Trigger thresholds for dividend review:**
- Any downgrade by ≥ 1 notch for a large-cap (e.g., AAA → AA+) is a T3 WARN.
- Downgrade across notch clusters (e.g., AA to A) is a T3 REVIEW.
- Outlook revision Stable → Negative (without a rating change) is still a WARN.
- Downgrade to below BBB- (sub-investment grade) is an automatic REVIEW.

## Secondary stress proxies

1. **Bond yield spread** — corporate bond YTM minus comparable-tenor G-Sec. Widening spread signals credit stress even before a formal rating action.
   - Data: CCIL market reports (https://www.ccilindia.com/)
   - Rule of thumb for AA-rated corporates: 80–150 bps over G-Sec normal, > 250 bps is stress.

2. **Credit Default Swap (CDS) equivalent** — India does not have active CDS market for individual corporates. Use bond YTM instead.

3. **Promoter pledge percentage** — reported quarterly in BSE/NSE shareholding pattern. Rising pledge > 50% is a classic red flag.
   - Data: NSE/BSE shareholding pattern under "Pledged/Encumbered Shares".

4. **Commercial paper roll-over stress** — reported via SEBI filings when CP issuer cannot refinance.

5. **India VIX** — aggregate equity volatility; a macro proxy. Already monitored in `indian-market-environment`.

## Workflow for agent-driven verification

When the script emits T3 queries (via `--web-search`), the agent should:

1. Run WebSearch for each query.
2. For each result, WebFetch the CRISIL / ICRA press release.
3. Parse:
   - Action type (Revised / Reaffirmed / Placed on watch / Withdrawn)
   - From-rating → To-rating
   - Outlook change
   - Trigger rationale
4. Update the trigger level accordingly:
   - Downgrade by 1 notch → WARN
   - Downgrade by 2+ notches OR to non-investment grade → REVIEW
   - Negative outlook only → WARN
   - Rating watch (developing) → WARN
   - Positive / Stable / Reaffirmed → OK

## Historical precedents in India

| Company | Year | Rating action | Dividend outcome |
|---------|------|---------------|------------------|
| DHFL | 2018–19 | AAA → D over 6 months | Dividend to zero; CIRP |
| IL&FS Group | 2018 | AAA → D in weeks | Dividend suspended |
| Yes Bank AT1 bonds | 2020 | Written off | Equity dividend zero |
| Vodafone Idea | 2019+ | Multiple downgrades | No dividend |
| Reliance Capital | 2020 | Downgrades followed by default | CIRP |

In each case, the credit signal preceded or coincided with the dividend cut.
