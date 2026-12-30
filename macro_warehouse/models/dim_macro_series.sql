select distinct code,frequency,units,adjustment,organization
from {{ ref('fct_macro_observations') }} where vintage is null
