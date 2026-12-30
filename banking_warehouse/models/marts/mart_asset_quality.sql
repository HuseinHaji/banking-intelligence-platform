select cert,report_date,noncurrent_loans,noncurrent_pct,net_chargeoffs_q,
       chargeoff_pct,credit_provisions_q,provision_assets_pct
from {{ ref('mart_bank_kpis') }}
