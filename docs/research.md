# Consumer lending offer experiment

## Decision

Should a lender pilot an offer letter with one example loan or keep a letter showing four examples? A customer could request a different amount under either design. The business outcome is the number of funded loans per 1,000 assigned offers. An application is an earlier signal. An account entering collections or being written off is the subsequent risk outcome.

## Original campaign

Marianne Bertrand, Dean Karlan, Sendhil Mullainathan, Eldar Shafir, and Jonathan Zinman studied a consumer lender in South Africa. Two 2003 mailings offered new loans to former customers. The experiment varied several features simultaneously, including illustration layout, monthly price, and response deadline. Some four-example letters also varied the illustrated maturities. The comparison therefore describes the layouts as offered. The study cannot isolate an underlying psychological mechanism. [Peer-reviewed paper](https://doi.org/10.1162/qjec.2010.125.1.263) · [Full text](https://poverty-action.org/sites/default/files/publications/whats-advertising-content-worth-evidence-consumer-credit-marketing-field-experiment.pdf) · [J-PAL evaluation](https://www.povertyactionlab.org/evaluation/marketing-effects-consumer-credit-market-south-africa-pricing-effect-psychological)

The project narrows the comparison to mailers showing the numeric interest rate. Every high-risk recipient with a hidden rate received the one-example layout. A four-example comparison in that group would require extrapolation. Within the rate-disclosed sample, each risk group in each mailing wave contains both layouts.

| Selection from source file | Recipients | Reason |
| --- | ---: | --- |
| All source rows | 58,168 | Starting file, including the first wave |
| Recorded creative assignment in waves 2 and 3 | 53,194 | Excludes 4,974 first-wave rows without the layout assignment |
| Both campaigns, disclosed rate | 42,551 | Excludes 10,643 offers with a hidden rate |

## Evidence for a new pilot

Before adjustment, 6.25% of the one-example group and 8.04% of the four-example group obtained a loan. The high-risk share was 91.02% in the former group and 68.72% in the latter. To compare at the same customer mix, the project estimates outcomes inside each risk group and mailing wave, then weights the cells to the pooled population. These results come from the local analysis.

| Outcome per 1,000 offers | Four examples | One example | Difference | Approximate 95% interval for difference |
| --- | ---: | ---: | ---: | ---: |
| Applications by the assigned deadline | 82.61 | 89.35 | +6.73 | +0.09 to +13.38 |
| Loans funded by the assigned deadline | 72.05 | 78.39 | +6.34 | +0.03 to +12.65 |
| Offered loan ultimately observed in collections or written off | 8.67 | 10.17 | +1.50 | −0.82 to +3.82 |

The lower bound for additional funded loans is close to zero. The collections interval allows both a small decrease and an increase. A product team could randomize the two layouts in its own digital channel, hold eligibility and pricing fixed, and track funded loans per assigned offer alongside matured collections, loss severity and contribution after servicing costs. The historical records support designing that experiment. They do not establish current channel performance or profitability.

## Benchmark and provenance

Table III of the paper reports full-campaign adjusted probit marginal effects of +6.8 applications and +7.5 funded loans per 1,000 assigned offers. Its population, covariates and estimator differ from this project's restricted, standardized estimates. The paper's estimates serve as a directional benchmark. [Table III, printed pages 290 to 294](https://poverty-action.org/sites/default/files/publications/whats-advertising-content-worth-evidence-consumer-credit-marketing-field-experiment.pdf#page=28)

The authors deposited the data in Harvard Dataverse in 2015. DataCite lists version 1.2 and CC0 1.0 for the dataset. Cite the authors and archive when sharing the bundled aggregate tables. The public teaching mirror credits the original study and provides the CSV used to build those counts. The raw source CSV is available through the optional acquisition workflow. The aggregate counts and the paper's two numerical benchmarks carry their respective provenance in this repository. [Archive](https://doi.org/10.7910/DVN/II4HDS) · [Archived data file](https://doi.org/10.7910/DVN/II4HDS/MTGVGN) · [DataCite rights metadata](https://api.datacite.org/dois/10.7910/DVN/II4HDS) · [CC0 terms](https://creativecommons.org/publicdomain/zero/1.0/) · [Teaching mirror attribution](https://github.com/gsbDBI/ExperimentData/blob/97a11199ba559f01c7b3803a1493ffa08631732e/README.txt)

| Acquisition item | Pinned value |
| --- | --- |
| Mirror repository | `gsbDBI/ExperimentData` |
| Commit | `97a11199ba559f01c7b3803a1493ffa08631732e` |
| Relative path | `Advertising/adcontentworth_qje.csv` |
| SHA-256 of the CSV bytes | `6491a4e5b816f1efdf2b55b43924465582a16301181cdfac2580fc9d0440b3c9` |

See the [methodology](methodology.md) for the estimators and [data dictionary](data-dictionary.md) for the input and output conventions.
