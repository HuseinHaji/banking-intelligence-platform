{% macro safe_percentage(numerator, denominator) %}

    ROUND(
        100.0 * {{ numerator }}
        / NULLIF({{ denominator }}, 0),
        2
    )

{% endmacro %}