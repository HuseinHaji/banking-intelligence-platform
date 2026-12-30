{{ config(materialized='table') }}
with pivoted as (
 select run_id,vintage,report_date,bool_and(complete) as all_available,
 {% for code,col in [('FEDFUNDS','funds'),('CPIAUCSL','cpi'),('UNRATE','unemployment'),('GDPC1','gdp'),('T10Y2Y','spread')] %}
 max(mean_value) filter(where code='{{code}}' and complete) as {{col}},
 {% endfor %}
 max(last_value) filter(where code='FEDFUNDS' and complete) funds_end,
 max(last_value) filter(where code='T10Y2Y' and complete) spread_end,
 max(observed) filter(where code='T10Y2Y') trading_days,
 max(inverted) filter(where code='T10Y2Y' and complete) inverted_days
 from {{ ref('int_macro_quarterly') }} group by 1,2,3
), rates as (
 select *,100*(funds-lag(funds) over w) funds_change_bp,
 unemployment-lag(unemployment) over w unrate_change_pp,
 unemployment-lag(unemployment,4) over w unrate_yoy_pp,
 100*(cpi/lag(cpi,4) over w-1) inflation_pct,
 100*(gdp/lag(gdp) over w-1) gdp_qoq_pct,
 100*(power(gdp/lag(gdp) over w,4)-1) gdp_annualized_pct,
 100*(gdp/lag(gdp,4) over w-1) gdp_yoy_pct,
 100.0*inverted_days/nullif(trading_days,0) inversion_pct,
 max(cpi) filter(where report_date=date '2015-03-31') over(partition by run_id) reference_cpi
 from pivoted window w as(partition by run_id order by report_date)
)
select *
{% for n in [1,2,4] %}
{% for c in ['funds','unemployment','cpi','gdp','spread','funds_change_bp','inflation_pct','gdp_qoq_pct','inversion_pct','all_available'] %}
,lag({{c}},{{n}}) over w as {{c}}_lag{{n}}
{% endfor %}
{% endfor %}
from rates window w as(partition by run_id order by report_date)
