{{ config(severity='warn') }}
select * from {{ ref('mart_macro_quality') }} where not complete
