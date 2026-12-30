with q as (
 select distinct report_date,run_id,funds,unemployment,inflation_pct,gdp_qoq_pct,spread,cpi
 from {{ ref('panel') }}
)
select 1 from q left join {{ source('macro','mart_macro_quarterly') }} m using(report_date,run_id)
where row(q.funds,q.unemployment,q.inflation_pct,q.gdp_qoq_pct,q.spread,q.cpi)
 is distinct from row(m.funds,m.unemployment,m.inflation_pct,m.gdp_qoq_pct,m.spread,m.cpi)
 or m.run_id is null
union all select 2 where (select count(*) from {{ ref('panel') }})<>(select count(*) from {{ source('finance','mart_bank_kpis') }})
 or (select count(*) from q)<>(select count(distinct report_date) from q)
