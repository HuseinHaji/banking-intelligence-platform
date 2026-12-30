{{ config(severity='warn') }}
with q as (
 select *,lag(banks) over(order by report_date) prior from {{ ref('mart_quality') }}
)
select * from q where unmatched>0 or no_cet1>0 or no_equity>0 or gaps_following>0
 or abs(banks-prior)>prior*0.05 or negative_equity>0 or excess_deposits>0
