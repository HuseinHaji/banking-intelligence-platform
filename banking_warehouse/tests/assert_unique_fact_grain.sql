SELECT
    cert,
    report_date,
    COUNT(*) AS occurrences

FROM {{ ref('fct_bank_financials') }}

GROUP BY cert, report_date

HAVING COUNT(*) > 1