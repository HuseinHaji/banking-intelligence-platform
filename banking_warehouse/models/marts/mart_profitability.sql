select cert,report_date,net_income_q,net_income_ttm,net_interest_income_q,
       roa_pct,roe_pct,efficiency_pct,reported_nim_pct
from {{ ref('mart_bank_kpis') }}
