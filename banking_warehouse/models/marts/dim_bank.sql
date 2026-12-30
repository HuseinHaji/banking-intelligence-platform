{{ config(materialized='table') }}

WITH bank_ids AS (

    SELECT cert
    FROM {{ ref('int_latest_bank_institutions') }}
    WHERE cert IS NOT NULL

    UNION

    SELECT cert
    FROM {{ ref('int_latest_bank_financials') }}
    WHERE cert IS NOT NULL

)

SELECT
    b.cert,
    i.bank_name,
    i.city,
    i.state,
    i.cert is not null as directory_match,
    h.first_observed, h.last_observed

FROM bank_ids b

LEFT JOIN {{ ref('int_latest_bank_institutions') }} i
    ON b.cert = i.cert
left join (
    select cert, min(report_date) first_observed, max(report_date) last_observed
    from {{ ref('int_latest_bank_financials') }} group by cert
) h on h.cert=b.cert
