{{ config(materialized='table') }}

SELECT DISTINCT

    report_date,
    date_trunc('quarter',report_date)::date as quarter_start,
    extract(year from report_date)::int * 4 + extract(quarter from report_date)::int as quarter_id,

    EXTRACT(YEAR FROM report_date)::INTEGER AS year,

    EXTRACT(QUARTER FROM report_date)::INTEGER AS quarter,

    EXTRACT(YEAR FROM report_date)::INTEGER::TEXT
        || '-Q' ||
    EXTRACT(QUARTER FROM report_date)::INTEGER::TEXT
        AS year_quarter

FROM {{ ref('int_latest_bank_financials') }}

WHERE report_date IS NOT NULL