SELECT 1 AS empty_dataset

WHERE NOT EXISTS (
    SELECT 1
    FROM {{ ref('stg_bank_financials') }}
)