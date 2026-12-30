SELECT
    ingestion_run_id,
    cert,
    report_date,
    COUNT(*) AS occurrences

FROM {{ ref('stg_bank_financials') }}

GROUP BY
    ingestion_run_id,
    cert,
    report_date

HAVING COUNT(*) > 1