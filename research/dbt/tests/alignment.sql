select 1 from {{ ref('outcomes') }} a
join {{ ref('panel') }} p using(cert,report_date)
left join {{ ref('panel') }} b on b.cert=a.cert and b.quarter_id=p.quarter_id+1 and a.split=b.split
where row(a.outcome_date,a.next_roa,a.next_nim,a.next_noncurrent)
 is distinct from row(b.report_date,b.roa_pct,b.reported_nim_pct,b.noncurrent_pct)
 or (a.outcome_date is null and a.both_25 is not null)
