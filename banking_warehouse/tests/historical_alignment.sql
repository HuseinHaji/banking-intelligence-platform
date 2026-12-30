{% if var('historical',false) %}
select f.cert,f.report_date
from {{ ref('fct_bank_financials') }} f
full join {{ ref('int_bound_source') }} s using(cert,report_date)
where f.cert is null or s.cert is null
 or (s.d->>'ASSET')::numeric is distinct from f.total_assets
 or (s.d->>'NETINC')::numeric is distinct from f.net_income_ytd
{% else %}
select 1 where false
{% endif %}
