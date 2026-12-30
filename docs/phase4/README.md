# FRED and ALFRED integration

The development build uses PostgreSQL p4_input for append-only retrievals and p4_dev for dbt. Its separate project reads p31_candidate. It never writes financial models. [Quarterly panel](panel.csv) and [coverage by snapshot](coverage.csv) record the December 29, 2026 run. See [analysis](analysis.md).

```mermaid
flowchart LR
  FRED --> Runs[Snapshot ledger and native observations]
  ALFRED --> Runs
  Runs --> Vintage[Latest successful run per exact cutoff]
  Vintage --> Fact[Native macro fact]
  Fact --> Calendar[Quarter calendar and coverage]
  Calendar --> Macro[Quarterly macro mart]
  Governance[Phase 3.1 preferred measures] --> Bank[Bank quarter]
  Macro --> Latest[Latest context]
  Bank --> Latest
  Bank --> Historical[Historical macro context]
  Macro --> Historical
  Latest --> Panel[Quarter and size groups]
```

## Source contracts

|Series and owner|Native definition|Quarter calculation|
|---|---|---|
|[FEDFUNDS](https://fred.stlouisfed.org/series/FEDFUNDS), Federal Reserve Board|Monthly effective federal funds rate, percent, NSA|Mean of three monthly rates, final monthly rate and 100 times the change in mean percentage points for basis points. The end measure is not a daily fixing.|
|[UNRATE](https://fred.stlouisfed.org/series/UNRATE), BLS|Monthly civilian unemployment rate, percent, SA|Mean and differences against one and four quarters ago in percentage points.|
|[CPIAUCSL](https://fred.stlouisfed.org/series/CPIAUCSL), BLS|Monthly US urban consumer price index, 1982–84=100, SA|Mean index. Inflation is 100 × (index / index four quarters earlier − 1). Real assets in USD thousands equal nominal assets × 2015 Q1 mean CPI / current mean CPI within the same vintage.|
|[GDPC1](https://fred.stlouisfed.org/series/GDPC1), BEA|Quarterly real GDP, billions of chained 2017 dollars, seasonally adjusted annual rate|Use the reported level directly. With consecutive ratio r, growth is 100 × (r − 1), annualized growth 100 × (r⁴ − 1). Annual comparison uses the four-quarter ratio. Earlier vintage base years may differ.|
|[T10Y2Y](https://fred.stlouisfed.org/series/T10Y2Y), St. Louis Fed|Daily 10-year minus 2-year Treasury constant maturity yield, NSA, percentage points|Mean and last nonmissing spread. Inversions are strictly negative observations divided by observed days, multiplied by 100. No holiday filling.|

SA means seasonally adjusted and NSA means unadjusted. Closed quarters require three monthly values or one quarterly value. Daily coverage requires at least 55 observed days and a final observation within seven calendar days of quarter-end. This operational floor allows holiday closures but cannot detect every missing session. Partial periods retain counts, with metrics suppressed. Calendar rows for missing periods prevent lag windows jumping gaps. Missing October 2025 [CPS](https://www.bls.gov/cps/seasonal-adjustment-methodology.htm) and [CPI](https://www.bls.gov/cpi/additional-resources/2025-federal-government-shutdown-impact-cpi-faq.htm) observations reflect the federal funding lapse. No interpolation. Q4 2025 CPI and unemployment averages, dependent differences and real assets remain null.

## Vintage semantics and quality

[FRED real-time periods](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html) distinguish what was known at a date from the period measured. A null vintage means the current revised extract. A dated ALFRED response must have the requested vintage in its column label. Use an exact vintage filter, never the latest vintage to fill an earlier cutoff. Observation dates are period labels. A snapshot establishes availability by its cutoff, not the original publication day or precise revision timestamp. Retrieval timestamps are separate. Optional v2 last_updated describes a series, not each observation. Repeated retrievals preserve prior values by run ID and latest successful completion wins within a cutoff. No first-release or full revision ledger is inferred. Multiple historical runs require filtering vintage before aggregating. Date-specific snapshots can include revisions to earlier periods. For a rolling simulation retrieve an exact snapshot for each decision date. The bank side remains subsequently assembled FDIC history and is not point-in-time. No joint backtest is certified.

All five series publish together. Invalid dates, duplicate keys, invalid numeric data, projected metadata drift in v2, unexpected vintage headers and count mismatches fail loading. The ledger records failed attempts separately. Critical dbt controls compare series counts, dates, frequencies, selected revisions, conversion arithmetic, exact calendar lags and bank grain with financial values in both directions. Incomplete quarters warn. Counts from exports describe received rows, not independent proof of source completeness. Staging preserves blank and dot representations. p4_dev.mart_macro_quality reports per-series availability. all_available concerns levels, not every derived lag.

## Operations

Start in the repository root with the historical project and Phase 3.1 candidate available. The migration is already applied here.

```sh
source .venv-history/bin/activate
set -a
source .env.history
set +a
docker compose --env-file .env.history up -d --wait
docker compose --env-file .env.history exec -T postgres sh -c 'psql -1 -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < infrastructure/postgres/004_macro.sql
python -m banking_pipeline.fred
python -m banking_pipeline.fred --as-of 2025-12-31
dbt build --project-dir macro_warehouse --profiles-dir macro_warehouse
dbt docs generate --project-dir macro_warehouse --profiles-dir macro_warehouse
TEST_DOCKER=1 DBT_TARGET_PATH=/tmp/bip-p4-tests python -m pytest -q
```

Default live sources are official FRED and ALFRED graph CSV exports. To verify the optional [v2 API](https://fred.stlouisfed.org/docs/api/fred/v2/release_observations.html), obtain a personal [FRED key](https://fred.stlouisfed.org/docs/api/fred/v2/api_key.html) and run in zsh with terminal tracing off:

```sh
read -rs 'FRED_API_KEY?FRED key: '
export FRED_API_KEY
python -m banking_pipeline.fred --api
unset FRED_API_KEY
dbt build --project-dir macro_warehouse --profiles-dir macro_warehouse
```

V2 uses bearer authentication and cursor pagination over full releases, potentially much larger than the CSV path. Only selected series are stored. No credential is sent on the public export path. Check p4_input.runs for status, loaded, started, finished and sanitized error type. Retry failed runs with the same command. Interrupted running entries are ineligible and can be investigated by ID. Serialize runs and builds. Do not query financial sums across multiple cutoffs or mix a newly loaded macro view with old materialized downstream models during a rebuild.
