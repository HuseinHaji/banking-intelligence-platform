{{ config(materialized='table') }}
with preferred as (
 select cert,report_date,
 max(preferred) filter(where metric='income') income_q,
 max(preferred) filter(where metric='roa') roa_pct,
 max(preferred) filter(where metric='roe') roe_pct,
 max(preferred) filter(where metric='chargeoff') chargeoff_pct
 from {{ source('banking','mart_validation') }} group by 1,2
)
select k.cert,k.report_date,k.population,k.asset_band,k.total_assets,k.total_deposits,
 k.net_income_ytd,k.reported_nim_pct,k.noncurrent_pct,p.income_q,p.roa_pct,p.roe_pct,p.chargeoff_pct
from {{ source('banking','mart_bank_kpis') }} k join preferred p using(cert,report_date)
