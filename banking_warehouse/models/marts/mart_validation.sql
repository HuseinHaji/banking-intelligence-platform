{{ config(materialized='table') }}
with pairs as (
 select k.cert,k.report_date,k.consecutive,k.quarter,k.population,s.binding,
        v.*,abs(calc-official) as absolute_difference,
        abs(calc-official)/nullif(abs(official),0) as relative_difference
 from {{ ref('mart_bank_kpis') }} k join {{ ref('int_bound_source') }} s using(cert,report_date)
 cross join lateral (values
 ('income',net_income_q,reported_income_q,0::numeric,net_income_q,reported_income_q,null::numeric,null::numeric),
 ('roa',roa_pct,reported_roa_pct,0.005,net_income_q,reported_income_q,avg_assets,(d->>'ASSET2')::numeric),
 ('roe',roe_pct,reported_roe_pct,0.005,net_income_q,reported_income_q,avg_equity,(d->>'EQ2')::numeric),
 ('chargeoff',chargeoff_pct,reported_chargeoff_pct,0.005,net_chargeoffs_q,(d->>'NTLNLSQ')::numeric,gross_avg,(d->>'LNLSGR2')::numeric)
 ) v(metric,calc,official,tolerance,local_flow,source_flow,local_balance,source_balance)
), classified as (
 select *, absolute_difference>tolerance as discrepancy,
 case when official is null then 'no official'
      when calc is null then 'no calculation'
      when absolute_difference<=tolerance then 'within precision'
      when calc*official<0 then 'sign reversal'
      else 'above precision' end as materiality,
 case when official is null then 'official unavailable'
      when calc is null and consecutive is not true then 'missing preceding observation'
      when calc is null and local_balance<=0 then 'nonpositive denominator'
      when calc is null then 'missing input'
      when absolute_difference<=tolerance then 'within precision'
      when metric='income' then 'YTD basis or amendment'
      when abs(400*source_flow/nullif(source_balance,0)-official)<=tolerance then
        case when source_flow<>local_flow and source_balance<>local_balance then 'flow and balance'
             when source_flow<>local_flow then 'flow'
             when source_balance<>local_balance then 'balance' else 'unresolved' end
      else 'unresolved' end as suspected_cause
 from pairs
)
select *,official as preferred,
 case when official is not null then 'FDIC' else 'unavailable' end as metric_source,
 case when suspected_cause in ('balance','flow','flow and balance') then 'arithmetic reproduced'
      when suspected_cause='YTD basis or amendment' then 'hypothesis'
      when suspected_cause='unresolved' then 'open' else materiality end as validation_status,
 jsonb_build_object('local_flow',local_flow,'reported_flow',source_flow,
 'local_balance',local_balance,'source_balance',source_balance,'consecutive',consecutive) evidence
from classified
