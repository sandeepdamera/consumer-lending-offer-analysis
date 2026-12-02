# Methodology

## Comparison and denominator

The target population is the 42,551 former customers assigned a one-example or four-example letter displaying a numeric rate in waves 2 and 3. One customer assigned one letter contributes one observation. Analyze outcomes according to the assigned layout, including recipients who never applied. Conditioning funding on a submitted application would select on an outcome affected by the offer.

| Observed layout | Offers | Applications | Funded loans |
| --- | ---: | ---: | ---: |
| One example | 14,243 | 1,037 | 890 |
| Four examples | 28,308 | 2,576 | 2,276 |
| Combined | 42,551 | 3,613 | 3,166 |

The preprocessing step groups observations by risk, wave, layout, monthly interest rate and deadline. All observations in a group have identical modeled covariates. Group counts preserve the binary outcome totals needed for both analyses. A separate support table includes combinations with no assignments so a missing comparison cannot disappear silently.

## Standardized difference

1. Cross the three original credit risk tiers with the two mailing waves to form six comparison groups. Within each group, compute each arm's outcome rate as event count divided by assigned mailers.
2. Give both arms the same weight for a given group. Its weight is the group's total mailers across both layouts divided by the total number of eligible mailers.
3. For each arm, sum its six rates multiplied by these weights. Subtract the standardized rate for four examples from the rate for one example. Multiply by 1,000 for display. A difference of six events per 1,000 corresponds to 0.6 percentage points.
4. Treat the group weights as fixed. For each group and arm, the estimated variance of the binary sample mean is `p * (1 - p) / (n - 1)`. Sum the two arm variances within the group, multiply by the squared group weight, and sum across groups. The square root is the standard error. Apply the standard normal 97.5th percentile to obtain a two-sided 95% interval.

These intervals are pointwise. The original campaign varied multiple creative features. The calculation does not adjust for the number of comparisons considered in that broader experiment or include uncertainty from applying the result in a new market.

## Price and deadline sensitivity

For each of the application and funding outcomes, fit an ordinary least squares linear probability model to the grouped data. Give each of the six groups a separate baseline and a separate one-example layout coefficient. Add the exact monthly offered interest rate, centered at 8 percentage points, plus indicators for deadline category. Medium is the reference deadline and the price slope is common across groups. Weight the group-specific layout coefficients using the same pooled weights as the primary comparison.

To reproduce individual-level OLS, each design row enters the normal equations in proportion to its number of recipients. For a cell with `k` binary events out of `n` offers and fitted probability `f`, the sum of squared individual residuals equals `k * (1 - f)^2 + (n - k) * f^2`. Use this sum to build the sandwich covariance and apply the HC1 finite-sample factor `N / (N - K)`, with `N` recipients and `K` fitted coefficients. This preserves within-cell variability even when only the aggregate counts are distributed.

| Adjusted term per 1,000 | Applications | Funded loans |
| --- | ---: | ---: |
| One example versus four | +6.73 | +6.34 |
| One percentage point higher offered monthly rate | −2.86 | −2.53 |

The similarity of the two layout estimates across specifications supports the conclusion within this dataset. The price estimates describe a linear slope across the historical offer range. Determining a profitable price would also require loss amounts, funding costs and borrower response outside the observed terms.

## Repayment outcome

A funded loan receives the lender's final observed collections or writeoff flag. An unfunded offer has no offered loan that could enter collections and contributes zero events. The resulting estimand is events **per mailed offer**. Analyzing quality only among funded loans would compare borrowers selected after treatment. Collection status is known by the last available observation and does not establish a single common follow-up duration. There are 388 observed events among the 42,551 eligible offers.

For a worked decision and the published comparison, see the [research brief](research.md).
