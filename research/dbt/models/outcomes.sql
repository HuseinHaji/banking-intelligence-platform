{{ config(materialized='view') }}
with future as (
 select cert,report_date,split,roa_pct,noncurrent_pct,
 lead(report_date) over w as outcome_date,
 lead(roa_pct) over w as next_roa,
 lead(reported_nim_pct) over w as next_nim,
 lead(noncurrent_pct) over w as next_noncurrent
 from {{ ref('features') }}
 window w as (partition by cert,spell,split order by report_date)
)
select cert,report_date,split,outcome_date,next_roa,next_nim,next_noncurrent,
 {% for bp in [10,25,50] %}
 next_roa-roa_pct <= -{{bp}}/100.0 as profit_down_{{bp}},
 next_noncurrent-noncurrent_pct >= {{bp}}/100.0 as quality_down_{{bp}},
 case when next_roa-roa_pct is not null and next_noncurrent-noncurrent_pct is not null
 then next_roa-roa_pct <= -{{bp}}/100.0 and next_noncurrent-noncurrent_pct >= {{bp}}/100.0 end as both_{{bp}}{{ "," if not loop.last }}
 {% endfor %}
from future
