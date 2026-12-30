with pairs as (
 select k.report_date,k.cert,k.population,k.consecutive,
        k.roa_pct as local_roa,k.reported_roa_pct as official_roa,
        k.noncurrent_pct as local_npl,(s.d->>'NCLNLSR')::numeric as official_npl
 from {{ ref('mart_bank_kpis') }} k join {{ ref('int_bound_source') }} s using(cert,report_date)
), changes as (
 select *, local_roa-lag(local_roa) over w as dr,
        official_roa-lag(official_roa) over w as dor,
        local_npl-lag(local_npl) over w as dn,
        official_npl-lag(official_npl) over w as don,
        round(local_roa,2)-lag(round(local_roa,2)) over w as rounded_dr
 from pairs window w as(partition by cert order by report_date)
)
select report_date,cert,population,
 case when consecutive and dr is not null and dn is not null then dr<0 and dn>0 end as calculated,
 case when consecutive and dor is not null and don is not null then dor<0 and don>0 end as reported,
 case when consecutive and rounded_dr is not null and dn is not null then rounded_dr<0 and dn>0 end as rounded
from changes
