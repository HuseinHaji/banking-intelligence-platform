{{ config(materialized='table') }}
with joined as (
    select f.*, d.year, d.quarter, d.quarter_id,
        {% if var('historical', false) %}s.d{% else %}null::jsonb{% endif %} as attributes
    from {{ ref('int_latest_bank_financials') }} f
    join {{ ref('dim_reporting_date') }} d using(report_date)
    {% if var('historical', false) %}
    left join {{ ref('int_bound_source') }} s using(cert, report_date)
    {% endif %}
), timed as (
    select *,
        quarter_id - lag(quarter_id) over w = 1 as consecutive,
        lead(quarter_id) over w - quarter_id > 1 as gap_after,
        {% for col in flows() %}
        lag({{ col }}_ytd) over w as prior_{{ col }},
        {% endfor %}
        lag(total_assets) over w as prior_assets,
        lag(total_equity) over w as prior_equity
    from joined window w as (partition by cert order by report_date)
)
select * from timed
