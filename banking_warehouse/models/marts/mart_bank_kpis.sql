{{ config(materialized='table') }}
with history as (
    select f.*,
    {% for c in ['total_assets','total_deposits','net_loans'] %}
      lag({{c}}) over w as prev_{{c}},
      lag({{c}},4) over w as annual_{{c}},
    {% endfor %}
    lag(quarter_id,4) over w = quarter_id-4 as full_year,
    case when count(net_income_q) over last_four = 4
              and min(quarter_id) over last_four = quarter_id-3
         then sum(net_income_q) over last_four end as net_income_ttm
    from {{ ref('fct_bank_financials') }} f
    window w as (partition by cert order by report_date),
           last_four as (w rows between 3 preceding and current row)
)
select h.*, b.directory_match,
       interest_income_q-interest_expense_q as net_interest_income_q,
       {{ pct('net_income_q','avg_assets',400) }} as roa_pct,
       {{ pct('net_income_q','avg_equity',400) }} as roe_pct,
       {{ pct('efficiency_expense','efficiency_income') }} as efficiency_pct,
       {{ pct('noncurrent_loans','gross_adjusted') }} as noncurrent_pct,
       {{ pct('net_chargeoffs_q','gross_avg',400) }} as chargeoff_pct,
       {{ pct('credit_provisions_q','avg_assets',400) }} as provision_assets_pct,
       {{ pct('net_loans','total_deposits') }} as net_loans_deposits_pct,
       round({{ pct('total_equity','total_assets') }},2) as equity_to_assets_pct,
       round({{ pct('total_deposits','total_assets') }},2) as deposit_to_assets_pct
       {% for c in ['total_assets','total_deposits','net_loans'] %}
       ,case when consecutive then {{ pct(c ~ '-prev_' ~ c,'prev_' ~ c) }} end as {{c}}_qoq_pct
       ,case when full_year then {{ pct(c ~ '-annual_' ~ c,'annual_' ~ c) }} end as {{c}}_yoy_pct
       {% endfor %}
from history h join {{ ref('dim_bank') }} b using(cert)
