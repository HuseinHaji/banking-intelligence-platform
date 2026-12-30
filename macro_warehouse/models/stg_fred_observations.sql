select o.*,s.frequency,s.units,s.adjustment,s.organization,s.retrieved,s.source_updated,
       r.vintage,r.source,r.finished
from {{ source('macro','observations') }} o
join {{ source('macro','series') }} s using(run_id,code)
join {{ source('macro','runs') }} r on r.id=o.run_id
where r.status='success'
