with dates as (
 select *, lag(quarter_id) over(order by report_date) as prev from {{ ref('dim_reporting_date') }}
)
select report_date from dates where quarter_id-prev<>1 or
 report_date<>(quarter_start+interval '3 months - 1 day')::date
union all
select report_date from {{ ref('fct_bank_financials') }}
where quarter>1 and consecutive is not true and (false
{% for c in flows() %} or {{c}}_q is not null {% endfor %})
