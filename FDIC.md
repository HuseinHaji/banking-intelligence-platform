# BankFind ingestion

Follow README setup first. Use a fresh Compose project and unused port. New volumes apply both SQL files automatically. For an existing compatible Phase 1 database, review and explicitly apply the additive migration once against the intended project. No legacy rows are updated.

```sh
docker compose -p "$COMPOSE_PROJECT_NAME" exec -T postgres sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < infrastructure/postgres/002_runs.sql
```

With the pipeline environment active and database variables exported, run from the project root.

```sh
python main.py --batch 1000 --rate 1 --timeout 60
python -m banking_pipeline.backfill_financials quarter --report-date 2025-12-31 --dry-run
python -m banking_pipeline.backfill_financials quarter --report-date 2025-12-31
python -m banking_pipeline.backfill_financials quarter --report-date 2025-12-31 --refresh
python -m banking_pipeline.backfill_financials status
```

Dry runs contact FDIC and validate every page without connecting to PostgreSQL. Rate is requests per second per process. Timeout is in seconds per request operation. Status prints run ID, endpoint, period, status, expected, retrieved, rejected, loaded, elapsed and error. The financial commands default to resume. Institutions default to refresh. Use --refresh to deliberately retain another version.

## Historical operation pending approval

```sh
python -m banking_pipeline.backfill_financials backfill --start 2015-03-31
python -m banking_pipeline.backfill_financials backfill --start 2015-03-31 --resume
python -m banking_pipeline.backfill_financials backfill --start 2025-03-31 --end 2025-12-31 --refresh
```

Both boundaries are inclusive quarter ends. Omitting the end probes the highest REPDTE. A published period may still be preliminary. No current institution list or fixed cohort restricts reporting banks. Historical exits remain eligible where FDIC retains reports. Missing filings, mergers, corrected records and changing eligibility can bias trends. Never require a current institution match to include a historical bank. The institution directory itself is unfiltered.

Each period is fetched in memory. BankFind offset pages sorted by CERT must reconcile to stable meta.total with unique keys. There is no source snapshot token, so simultaneous revisions could evade count checks. Invalid records abort the entire run. Rejected counts measure detected invalid rows before the first failure. Missing optional fields are counted and logged. An absent projected column across the entire extract fails closed and needs review for historical availability.

A session advisory lock serializes each period. A disconnected writer can leave running metadata until the next attempt marks it interrupted. Resume skips a latest successful run and restarts failed quarters from offset zero. COPY, count verification and publication commit together. Raw JSONB preserves returned record values, without byte formatting. Failed payloads are rolled back. After loading, run dbt run as documented in README. The financial intermediate selects the highest successful revision per period and falls back to legacy bank-level selection only for unmanaged dates. The fact rebuilds as a table so removals propagate. Additional variables remain in raw for later modelling.

## Field dictionary

[BankFind API specification](https://api.fdic.gov/banks/docs/swagger.yaml), [financial schema](https://api.fdic.gov/banks/docs/risview_properties.yaml), [institution schema](https://api.fdic.gov/banks/docs/institution_properties.yaml) and [FFIEC Call Report schedules RI, RI-B and RC](https://www.ffiec.gov/sites/default/files/data/reporting-forms/FFIEC031_202606_f.pdf) provide the field labels and reporting conventions. All financial observations are quarterly. Monetary amounts use thousands of USD under Call Report conventions. YTD flows accumulate from January and must not be summed across quarters. No standalone quarterly flows are derived. Historical field mappings and source-specific exceptions require period-level verification.

| Code | Meaning | Measurement |
|---|---|---|
| CERT | FDIC certificate number | Integer identifier |
| REPDTE | Last day of reporting period | Date |
| ASSET | Total assets | Stock |
| LIAB | Total liabilities | Stock |
| EQTOT | Equity capital | Stock |
| DEP | Deposits | Stock |
| LNLSNET | Net loans and leases | Stock |
| NCLNLS | Noncurrent loans and leases, a delinquency measure | Stock |
| NETINC | Net income | YTD flow |
| INTINC | Interest income | YTD flow |
| EINTEXP | Interest expense | YTD flow |
| NONII | Noninterest income | YTD flow |
| NONIX | Noninterest expense | YTD flow |
| ELNATR | Credit loss provisions, potentially broader than loans | YTD flow |
| NTLNLS | Loan and lease net charge-offs | YTD flow |
| RBCT1CER | Reported common equity Tier 1 ratio | Quarter-end percent |

Directory attributes NAME, CITY and STALP are text observed at extraction. Absent or null optional financial values remain unknown. No universal sentinel or reason for missingness is assumed. Zero remains zero. CERT, financial REPDTE and ASSET are required. No ratios are calculated during ingestion.
