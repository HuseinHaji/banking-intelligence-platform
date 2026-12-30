with actual as (
 select * from {{ ref('mart_bank_macro') }}
 union all select * from {{ ref('mart_bank_macro_asof') }}
), expected as (
 select b.cert,b.report_date,b.total_assets,b.total_deposits,b.net_income_ytd,v.run_id
 from {{ source('banking','mart_bank_kpis') }} b cross join {{ ref('int_macro_vintages') }} v
 where v.vintage is null or b.report_date<=v.vintage
), differences as (
 (select * from expected except all select cert,report_date,total_assets,total_deposits,net_income_ytd,run_id from actual)
 union all
 (select cert,report_date,total_assets,total_deposits,net_income_ytd,run_id from actual except all select * from expected)
)
select cert from differences
union all select cert from actual group by run_id,cert,report_date having count(*)<>1
union all select null where not exists(select from {{ ref('mart_bank_macro') }})
