{% macro context(predicate) %}
select b.cert,b.population,b.asset_band,b.total_assets,b.total_deposits,b.net_income_ytd,
 b.reported_nim_pct,b.noncurrent_pct,b.income_q,b.roa_pct,b.roe_pct,b.chargeoff_pct,
 b.total_assets*m.reference_cpi/nullif(m.cpi,0) as real_assets_2015q1,m.*
from {{ ref('int_governed_bank') }} b
join {{ ref('mart_macro_quarterly') }} m using(report_date)
where {{predicate}}
{% endmacro %}
