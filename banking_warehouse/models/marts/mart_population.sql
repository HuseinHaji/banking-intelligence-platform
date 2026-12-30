with ranked as (
    select *, row_number() over(partition by report_date,population order by total_assets desc,cert) as pos
    from {{ ref('fct_bank_financials') }}
)
select report_date,population,count(*) as banks,sum(total_assets) as assets,
       count(cet1_pct) as cet1_reporters,
       {{ pct('count(cet1_pct)','count(*)') }} as cet1_coverage_pct,
       {{ pct('sum(total_assets) filter(where pos<=5)','sum(total_assets)') }} as top5_share_pct,
       {{ pct('sum(total_assets*total_assets)','sum(total_assets)^2',10000) }} as asset_hhi
from ranked group by report_date,population
