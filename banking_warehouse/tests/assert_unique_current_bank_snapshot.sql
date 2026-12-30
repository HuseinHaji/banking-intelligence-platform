SELECT
    cert,
    COUNT(*) AS current_versions

FROM {{ ref('snap_bank_attributes') }}

WHERE dbt_valid_to IS NULL

GROUP BY cert

HAVING COUNT(*) > 1