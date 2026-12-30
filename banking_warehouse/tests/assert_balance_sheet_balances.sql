SELECT
    cert,
    report_date,
    total_assets,
    total_liabilities,
    total_equity

FROM {{ ref('int_latest_bank_financials') }}

WHERE ABS(
    total_assets
    - total_liabilities
    - total_equity
) > 1