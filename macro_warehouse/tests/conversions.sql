select m.report_date from {{ ref('mart_macro_quarterly') }} m
{% for n in [1,2,4] %}
left join {{ ref('mart_macro_quarterly') }} p{{n}} on m.run_id=p{{n}}.run_id
 and date_trunc('quarter',m.report_date)-interval '{{3*n}} months'=date_trunc('quarter',p{{n}}.report_date)
{% endfor %}
where m.funds_change_bp is distinct from 100*(m.funds-p1.funds)
 or m.unrate_change_pp is distinct from m.unemployment-p1.unemployment
 or m.inversion_pct not between 0 and 100
{% for n in [1,2,4] %}
{% for c in ['funds','unemployment','spread','gdp','cpi'] %}
 or m.{{c}}_lag{{n}} is distinct from p{{n}}.{{c}}
{% endfor %}
{% endfor %}
