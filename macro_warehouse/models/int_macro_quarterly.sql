{{ config(materialized='table') }}
with calendar as (
 select v.run_id,v.vintage,(q+interval '3 months - 1 day')::date report_date,
        coalesce(v.vintage,v.finished::date) cutoff
 from {{ ref('int_macro_vintages') }} v
 cross join lateral generate_series(date '2010-01-01',coalesce(v.vintage,v.finished::date),interval '3 months') q
), stats as (
 select run_id,code,(date_trunc('quarter',day)+interval '3 months - 1 day')::date report_date,
        count(*) slots,count(value) observed,avg(value) mean_value,
        max(day) filter(where value is not null) last_day,
        (array_agg(value order by day desc) filter(where value is not null))[1] last_value,
        count(*) filter(where value<0) inverted
 from {{ ref('fct_macro_observations') }} group by 1,2,3
), coverage as (
 select c.*,s.code,coalesce(slots,0) slots,coalesce(observed,0) observed,
        mean_value,last_day,last_value,inverted,
        case s.code when 'T10Y2Y' then 55 when 'GDPC1' then 1 else 3 end minimum
 from calendar c join {{ source('macro','series') }} s using(run_id)
 left join stats a on a.run_id=c.run_id and a.report_date=c.report_date and a.code=s.code
)
select *,report_date<=cutoff and observed>=minimum and
 (code<>'T10Y2Y' or last_day>=report_date-6) as complete
from coverage
