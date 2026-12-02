# Consumer Lending Offer Analytics

Did a simpler loan offer lead to more funded loans? Across roughly **42,551** offers that displayed an interest rate, the one-example letter initially appeared to perform worse. It had reached a higher-risk customer mix. After comparing the layouts at the same mix of credit risk and mailing waves, the simpler letter was associated with approximately **six additional funded loans per 1,000 offers** (adjusted point estimate **+6.34**; approximate 95% interval **0.03–12.65**).

This repository reproduces the [Bertrand et al. (2010)](https://doi.org/10.1162/qjec.2010.125.1.263) consumer credit field experiment and packages Sandeep Damera’s reanalysis as a **Python CLI**, an **offline HTML dashboard**, and a **local React + FastAPI** decision-support app. The original researchers ran the mail campaign; the software here validates inputs, estimates risk-standardized effects, and helps teams interpret whether a new pilot is warranted.

## Dashboard preview

The overview screen contrasts **raw** versus **risk-adjusted** funding rates and links into segment-level decomposition.

![Risk-adjusted funding comparison with raw/adjusted toggles on the Overview page](docs/images/overview-adjusted.png)

There is no hosted demo. To view results without starting dev servers, clone the repo and open either:

- `reports/dashboard.html` — portfolio snapshot bundled for quick reading (double-click or `Start-Process reports\dashboard.html`)
- A freshly built report: `python -m lending_analysis run` then open `outputs/dashboard.html` (regenerated locally; `outputs/` is not tracked in Git)

For interactive exploration (pilot economics, scenarios, Excel export), run the full-stack app (see below).

## What the result means

| Quantity | Value |
| --- | ---: |
| Eligible assigned offers (rate shown) | 42,551 |
| Adjusted funding difference (one minus four) | **+6.34 per 1,000** |
| Approximate 95% CI | 0.03 to 12.65 |
| Adjusted applications difference | +6.73 (CI: 0.09 to 13.38) |
| Collections / writeoff difference | +1.50 (CI: −0.82 to 3.82) |

Every mailed recipient stays in the denominator, including people who never applied. The collections outcome uses a different follow-up definition than funding; a funding lift alone does not prove profitability. The collections interval straddles zero, so downstream risk could rise or fall slightly. That pattern supports **designing a new randomized pilot** at fixed eligibility and pricing—not claiming the historical effect transfers unchanged to a digital channel today.

## What the analyst built

```mermaid
flowchart LR
  subgraph inputs
    CSV[data/input aggregate CSVs]
    SQL[sql/*.sql]
  end
  subgraph core
    CLI[lending_analysis CLI]
    ANALYSIS[analysis.py + SQLite prep]
  end
  subgraph outputs
    TABLES[tables/*.csv]
    HTML[offline dashboard.html]
    BRIEF[findings.md]
  end
  subgraph app
    API[FastAPI :8000]
    UI[React :5173]
    DB[(lending_analytics.db)]
  end
  CSV --> CLI
  SQL --> CLI
  CLI --> ANALYSIS
  ANALYSIS --> TABLES
  ANALYSIS --> HTML
  ANALYSIS --> BRIEF
  TABLES --> API
  API --> UI
  API --> DB
```

| Component | Role |
| --- | --- |
| `lending_analysis validate` / `prepare` | Byte-checked aggregates from the pinned Harvard Dataverse mirror; optional full rebuild from raw CSV |
| `lending_analysis run` | Risk/wave standardization, price-deadline sensitivity, HC1 intervals, offline HTML + decision brief |
| `lending_analysis.api` | REST endpoints for overview, segments, pilot projections, sample size, Excel export |
| `frontend/` | React dashboard with raw/adjusted toggle, segment explorer, pilot studio |
| `reports/` | Checked-in portfolio snapshot of the offline dashboard and brief |

Detailed formulas live in [docs/methodology.md](docs/methodology.md). Business framing is in [docs/decision-guide.md](docs/decision-guide.md).

## Run locally

**Requirements:** Python **3.12+** (pinned NumPy/Pandas in `requirements-tested.txt`; verified on 3.13), **Node.js 20+**, npm, Windows PowerShell (commands below) or equivalent paths on macOS/Linux.

From the repository root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -c requirements-tested.txt -r requirements-app.txt -e .
cd frontend
npm install
cd ..
.\.venv\Scripts\python.exe -m lending_analysis validate
.\.venv\Scripts\python.exe -c "from lending_analysis.services.db import init_database; init_database()"
```

**Full-stack app (recommended):**

```powershell
.\scripts\Start-LendingAnalytics.ps1
```

| Resource | URL |
| --- | --- |
| Dashboard | http://127.0.0.1:5173/ |
| API docs | http://127.0.0.1:8000/docs |
| Health | http://127.0.0.1:8000/api/health |

Press **Ctrl+C** in the launcher window to stop API and frontend processes.

**Manual two-terminal start:**

```powershell
# Terminal 1
.\.venv\Scripts\python.exe -m lending_analysis.api.server

# Terminal 2
cd frontend
npm run dev
```

## Reproduce and test

```powershell
# Regenerate analysis outputs locally
.\.venv\Scripts\python.exe -m lending_analysis run

# Optional: rebuild aggregates from the pinned raw CSV (not bundled in Git)
.\.venv\Scripts\python.exe -m lending_analysis prepare --download

# Python tests (21 tests)
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# Frontend production build
cd frontend
npm run build

# Browser tests (starts API + dev server)
npm run test:e2e
```

## Repository guide

| Document | Contents |
| --- | --- |
| [docs/research.md](docs/research.md) | Study context, selection filters, published comparison |
| [docs/methodology.md](docs/methodology.md) | Denominator rules, standardization, sensitivity model |
| [docs/data-dictionary.md](docs/data-dictionary.md) | Aggregate input columns |
| [docs/implementation.md](docs/implementation.md) | Step-by-step reproduction |
| [docs/decision-guide.md](docs/decision-guide.md) | Pilot economics and limits |
| [data/provenance.json](data/provenance.json) | DOIs, hashes, row counts |
| `src/lending_analysis/` | CLI, analysis engine, API, services |
| `sql/` | Aggregation and app schemas |
| `tests/` | Estimates, inputs, workflow, app regressions |

## Data and attribution

- **Paper:** Bertrand, Karlan, Mullainathan, Shafir, and Zinman (2010), [*What's Advertising Content Worth?*](https://doi.org/10.1162/qjec.2010.125.1.263)
- **Replication data:** [Harvard Dataverse 10.7910/DVN/II4HDS](https://doi.org/10.7910/DVN/II4HDS) (dataset license **CC0 1.0**)

The repo ships **aggregate** CSVs under `data/input/` (hashes in `data/provenance.json`). Raw microdata are not committed; use `lending_analysis prepare --download` or `--source-csv` to rebuild aggregates. Sandeep Damera’s analysis code and dashboard software are separate from the CC0 dataset—see repository contents for software terms.

## Author

**Sandeep Damera** — portfolio reanalysis and application layer atop the published experiment.