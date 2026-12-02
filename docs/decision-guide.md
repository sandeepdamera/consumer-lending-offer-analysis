# Decision guide — Lending Offer Analytics

## Business question

Should a lending product team pilot a simpler loan offer (one example vs four), given estimated funding lift, uncertain collections, and rollout cost?

## Evidence (rate-shown sample, n = 42,551)

| View | One example | Four examples | Difference per 1,000 assigned |
| --- | ---: | ---: | ---: |
| Raw funded rate | 6.25% | 8.04% | −17.9 (four higher) |
| Risk-adjusted funded rate | 7.84% | 7.21% | +6.34 (one higher) |

Approximate 95% interval for the **adjusted** funding effect: 0.03 to 12.65 additional funded loans per 1,000 offers.

Higher-risk customers represented a larger share of the one-example arm (~91% high risk vs ~69% in the four-example arm), which explains why raw and adjusted rankings diverge.

## Formulas

**Raw rate (layout L):**  
\(\text{rate}_L = \dfrac{\text{events}_L}{\text{assigned}_L}\)

**Direct standardization (risk × wave):**  
\(\hat\delta = \sum_s w_s (p_{1,s} - p_{4,s})\) where \(w_s\) is the stratum share of assigned offers and \(p_{L,s}\) is the within-stratum rate.

**Pilot economics (projections):**

- Additional fundings = offer volume × (adjusted funding diff per 1,000) ÷ 1,000  
- Incremental collections = offer volume × (adjusted collections diff per 1,000) ÷ 1,000  
- Net contribution = additional fundings × contribution per loan − incremental collections × loss per collection event − rollout cost  

Editable dollar inputs are **assumptions**; outputs are **projections**. Collections are an imperfect proxy for credit loss.

**Sample size (balanced two-arm, funding rate):**  
Normal approximation for two independent proportions with absolute lift \(\Delta\) added to baseline \(p_0\).

## Assumptions and limits

- All assigned recipients stay in denominators (including non-applicants).
- Estimates describe a historical direct-mail experiment, not a digital product today.
- No borrower-level geography, monthly trends, or realized IRR—only published aggregate cells.
- Collections measured on a longer horizon than funding; funding alone does not establish profitability.

## Citations

- Bertrand, M., Karlan, D., Mullainathan, S., Shafir, E., & Thornton, J. (2010). What's advertising content worth? *Quarterly Journal of Economics*, 125(1), 263–306. https://doi.org/10.1162/qjec.2010.125.1.263  
- Harvard Dataverse replication archive: https://doi.org/10.7910/DVN/II4HDS  