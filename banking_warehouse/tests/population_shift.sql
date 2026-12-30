{{ config(severity='warn') }}
with x as (select *,lag(banks) over(order by report_date) as prev from {{ ref('mart_quality') }})
select * from x where abs(banks-prev)>0.05*prev
