-- No substituted flow or prior balance following a break, including CERT 18342.
select cert,report_date from {{ ref('mart_bank_kpis') }}
where consecutive is false and (avg_assets is not null or total_assets_qoq_pct is not null
 or (quarter>1 and net_income_q is not null))
