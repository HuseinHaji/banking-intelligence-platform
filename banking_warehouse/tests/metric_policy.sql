select cert,report_date,metric from {{ ref('mart_validation') }}
where preferred is distinct from official or discrepancy is distinct from (absolute_difference>tolerance)
