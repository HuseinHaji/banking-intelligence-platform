select o.* from {{ ref('stg_fred_observations') }} o
join {{ ref('int_macro_vintages') }} v using(run_id)
where o.day<=coalesce(o.vintage,o.retrieved::date)
