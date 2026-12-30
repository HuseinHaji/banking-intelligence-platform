{{ config(materialized='view') }}

WITH latest_run AS (

    SELECT ingestion_run_id

    FROM {{ ref('stg_bank_institutions') }}

    GROUP BY ingestion_run_id

    ORDER BY MAX(ingested_at) DESC,
             ingestion_run_id DESC

    LIMIT 1
)

SELECT b.*

FROM {{ ref('stg_bank_institutions') }} b

INNER JOIN latest_run r
    ON b.ingestion_run_id = r.ingestion_run_id