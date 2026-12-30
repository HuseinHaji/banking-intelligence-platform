{{ config(materialized='view') }}

SELECT
    ingestion_run_id,
    row_number,

    NULLIF(payload -> 'data' ->> 'CERT', '')::BIGINT
        AS cert,

    TO_DATE(
        payload -> 'data' ->> 'REPDTE',
        'YYYYMMDD'
    ) AS report_date,

    NULLIF(payload -> 'data' ->> 'ASSET', '')::NUMERIC
        AS total_assets,

    NULLIF(payload -> 'data' ->> 'LIAB', '')::NUMERIC
        AS total_liabilities,

    NULLIF(payload -> 'data' ->> 'EQTOT', '')::NUMERIC
        AS total_equity,

    NULLIF(payload -> 'data' ->> 'DEP', '')::NUMERIC
        AS total_deposits,

    NULLIF(payload -> 'data' ->> 'NETINC', '')::NUMERIC
        AS net_income_ytd,

    nullif(payload->'data'->>'LNLSNET', '')::numeric as net_loans,
    nullif(payload->'data'->>'NCLNLS', '')::numeric as noncurrent_loans,
    nullif(payload->'data'->>'INTINC', '')::numeric as interest_income_ytd,
    nullif(payload->'data'->>'EINTEXP', '')::numeric as interest_expense_ytd,
    nullif(payload->'data'->>'NONII', '')::numeric as noninterest_income_ytd,
    nullif(payload->'data'->>'NONIX', '')::numeric as noninterest_expense_ytd,
    nullif(payload->'data'->>'ELNATR', '')::numeric as credit_provisions_ytd,
    nullif(payload->'data'->>'NTLNLS', '')::numeric as net_chargeoffs_ytd,
    nullif(payload->'data'->>'RBCT1CER', '')::numeric as cet1_pct,
    ingested_at

FROM {{ source('fdic', 'bank_financials') }}