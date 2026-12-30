select * from {{ ref('mart_monitor') }} where severity='critical' and (affected<>0 or affected is null)
