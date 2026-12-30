select s.run_id,s.code from {{ source('macro','series') }} s
join {{ ref('int_macro_vintages') }} v using(run_id)
left join {{ ref('fct_macro_observations') }} f using(run_id,code)
group by s.run_id,s.code,s.expected
having count(distinct day)<>s.expected or count(day)<>s.expected
union all
select v.run_id,null from {{ ref('int_macro_vintages') }} v
join {{ source('macro','runs') }} r on r.id=v.run_id
left join {{ ref('fct_macro_observations') }} f on f.run_id=v.run_id
group by v.run_id,r.loaded having count(distinct f.code)<>5 or count(f.day)<>r.loaded
