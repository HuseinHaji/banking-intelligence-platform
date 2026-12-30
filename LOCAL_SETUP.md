# Banking Intelligence Platform

A local portfolio project for exploring US bank financial statements, economic conditions and retrospective research. Python ingestion loads public FDIC and FRED data into PostgreSQL. dbt builds governed financial and macroeconomic marts. Streamlit reads these marts and the recorded Phase 6.4 evaluation. Airflow remains separate from the dashboard.

## Phase 7 · Analyst dashboard

Run from the repository root on Apple Silicon with Python 3.11. The separate [dashboard lock](requirements-dashboard.txt) includes Streamlit, Plotly, pandas, psycopg2 and pytest. Streamlit keeps filtering and tables in Python while Plotly provides interactive charts without a separate frontend build. The current workspace already has the environment. For a fresh installation run

```bash
python3.11 -m venv .venv-dashboard
.venv-dashboard/bin/python -m pip install -r requirements-dashboard.txt
.venv-dashboard/bin/python -m pip check
```

### Warehouse mode

The existing historical project uses PostgreSQL database **fdic_history**, on localhost port 55496 in this workspace. The host, port, database, user and password come from DB_HOST, DB_PORT, POSTGRES_DB, POSTGRES_USER and POSTGRES_PASSWORD. Use the private .env.history file or equivalent exported variables. Keep credentials outside version control. The original development Compose defaults point to a different project. Starting an empty PostgreSQL container alone will not populate the historical marts.

```bash
(
  set -a
  source .env.history
  set +a
  unset BANK_DASHBOARD_SNAPSHOT
  .venv-dashboard/bin/python -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 18507 --server.headless true --browser.gatherUsageStats false
)
```

Open [Banking Intelligence](http://127.0.0.1:18507). Press **Control+C** in that terminal to stop the dashboard. This leaves PostgreSQL and its volumes in place. If the historical Docker service is stopped, start the existing service with `docker compose --env-file .env.history start postgres` before using warehouse mode.

The dashboard uses read-only connections. For a separate viewer account grant only database CONNECT, schema USAGE and SELECT on p5_macro.mart_bank_macro, p5_finance.mart_bank_kpis and p5_finance.dim_bank. Optional ops.pipeline_history supplies the latest recorded banking_platform run. Its absence is reported as unavailable. This is run history, not a live health probe. The app checks certificate-quarter uniqueness, row counts, directory keys and quarter-level macro consistency. It caches the panel for ten minutes and run history for one minute. Use **Refresh data** to clear these caches. Restart after changing environment settings. No refresh operation writes to PostgreSQL, runs Airflow or fetches new data.

### Isolated reviewer mode

A local 14 MB public-data extract is available at dashboard/reviewer.csv.gz. It is intentionally ignored by Git. Supply that file separately with the project to a reviewer. No database or credentials are required. To create a new copy from a populated warehouse, use the warehouse environment and run `.venv-dashboard/bin/python -m dashboard.data dashboard/reviewer-new.csv.gz`. The exporter refuses to overwrite an existing file. Use the corresponding filename below.

```bash
BANK_DASHBOARD_SNAPSHOT=dashboard/reviewer.csv.gz .venv-dashboard/bin/python -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 18507 --server.headless true --browser.gatherUsageStats false
```

Use the same URL and shutdown command. The displayed snapshot date is the file modification date. A refresh rereads the file. Pipeline status is unavailable offline. Even without the database or snapshot, the model page can read the original [metrics](docs/phase64/metrics.csv), [capacity](docs/phase64/capacity.csv), [quarterly queue](docs/phase64/queue.csv) and [coverage](docs/phase64/coverage.csv) files.

### Analyst walkthrough and KPI definitions

Open the sidebar using the top-left chevron on narrow screens. Select the population and inclusive quarter range. The default population requires the historical active and insured indicators with FDIC classes N, NM, SM, SB, SI or SL. All reporters also includes other classifications. A dash means unavailable. Hover over points for exact values and scroll wide tables horizontally.

1. **Sector overview** shows the final selected quarter and its history. Count distinct certificates. Sum quarter-end assets in USD thousands and divide by one billion for trillions. Concentration equals 100 times the ten largest balances divided by all selected assets for each quarter. Size composition counts current-quarter certificates below $1B, $1–10B, $10–100B and at least $100B, with inclusive lower bounds. No consolidation by holding company. Period totals are never summed across dates.
2. **Bank explorer** searches the selected population and dates by certificate or latest directory name. A missing directory match does not exclude historical records. Balances are stocks in USD thousands, divided by 1,000 for millions. Cards use the last matching report. Peers exclude the selected bank and match quarter, population filter and contemporaneous size band. Median lines give each nonmissing certificate equal weight. Missing dates remain gaps.
3. **Macro context** pairs one national observation per date with the selected bank median. FEDFUNDS and UNRATE use quarterly means of three monthly percentages. CPI inflation is 100 × (quarterly mean CPIAUCSL / its four-quarter lag − 1). Real GDP growth is 100 × (GDPC1 / prior quarter − 1), unannualized. T10Y2Y is the mean available daily Treasury spread under the [Phase 4 completeness rules](docs/phase4/README.md). Q4 2025 inflation and unemployment are unavailable due to missing October inputs. Co-movement alone cannot establish cause.
4. **Model evaluation** uses the [fixed Phase 6.4 sample](docs/phase64/README.md) independently of the warehouse filters. One review is a certificate-quarter. The next-quarter joint event requires an ROA fall of at least 25 bp AND a noncurrent share rise of at least 25 bp. One percentage point equals 100 basis points. Quarterly workload rounds up. Prevalence is positives / known outcomes, precision is hits / known reviews, recall is hits / known positives, lift is precision / prevalence and confirmed yield is hits / allocated reviews. AUC measures ranking, AP summarizes precision across recall and Brier is mean squared probability error. Ideal calibration slope and intercept are 1 and 0. The reserved period was consumed. No live prediction or operational use.
5. **Data quality** reports available observations divided by selected observations, counting national series once per quarter. CET1 coverage is the share of selected reports with a reported capital ratio. Missing CET1 is unknown. Read the recorded run status alongside the data dates.

ROA and ROE use FDIC preferred reported annualized net income relative to average assets and equity. NIM uses reported annualized net interest income relative to average earning assets. Noncurrent share uses noncurrent loans / adjusted gross loans and funding uses net loans / deposits, expressed as percentages with positive denominators. CET1 is the reported common equity tier 1 capital ratio relative to risk-weighted assets. Use the [governed financial definitions](docs/phase61/dictionary.md) for adjustments. Latest loaded revisions, incomplete filing times, directory changes, composition and extreme ratios limit historical comparisons. This is retrospective analysis of [FDIC BankFind](https://banks.data.fdic.gov/bankfind-suite/financialreporting) and [FRED](https://fred.stlouisfed.org/) data.

### Verification

Run the following against the existing Phase 5 historical build. The checks include snapshot-specific reference counts through 2026 Q3, which require review on a future warehouse refresh.

```bash
(
  set -a
  source .env.history
  set +a
  unset BANK_DASHBOARD_SNAPSHOT
  .venv-dashboard/bin/python -m pytest -q dashboard
)
```

The remaining sections describe the earlier infrastructure and research milestones.


Docker Compose starts PostgreSQL only. Host-side Python, dbt and Airflow use the same environment variables. Database initialization creates raw tables on **first initialization of an empty PostgreSQL data directory**. dbt creates its configured target schema and models. Existing volumes are not initialized or migrated automatically.

## Repository structure

```text
banking_pipeline/             Configuration, FDIC ingestion, quality and loading
infrastructure/postgres/       PostgreSQL initialization SQL
airflow/dags/                 Manual Airflow workflows
banking_warehouse/            dbt models, tests, snapshot, macro and profile
scripts/                      Explicit manual utility scripts
tests/                        Isolated pytest tests
compose.yaml                  PostgreSQL service and persistent volume
requirements.txt              Python pipeline, dbt and test dependencies
requirements-lock.txt         Resolved Python 3.11 dependency versions
requirements-airflow.txt      Separate Airflow environment
.env.example                  Non-secret configuration template
```

## Prerequisites

macOS including Apple Silicon, Python 3.11, Docker Desktop with Compose, and internet access for dependency and image downloads. The official PostgreSQL image and psycopg binary wheels support Apple Silicon; verify your local Docker installation is running. Port 5433 is used by default to avoid the common Homebrew PostgreSQL port 5432. If occupied, choose a different host port in both `POSTGRES_HOST_PORT` and `DB_PORT` in `.env`.

## Setup

From the repository root:

```sh
cp .env.example .env
# Edit .env and replace POSTGRES_PASSWORD with a unique local password.
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-lock.txt
set -a; . ./.env; set +a
docker compose up -d
```

Compose reads `.env` automatically; exporting it as shown also supplies Python and dbt. Do not commit `.env`. For processes inside a Compose network use `DB_HOST=postgres` and `DB_PORT=5432`; the provided application commands run on the host. The Compose volume is persistent. If you already have the `banking-dev` volume, Compose will reuse it and **will not** run initialization scripts; the scripts are not migrations. Do not remove an existing volume to force initialization. For an isolated new environment choose a unique Compose project name and unused host port, for example `docker compose -p banking-new up -d` with matching environment settings.

## Verify

With the environment activated and variables exported as above:

```sh
python -m pytest -q
python -m scripts.check_connection
dbt debug --project-dir banking_warehouse --profiles-dir banking_warehouse/profiles
# Creates business models in DBT_SCHEMA using the configured database:
dbt run --project-dir banking_warehouse --profiles-dir banking_warehouse/profiles
```

`dbt run` writes models; only run it against the intended database. Empty new raw tables are valid infrastructure, but the financial-not-empty data test is expected to fail until financial data is loaded. `dbt snapshot` also writes data. The manual financial refresh script and `main.py` contact FDIC and write data; they are not part of infrastructure verification.

## Airflow (optional, separate environment)

Airflow is not included in Compose. Install it separately on Python 3.11 using the official version-specific constraints:

```sh
python3.11 -m venv .venv-airflow
. .venv-airflow/bin/activate
python -m pip install -r requirements-airflow.txt --constraint https://raw.githubusercontent.com/apache/airflow/constraints-3.0.6/constraints-3.11.txt
```

Configure Airflow using its own documented setup, point its DAG folder to `airflow/dags`, and export the same database variables to its scheduler and task processes. Set `PROJECT_DIR` if DAGs are copied outside the repository. Set `PIPELINE_PYTHON` and `DBT_COMMAND` to the pipeline environment's executable paths when Airflow runs in its separate environment; defaults use commands on `PATH`. DAGs use the repository dbt profile. The DAGs perform ingestion or warehouse writes when triggered, and are not required for Phase 1 verification.

## FDIC operations

See [the ingestion guide and field dictionary](FDIC.md) before running ingestion. The optional Docker integration suite uses a disposable database. Run it with `TEST_DOCKER=1 python -m pytest -q`. No test collected by pytest contacts FDIC.

[Historical FDIC profile and reconciliation](docs/history/README.md) · [Resume and reproduce](docs/history/operations.md)

[Phase 3 warehouse, financial definitions, validation and isolated build](docs/phase3/README.md)

[Financial validation and sensitivity](docs/phase31/validation.md) · [Local release and rollback guide](docs/phase31/operations.md)

[Phase 4 macroeconomic integration and operations](docs/phase4/README.md) · [Initial economic analysis](docs/phase4/analysis.md)

[Phase 5 Airflow architecture, operating commands, monitoring and incident recovery](docs/phase5/README.md). The supported local runtime is scripts/airflow-local. Earlier manual DAG examples are archived outside its active DAG folder.

[Phase 6.1 research panel, statistical exhibits and reproduction guide](docs/phase61/README.md)

[Phase 6.2 panel econometrics, empirical results and replication](docs/phase62/README.md)

[Phase 6.2B final robustness assessment and predictive dataset](docs/phase62b/README.md)

[Phase 6.3 predictive results](research/phase63_report.md) · [Candidate cards and evaluation protocol](docs/phase63/README.md)

[Phase 6.4 final reserved evaluation and replay](docs/phase64/README.md)
