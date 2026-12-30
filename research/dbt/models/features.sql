{{ config(materialized='table') }}
with seq as (
 select *, quarter_id-row_number() over(partition by cert order by report_date) as spell
 from {{ ref('panel') }}
)
select *,
 count(*) over w as consecutive_n,
 {% for c in ['roa_pct','roe_pct','reported_nim_pct','noncurrent_pct','efficiency_pct','net_loans_deposits_pct','equity_to_assets_pct','cet1_pct','chargeoff_pct','funds','spread','unemployment','inflation_pct','gdp_qoq_pct'] %}
 lag({{c}}) over w as lag_{{c}},
 case when count({{c}}) over f=4 then avg({{c}}) over f end as mean4_{{c}},
 {% endfor %}
 {% for c in ['funds','spread','unemployment','inflation_pct','gdp_qoq_pct'] %}
 log_assets*{{c}} as size_x_{{c}},
 {% endfor %}
 case when count(roa_pct) over f=4 then stddev_samp(roa_pct) over f end as sd4_roa,
 roa_pct-lag(roa_pct) over w as change_roa,
 noncurrent_pct-lag(noncurrent_pct) over w as change_noncurrent
from seq
window w as (partition by cert,spell order by report_date),
 f as (w rows between 3 preceding and current row)
