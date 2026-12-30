select distinct on(vintage) id run_id,vintage,finished
from {{ source('macro','runs') }}
where status='success'
order by vintage,finished desc,id desc
