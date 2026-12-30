select q.report_date from {{ ref('mart_macro_quality') }} q
join {{ ref('mart_macro_quarterly') }} m using(run_id,report_date)
where (case q.code when 'GDPC1' then gdp when 'CPIAUCSL' then cpi when 'FEDFUNDS' then funds
 when 'UNRATE' then unemployment else spread end is not null)<>q.complete
 or (complete and observed<minimum) or (q.vintage is not null and q.report_date>q.vintage and complete)
