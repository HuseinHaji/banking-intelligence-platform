select code from {{ ref('fct_macro_observations') }} f
where day>coalesce(vintage,retrieved::date) or day<date '2010-01-01'
or (vintage is not null)<>(source='alfred')
or frequency<>case code when 'GDPC1' then 'Quarterly' when 'T10Y2Y' then 'Daily' else 'Monthly' end
or (frequency='Monthly' and extract(day from day)<>1)
or (frequency='Quarterly' and day<>date_trunc('quarter',day))
or exists(select from {{ source('macro','runs') }} r where r.status='success'
 and r.vintage is not distinct from f.vintage and (r.finished,r.id)>(f.finished,f.run_id))
