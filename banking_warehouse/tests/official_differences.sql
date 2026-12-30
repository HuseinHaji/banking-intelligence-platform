{{ config(severity='warn') }}
select * from {{ ref('mart_quality') }}
where income_differences+roa_differences+roe_differences+chargeoff_differences>0
