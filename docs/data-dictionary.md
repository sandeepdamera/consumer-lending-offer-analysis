# Data dictionary

The primary input snapshot contains counts by assignment and offer terms. The checksum-pinned source CSV contains one row per recipient. The [research brief](research.md) identifies the original data deposit and the exact mirror revision.

## Selected source variables

| Original column | Meaning and transformation |
| --- | --- |
| `wave` | Mailing wave. Use wave 2 (September 2003) and wave 3 (October 2003). The file also includes a first wave without the example-layout assignment. |
| `risk` | Credit risk tier assigned before the offer. Values in the two creative waves are `LOW`, `MEDIUM`, and `HIGH`. |
| `oneln_trt` | One example when 1 and four examples when 0. Recoded as `example_count` equal to 1 or 4. |
| `intshown` | Whether the numeric interest rate was printed on the letter. Recoded as binary `rate_shown`. |
| `offer4` | Monthly interest rate of the offered four-month loan, recorded in percentage points. A stored 8.0 means 8% per month. The observed offer range is 3.25 to 11.75. |
| `deadlinelong`, `deadlinemed`, `deadlineshortext` | Mutually exclusive deadline flags. A 1 maps to `long`, `medium`, or `short_extendible`, respectively. Three zero flags indicate `short`. |
| `applied` | Binary indicator that a customer applied by the assigned deadline. Summed as `applications`. |
| `tookup` | Binary indicator that a customer obtained the loan by the assigned deadline. Summed as `funded_loans`. |
| `badacct_last` | For funded loans, 1 when in collections or written off at the last observation. Blank for unfunded offers. For the per-offer analysis an unfunded offer contributes zero `collection_events`. |

## Input tables

| File | Grain | Columns and checks |
| --- | --- | --- |
| `assignment_support.csv` | One row per risk, wave, rate display, and layout combination | `mailed` is the assignment count. All 24 combinations appear and an empty combination is represented by zero. These counts sum to 53,194. |
| `rate_shown_cells.csv` | One row per observed risk, wave, layout, exact monthly rate, and deadline | `monthly_rate_pct` holds the offered monthly rate and `deadline` holds its assigned category. The 1,342 occupied cells contain `mailed`, `applications`, `funded_loans`, and `collection_events`. Within each row, collection events cannot exceed funded loans, which cannot exceed applications, which cannot exceed mailed. |
| `published_benchmark.csv` | One row per published outcome | `study_n` is the full campaign size. `full_sample_mean`, `probit_marginal_effect`, and `robust_standard_error` are on the probability scale. `source_table` and `source_column` identify Table III of the original article. |

## Result tables

| File | Interpretation |
| --- | --- |
| `observed_arms.csv` | Unadjusted denominators, event counts, outcome rates and the baseline high-risk share by layout. |
| `strata.csv` | Counts in the 12 observed risk, wave and layout groups used for the primary calculation. |
| `effects.csv` | Standardized application and funding results. `one_rate` and `four_rate` are probabilities between 0 and 1. `effect_per_1000`, both confidence limits, and `se_per_1000` are absolute events per 1,000 assigned offers. |
| `risk_guardrail.csv` | Standardized collections or writeoff contrast, using the same units and denominator as the primary effects. Its `period` is the final repayment observation. |
| `adjusted_sensitivity.csv` | Layout contrasts and monthly price slopes from the price- and deadline-adjusted linear probability model. `contrast` distinguishes a one-example letter versus four examples from a one-percentage-point monthly rate increase. |
| `published_benchmark.csv` (result) | The original full-campaign marginal effects scaled to events per 1,000 with approximate intervals derived from the published standard errors. |

The `period`, `analysis_basis`, and `sample_size` columns distinguish outcome windows, analysis populations and estimators. Retain those labels when exporting tables to another dashboard or comparing results.
