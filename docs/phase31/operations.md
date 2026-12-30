# Local warehouse release rehearsal

Use the repository root, Docker Desktop and the locked Python 3.11 environment. The historical project must be running. Never point development dbt commands at analytics. The rehearsal CLI targets only p31_candidate and p31_preview.

```sh
source .venv-history/bin/activate
set -a
source .env.history
set +a
export DBT_SCHEMA=p31_candidate
docker compose --env-file .env.history up -d --wait
docker compose --env-file .env.history exec -T postgres sh -c 'psql -1 -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < infrastructure/postgres/003_legacy_binding.sql
TEST_DOCKER=1 DBT_TARGET_PATH=/tmp/bip-p31-tests python -m pytest -q
dbt build --project-dir banking_warehouse --profiles-dir banking_warehouse/profiles --vars '{historical: true}'
dbt docs generate --project-dir banking_warehouse --profiles-dir banking_warehouse/profiles --vars '{historical: true}'
python -m scripts.validation_report
```

The migration is already applied on the historical installation. It pins the old supplement to a period with just one successful original run. Its actual retrieval timestamp is unknown. Historical alignment tests compare keys, assets and YTD income. Additional fields cannot be proven same-vintage. Do not bind a replacement vintage manually.

## Refreshing a filing

```sh
python -m scripts.phase3_source --period 2025-12-31 --refresh
```

This optional command contacts FDIC and appends an entire combined revision. Omit --refresh to skip an already combined period. Omitting --period processes all successfully loaded financial periods. This replaces the old frozen extraction command. It never consults legacy JSON cache files. The raw ledger captures request fields, reporting period, run ID, retrieval start and completion, counts and status. Original and supplemental fields now share a payload and ingestion timestamp. No row-level source filing timestamp is inferred. A failed extraction rolls back before success. Latest successful revision wins. A subsequent base-only run cannot reuse an old supplement. Run combined ingestion before rebuilding. Existing raw versions remain available. Do not run competing refreshes or builds during release.

## Validation and release

mart_monitor records quarter, severity, affected count, change, observations and comparison coverage. Critical checks cover duplicates, nonpositive assets, missing dimension keys, source count mismatch, balance residual above one reporting unit and ingestion preceding the reporting period. The last check tests chronological validity only, not a publication SLA. Quarterly gaps and unpaired or discrepant metrics need separate review in mart_validation. Directory and equity limitations are documented exceptions. CET1 missingness is informational. Review the existing dbt warning results before release.

```sh
python -m scripts.release
docker compose --env-file .env.history exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "select * from p31_preview.history order by id desc"'
python -m scripts.release --rollback PREVIOUS_VERSION_FROM_HISTORY
```

The CLI rebuilds with historical enrichment, rejects failed or skipped resources, compares shared column names and PostgreSQL types against established and preview contracts, checks monthly-end quarter counts and sums of assets and YTD income against latest successful raw runs, and rejects critical monitor findings. Only selected presentation tables are released. Versioned copies and preview view switches commit together with invocation metadata. Rollback switches views to an existing published version. Older versions cost disk space. No automated cleanup, production grants, atomic promotion to analytics, or cross-session build isolation is implemented. Keep the candidate and source stable through the transaction. A rollback incompatible with a later view signature fails atomically.

The disposable pytest rehearsal uses small controlled tables, publishes marker 1, rejects a bad financial total, publishes marker 2, then switches back to 1 and verifies three history entries. The historical candidate was separately validated against real totals. The historical preview was not published.
