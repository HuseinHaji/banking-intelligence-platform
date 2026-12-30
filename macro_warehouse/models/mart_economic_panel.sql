select report_date,coalesce(asset_band,'all') as size_group,count(*) banks,
 count(roa_pct) roa_n,count(noncurrent_pct) npl_n,count(reported_nim_pct) nim_n,
 avg(roa_pct) roa,avg(noncurrent_pct) npl,avg(reported_nim_pct) nim,
 sum(total_assets) assets,sum(real_assets_2015q1) real_assets,
 max(funds) funds,max(unemployment) unemployment,max(inflation_pct) inflation,
 max(gdp_qoq_pct) gdp_growth,max(spread) spread,max(inversion_pct) inversion_pct
from {{ ref('mart_bank_macro') }} where population='insured_candidate'
group by grouping sets ((report_date),(report_date,asset_band))
