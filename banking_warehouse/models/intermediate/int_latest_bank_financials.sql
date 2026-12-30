{{ config(materialized='view') }}

-- A complete refresh replaces membership as well as amounts. Keep legacy
-- per-bank history only where no managed quarter has been published.
WITH published AS (
    SELECT DISTINCT ON (period) period, run_id
    FROM {{ source('fdic', 'ingestion_runs') }}
    WHERE endpoint = 'financials' AND status = 'success'
    ORDER BY period, revision DESC
)
SELECT DISTINCT ON (f.cert, f.report_date) f.*
FROM {{ ref('stg_bank_financials') }} f
LEFT JOIN published p ON p.period = f.report_date
WHERE p.run_id IS NULL OR f.ingestion_run_id = p.run_id
ORDER BY f.cert, f.report_date, f.ingested_at DESC, f.ingestion_run_id DESC, f.row_number DESC
