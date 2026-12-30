{{ config(materialized='view') }}

SELECT
    ingestion_run_id,
    row_number,

    NULLIF(payload -> 'data' ->> 'CERT', '')::BIGINT
        AS cert,

    NULLIF(TRIM(payload -> 'data' ->> 'NAME'), '')
        AS bank_name,

    NULLIF(TRIM(payload -> 'data' ->> 'CITY'), '')
        AS city,

    NULLIF(UPPER(TRIM(payload -> 'data' ->> 'STALP')), '')
        AS state,

    ingested_at

FROM {{ source('fdic', 'bank_institutions') }}