select cert,report_date,total_deposits,net_loans_deposits_pct,deposit_to_assets_pct,
       equity_to_assets_pct,cet1_pct,cet1_pct is not null as cet1_reported
from {{ ref('mart_bank_kpis') }}
