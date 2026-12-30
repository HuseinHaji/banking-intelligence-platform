# Local operations and recovery

The supported runtime is Python 3.11 on macOS ARM64. The scheduler uses Apache Airflow 3.0.6 in .venv-orchestrator and runs each stage in .venv-history. See the [versioned quick start](https://airflow.apache.org/docs/apache-airflow/3.0.6/start.html) and [DAG test guide](https://airflow.apache.org/docs/apache-airflow/3.0.6/core-concepts/debug.html). The private .airflow-local directory holds standalone SQLite metadata, local authentication, service output and task logs. Use one operator and one machine. Do not share that directory or the environment file.

```mermaid
flowchart TD
 H[Health] --> I[Institution check] --> F[FDIC discovery or quarter range]
 F --> E[Economic check] --> V[ALFRED cutoff] --> R[Reconcile and record source revisions]
 R --> D[Financial dbt build] --> M[Macro dbt build and integrated marts]
 M --> G[Financial and economic gates] --> P[Optional preview] --> S[Execution summary]
 G -. blocking exception .-> A[Airflow task log and ops.alert]
```

Only orchestration/dags is active. The original demonstration DAGs remain outside that directory. The DAG uses the default all-success dependency rule. No terminal task clears an upstream failure. One active run, one active task, and a PostgreSQL session lock serialize task execution. Direct administrative dbt or source commands must not compete with this workflow. Standalone metadata is separate from project PostgreSQL. Do not start a second scheduler or run dags test alongside scheduled runs.

## Setup and startup

From the repository root, for a new machine with the historical project configured:

```sh
python3.11 -m venv .venv-history
.venv-history/bin/python -m pip install -r requirements-lock.txt
python3.11 -m venv .venv-orchestrator
.venv-orchestrator/bin/python -m pip install -r requirements-airflow.txt --constraint https://raw.githubusercontent.com/apache/airflow/constraints-3.0.6/constraints-3.11.txt
docker compose --env-file .env.history up -d --wait
docker compose --env-file .env.history exec -T postgres sh -c 'psql -1 -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < infrastructure/postgres/005_ops.sql
scripts/airflow-local db migrate
scripts/airflow-local dags list-import-errors --local
scripts/airflow-local start
```

The existing installation already has the environments and migration. Start in the foreground. In a second terminal run:

```sh
scripts/airflow-local health
scripts/airflow-local dags list
scripts/airflow-local dags unpause banking_platform
scripts/airflow-local dags trigger banking_platform -c '{"mode":"rebuild"}'
scripts/airflow-local dags list-runs banking_platform
```

Open [local Airflow](http://127.0.0.1:18080). Use operator and its generated password from .airflow-local/simple_auth_manager_passwords.json.generated, viewed privately. Do not paste credentials or service logs into reports. Health must show a healthy API metadata connection, scheduler, processor and triggerer. Startup may take several seconds. Missing Graphviz affects visual CLI rendering only. If the DAG is absent, verify PROJECT_DIR, the configured DAG directory and import errors. If the UI port is occupied, stop the conflicting local service before startup. Use the UI grid to inspect attempts and task logs.

After active runs finish, pause with `scripts/airflow-local dags pause banking_platform`, then Ctrl-C in the foreground terminal. PostgreSQL remains running. To stop it separately, use `docker compose --env-file .env.history stop`. Retain the volume.

## Manual operations

```sh
scripts/airflow-local dags trigger banking_platform -c '{"mode":"check"}'
scripts/airflow-local dags trigger banking_platform -c '{"mode":"backfill","start":"2025-03-31","end":"2025-12-31"}'
scripts/airflow-local dags trigger banking_platform -c '{"mode":"refresh","start":"2025-12-31"}'
scripts/airflow-local dags trigger banking_platform -c '{"mode":"vintage","start":"2020-06-30"}'
scripts/airflow-local dags trigger banking_platform -c '{"mode":"rebuild","preview":true}'
```

Rebuild only checks stored inputs and runs transformations. Backfill fills missing quarter ends inclusively. Refresh deliberately creates new combined raw revisions. Even one quarter requires its exact calendar end. Vintage requests an exact cutoff, skips stored successes and retains prior dates indefinitely. Rebuilds always execute both dbt projects for verification, even when downloads are skipped. The FDIC base records and supplemental fields share the same response for new loads. Existing legacy bindings retain their partial assurance.

## Scheduling

Default BANK_CRON is unset, catchup is false and DAG creation is paused. To opt in after testing, start with `BANK_CRON='15 18 * * *' scripts/airflow-local start` and unpause. This is UTC. The policy uses the Airflow logical date, which can differ from wall time by a schedule interval. Inspect it before changing schedules. With the default check mode:

- Weekdays check current economic data. One successful current retrieval per database day suffices. Public CSV is default. BANK_FRED_API=1 selects the unverified live authenticated v2 route with FRED_API_KEY supplied privately.
- BANK_WEEKDAY=0 means Monday. The directory refreshes on that day and the FDIC latest-period probe only advances through published quarters. The first such weekday in every third calendar month refreshes the prior frontier for revisions. BANK_REVISION_MONTHS controls the calendar month modulus. Older periods require manual refresh.
- BANK_SNAPSHOT_DAY=1 retains the previous month-end ALFRED information set. Use 1–28. Missing cutoffs after downtime require explicit vintage triggers.
- BANK_RETRIES=2, BANK_DELAY=60 seconds and BANK_TIMEOUT=60 minutes apply per task with exponential backoff. Split large historical ranges. No automatic release. Set preview only on an explicit manual trigger.

## Monitoring dictionary

Use the following connection in a second terminal.

```sh
docker compose --env-file .env.history exec postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

```sql
select * from ops.pipeline_history order by started desc;
select * from ops.execution order by id desc limit 25;
select * from ops.reliability;
select * from ops.freshness;
select * from ops.availability order by id desc;
select * from ops.coverage order by period;
select * from ops.quality order by run desc;
select * from ops.incidents order by id desc;
select * from ops.alert order by created desc;
select * from ops.publications;
```

ops.attempt is one execution attempt with DAG, run, task, try, timestamps, status, error class, JSON detail and optional version. ops.link relates each source attempt to FDIC UUIDs or FRED run IDs. ops.execution expands one row per link, so use ops.attempt for durations. Unknown counts stay null, including FRED rejection counts. ops.pipeline_history uses the latest attempt per task. ops.reliability reports success per attempt. ops.availability shows last actual source observations by series and vintage. ops.quality includes dbt invocation IDs and warning names. See p5_finance.mart_monitor and p5_macro.mart_macro_quality for affected records and partial periods.

Freshness alerts use four days for economic retrieval, nine for the directory, 160 days since a published FDIC period and 40 days since a vintage retrieval. These are local review thresholds, not source guarantees. Check individual vintage dates too. A successful latest-period probe returning no change is informational. Missing levels, holidays and source delays do not by themselves mean failed ingestion. There is no full holiday calendar. Historical cutoffs concern economic availability only, never original FDIC filing availability.

## Incidents and rollback

- Connection failures before metadata is reachable appear only in Airflow. Verify Docker health, port and local environment. Review local service output privately. Database-reachable failures record a sanitized exception class and a critical notification. ops.alert is the local outbox for an optional future email or webhook consumer. No sender runs.
- A disconnected FRED writer loses its session lock. The next FRED load marks abandoned running entries failed under that same lock. FDIC recovers at the affected period. Retry the relevant source mode, then rebuild. Never delete ledger history. A running source blocks reconciliation.
- Review failed tests in logs/p5_finance and logs/p5_macro. Correct the cause and start a fresh rebuild if the source watermark changed. A cleared successful task in the same run is a no-op. Use a new run for intentional changes. Airflow timeouts can leave interrupted attempts, which are marked failed on the next stage.
- Publication requires successful reconciliation, financial and macro builds and validation against unchanged ledger frontiers. Financial schema compatibility, sums and row counts use the previous release checks. Integrated financial values are compared in both directions. Macro source counts and five-series coverage are checked. Snapshot versions are materialized separately. The preview switch is transactional. Keep enough free space for each retained version. No production switch or automatic cleanup exists.
- Read `select * from p5_preview.history order by applied desc;` after a preview exists. To restore an earlier published preview use the commands below with a version from that table. Pause first and wait for idle. An incompatible signature or unknown version aborts the transaction.

```sh
set -a
source .env.history
set +a
.venv-history/bin/python -m scripts.platform_run rollback PREVIOUS_VERSION
```

## Verification

With standalone stopped:

```sh
BANK_RETRIES=0 scripts/airflow-local dags test banking_platform 2026-12-27 -c '{"mode":"rebuild"}'
.venv-history/bin/python -m scripts.test_airflow
TEST_DOCKER=1 DBT_TARGET_PATH=/tmp/bip-p5-tests .venv-history/bin/python -m pytest -q
```

The fault harness uses temporary Airflow metadata and a simulated subprocess boundary. The Docker suite separately exercises application failures, real dbt tests, repeated ingestion and integrated preview publication and rollback. No credentials or external notifications are required by the harness.
