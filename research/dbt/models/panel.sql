{{ config(materialized='table', indexes=[{'columns':['cert','report_date'],'unique':true}]) }}
select k.cert,k.report_date,k.quarter_id,k.population,k.asset_band,k.bank_class,k.directory_match,
 k.population='insured_candidate' as eligible,
 k.total_assets,k.total_deposits,k.total_equity,k.net_loans,k.noncurrent_loans,k.gross_adjusted,
 k.credit_provisions_q,k.cet1_pct,k.efficiency_pct,k.net_loans_deposits_pct,k.equity_to_assets_pct,
 k.net_income_q as calc_income_q,k.roa_pct as calc_roa_pct,k.roe_pct as calc_roe_pct,
 k.chargeoff_pct as calc_chargeoff_pct,k.reported_income_q,k.reported_roa_pct,k.reported_roe_pct,
 k.reported_chargeoff_pct,k.reported_nim_pct,k.noncurrent_pct,
 m.income_q,m.roa_pct,m.roe_pct,m.chargeoff_pct,m.real_assets_2015q1,
 m.run_id,m.funds,m.unemployment,m.inflation_pct,m.gdp_qoq_pct,m.spread,m.cpi,m.funds_change_bp,
 {% for c in ['total_assets','total_deposits','net_loans'] %}
 k.{{c}}_qoq_pct,k.{{c}}_yoy_pct,
 {% endfor %}
 ln(case when k.total_assets>0 then k.total_assets end) as log_assets,
 (m.spread<0)::int as inverted,
 case when k.report_date >= date '2025-01-01' then 'test'
      when k.report_date >= date '2023-01-01' then 'validation' else 'train' end as split
from {{ source('finance','mart_bank_kpis') }} k
join {{ source('macro','mart_bank_macro') }} m using(cert,report_date)
