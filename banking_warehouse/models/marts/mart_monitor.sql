with metrics as (
 select report_date,metric,count(*) as observations,count(discrepancy) as comparable,
        count(*) filter(where discrepancy) as affected
 from {{ ref('mart_validation') }} group by 1,2
), checks as (
 select report_date,metric as control,'warning' as severity,observations,comparable,affected from metrics
 union all
 select q.report_date,v.control,v.severity,banks,banks,v.affected
 from {{ ref('mart_quality') }} q
 join (select report_date,count(*)-count(distinct f.cert) as duplicates,
       count(*) filter(where b.cert is null or t.report_date is null) as orphans,
       count(*) filter(where total_assets<=0) as invalid,
       count(*) filter(where f.ingested_at::date<f.report_date) as premature,
       abs(count(*)-max(r.loaded)) as count_delta
       from {{ ref('fct_bank_financials') }} f
       left join {{ ref('dim_bank') }} b using(cert)
       left join {{ ref('dim_reporting_date') }} t using(report_date)
       left join {{ source('fdic','ingestion_runs') }} r on r.run_id=f.ingestion_run_id group by 1) a using(report_date)
 cross join lateral (values ('uniqueness','critical',duplicates),('validity','critical',invalid),
 ('relationships','critical',orphans),('source_count','critical',count_delta),
 ('balance','critical',imbalance),('timeliness','critical',premature),
 ('directory','documented exception',unmatched),('equity','documented exception',no_equity),
 ('cet1_missing','information',no_cet1),('gaps','warning',gaps_following)) v(control,severity,affected)
)
select *,100.0*comparable/nullif(observations,0) as coverage_pct,
 affected-lag(affected) over(partition by control order by report_date) as affected_change
from checks
