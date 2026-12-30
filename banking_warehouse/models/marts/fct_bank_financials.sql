{{ config(materialized='table') }}
select cert, report_date, year, quarter, quarter_id, ingestion_run_id, ingested_at,
       total_assets,total_liabilities,total_equity,total_deposits,net_loans,noncurrent_loans,cet1_pct,
       consecutive, gap_after,
       {% for col in flows() %}
       {{ col }}_ytd,
       {{ quarter_flow(col ~ '_ytd','prior_' ~ col,'report_date','consecutive') }} as {{ col }}_q,
       {% endfor %}
       case when consecutive then (total_assets+prior_assets)/2 end as avg_assets,
       case when consecutive then (total_equity+prior_equity)/2 end as avg_equity,
       case when total_assets < 1000000 then '1: <1B'
            when total_assets < 10000000 then '2: 1-10B'
            when total_assets < 100000000 then '3: 10-100B' else '4: >=100B' end as asset_band,
       attributes->>'BKCLASS' as bank_class,
       (attributes->>'INSFDIC')::int as insured,
       case when attributes->>'INSFDIC'='0' then 'uninsured'
            when attributes->>'BKCLASS'='OI' then 'foreign_branch'
            when attributes->>'INSFDIC'='1' and attributes->>'ACTIVE'='1'
             and attributes->>'BKCLASS' in ('N','NM','SM','SB','SI','SL') then 'insured_candidate'
            else 'unknown' end as population,
       (attributes->>'LNLSGRJ')::numeric as gross_adjusted,
       case when consecutive then ((attributes->>'LNLSGRJ')::numeric +
           lag((attributes->>'LNLSGRJ')::numeric) over(partition by cert order by report_date))/2 end as gross_avg,
       (attributes->>'NETINCQ')::numeric as reported_income_q,
       (attributes->>'ROAQ')::numeric as reported_roa_pct,
       (attributes->>'ROEQ')::numeric as reported_roe_pct,
       (attributes->>'NTLNLSQR')::numeric as reported_chargeoff_pct,
       (attributes->>'EEFFQ')::numeric as efficiency_expense,
       (attributes->>'IEFFQ')::numeric as efficiency_income,
       (attributes->>'NIMYQ')::numeric as reported_nim_pct
from {{ ref('int_financial_periods') }}
