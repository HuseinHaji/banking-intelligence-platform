with latest as (
 select distinct on (period) period,loaded from {{ source('fdic','ingestion_runs') }}
 where endpoint='financials' and status='success' order by period,revision desc
)
select period from latest left join {{ ref('fct_bank_financials') }} on report_date=period
group by period,loaded having count(cert)<>loaded
