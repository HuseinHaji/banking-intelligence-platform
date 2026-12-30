select cert,report_date from {{ ref('mart_bank_kpis') }} where false
{% for k,d in [('roa_pct','avg_assets'),('roe_pct','avg_equity'),('efficiency_pct','efficiency_income'),
('chargeoff_pct','gross_avg'),('noncurrent_pct','gross_adjusted'),('net_loans_deposits_pct','total_deposits'),
('provision_assets_pct','avg_assets'),('deposit_to_assets_pct','total_assets'),('equity_to_assets_pct','total_assets')] %}
or (coalesce({{d}},0)<=0 and {{k}} is not null)
{% endfor %}
