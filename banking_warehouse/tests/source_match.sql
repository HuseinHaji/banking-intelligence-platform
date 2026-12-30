with latest as (
 select distinct on(period) period,run_id from {{ source('fdic','ingestion_runs') }}
 where status='success' and endpoint='financials' order by period,revision desc
), records as (
 select period,run_id,payload->'data' d from latest join {{ source('fdic','bank_financials') }}
 on run_id=ingestion_run_id
)
select f.cert,r.period from records r full join {{ ref('fct_bank_financials') }} f
 on f.cert=(d->>'CERT')::bigint and f.report_date=r.period
where f.cert is null or (r.run_id is null and f.report_date in (select period from latest))
or (r.run_id is not null and (f.ingestion_run_id<>r.run_id
{% for code,col in [('ASSET','total_assets'),('LIAB','total_liabilities'),('DEP','total_deposits'),
('EQTOT','total_equity'),('LNLSNET','net_loans'),('NCLNLS','noncurrent_loans'),('RBCT1CER','cet1_pct'),
('NETINC','net_income_ytd'),('INTINC','interest_income_ytd'),('EINTEXP','interest_expense_ytd'),
('NONII','noninterest_income_ytd'),('NONIX','noninterest_expense_ytd'),('ELNATR','credit_provisions_ytd'),('NTLNLS','net_chargeoffs_ytd')] %}
or (d->>'{{code}}')::numeric is distinct from f.{{col}}
{% endfor %}))
