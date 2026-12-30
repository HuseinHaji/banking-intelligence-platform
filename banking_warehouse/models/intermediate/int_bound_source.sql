{{ config(materialized='table') }}
select f.cert,f.report_date,f.ingestion_run_id,
       case when r.payload->'data' ? 'INSFDIC' then r.payload->'data'
            when b.run_id is not null then s.d end as d,
       case when r.payload->'data' ? 'INSFDIC' then 'same_payload'
            when b.run_id is not null then 'legacy_partial' else 'unbound' end as binding
from {{ ref('int_latest_bank_financials') }} f
join {{ source('fdic','bank_financials') }} r
  on r.ingestion_run_id=f.ingestion_run_id and r.row_number=f.row_number
left join {{ source('historical','legacy_binding') }} b
  on b.period=f.report_date and b.run_id=f.ingestion_run_id
left join {{ source('historical','supplement') }} s using(cert,report_date)
