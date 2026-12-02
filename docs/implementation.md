# Implementation walkthrough

## 1. Identify a comparison the data actually support

The raw public CSV contains 58,168 rows. Use the documented treatment flags to identify the 53,194 offers with an assigned creative layout. Query the counts by credit risk, mailing wave, rate disclosure, and layout before comparing outcomes. There is no four-example comparison group for high-risk recipients whose letters hid the interest rate. The project therefore analyzes 42,551 rate-disclosed offers. That restriction defines the population to which the reported effects apply.

## 2. Rebuild the aggregate inputs in SQLite

The ordinary run starts from verified aggregates. To reproduce those inputs from raw data, install the project as described in the README and run one of the following commands from the checkout, with the virtual environment active.

```sh
python -m lending_analysis prepare --download
```

If you already have the exact pinned source CSV, replace the download with a local file.

```sh
python -m lending_analysis prepare --source-csv data/raw/adcontentworth_qje.csv
```

The preparation step verifies the byte-level SHA-256, loads the rows into an in-memory SQLite database, validates assignments and outcomes, then executes the queries in `sql/`. The default destination is `data/input/`. Two CSVs are generated from the mailings. A third file, `published_benchmark.csv`, contains the journal's published estimates and is supplied separately. The download is optional. The raw CSV is excluded from the Git project.

## 3. Fit and evaluate the analysis

```sh
python -m lending_analysis validate
python -m lending_analysis run --output-dir outputs
```

The analysis uses pandas to aggregate the outcomes by risk group, wave and layout. NumPy fits an additional linear probability model that accounts for exact monthly offer price and deadline. Uncertainty is calculated from individual binary outcomes reconstructed from the cell totals. The grouped model keeps the sampling information needed for HC1 robust standard errors. The statistical specification and assumptions are in [methodology.md](methodology.md).

## 4. Read the outputs

| Generated artifact | What to look for |
| --- | --- |
| `tables/observed_arms.csv` | Counts, raw conversion and high-risk share by layout. Start here to understand the reversal. |
| `tables/strata.csv` | Both layouts, denominators, and events within each risk and mailing group. |
| `tables/effects.csv` | Main standardized differences and pointwise confidence intervals per 1,000 offers. |
| `tables/adjusted_sensitivity.csv` | Layout contrast and monthly price coefficient after accounting for offer terms. |
| `tables/risk_guardrail.csv` | Downstream collections or writeoff difference per 1,000 assigned offers. |
| `tables/published_benchmark.csv` | Values reproduced from the paper's broader analytic population. |
| `findings.md` | Numerical summary and business decision generated from the result tables. |
| `dashboard.html` | Self-contained interactive view of the experiment. |
| `manifest.json` | SHA-256 for each generated CSV, report, and dashboard in this run. |

The program builds the reports in a temporary directory and publishes the manifest last. Repeat the run with the same inputs and environment to reproduce the output bytes.

## 5. Verify the build

```sh
python -m unittest discover -s tests -v
```

The tests independently rederive effects and uncertainty from counts, check the rate-disclosed population, and exercise a real CLI rebuild with network proxies disabled. They compare the values embedded in the dashboard against exported CSVs and confirm repeat runs agree. To explore the questions in the analysis, switch the dashboard outcome, inspect the raw group totals, then compare the adjusted estimates and collections result.

## 6. Update the reference reports intentionally

After you change and test the analysis, copy `outputs/findings.md` and `outputs/dashboard.html` to the same filenames under `reports/` if you want Git to record new reference results. Preserve source attribution and document any changes to selection, denominators or estimation in the research notes.
