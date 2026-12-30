{% macro flows() %}
  {{ return(['net_income','interest_income','interest_expense','noninterest_income',
             'noninterest_expense','credit_provisions','net_chargeoffs']) }}
{% endmacro %}

{% macro quarter_flow(value, prior, day, consecutive) %}
case when extract(quarter from {{ day }}) = 1 then {{ value }}
     when {{ consecutive }} then {{ value }} - {{ prior }} end
{% endmacro %}

{% macro pct(n, d, scale=100) %}
case when ({{ d }}) > 0 then {{ scale }}.0 * ({{ n }}) / ({{ d }}) end
{% endmacro %}
