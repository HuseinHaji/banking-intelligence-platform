{{ config(materialized='table') }}
with movement as (
    select cert, report_date, population, asset_band, total_assets, roa_pct, noncurrent_pct,
           case when consecutive then roa_pct-lag(roa_pct) over w end as roa_change_pp,
           case when consecutive then noncurrent_pct-lag(noncurrent_pct) over w end as noncurrent_change_pp
    from {{ ref('mart_bank_kpis') }}
    window w as (partition by cert order by report_date)
)
select *,
       roa_change_pp<0 as profitability_down, noncurrent_change_pp>0 as asset_quality_down,
       rank() over (peer order by total_assets desc) as asset_rank,
       avg(roa_pct) over peer as mean_peer_roa_pct,
       count(roa_pct) over peer as roa_peers,
       case when roa_pct is not null then
         100.0*(rank() over (peer order by roa_pct nulls last)-1)
           /nullif(count(roa_pct) over peer-1,0) end as roa_percentile
from movement
window peer as (partition by report_date,population,asset_band)
