# Resume the 2015–2026 historical extraction

Use the repository root, Docker Desktop and Python 3.11. The local ignored .env.history points to the banking-history Compose project on loopback port 55496. Keep this file with the local installation. The existing volume is banking-history_postgres_data. Do not initialize a new password against an existing volume.

For a separate fresh clone, copy .env.example to a new .env.history only if absent, choose an unused project name and port, and supply a unique password. Set COMPOSE_PROJECT_NAME, both host ports, POSTGRES_DB, POSTGRES_USER and DBT_SCHEMA. New volumes run 001_raw.sql and 002_runs.sql automatically.

```sh
python3.11 -m venv .venv-history
source .venv-history/bin/activate
python -m pip install -r requirements-lock.txt
set -a
source .env.history
set +a
docker compose --env-file .env.history up -d --wait
python -m scripts.check_connection
python -m banking_pipeline.backfill_financials status
python main.py --batch 5000 --resume
python -m banking_pipeline.backfill_financials backfill --start 2015-03-31 --end 2026-09-30 --batch 7500 --resume
dbt run --project-dir banking_warehouse --profiles-dir banking_warehouse/profiles
dbt snapshot --project-dir banking_warehouse --profiles-dir banking_warehouse/profiles
dbt test --project-dir banking_warehouse --profiles-dir banking_warehouse/profiles
python -m scripts.profile_history --end 2026-09-30
TEST_DOCKER=1 python -m pytest -q
```

Resume skips previously successful periods. A new clone may receive revised FDIC values. The profile script regenerates the four CSV tables in this directory. The narrative describes the original run. Quarterly amounts are in thousands of USD. Gaps are measured between observations of the same certificate. First and last appearances are censored at the boundaries and are not confirmed openings or closures.
