select cert,year from {{ ref('fct_bank_financials') }}
group by cert,year having false
{% for c in flows() %}
or (count({{c}}_q)=4 and sum({{c}}_q) is distinct from max({{c}}_ytd) filter(where quarter=4))
{% endfor %}
