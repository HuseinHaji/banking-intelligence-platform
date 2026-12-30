-- End date supplied by operator from the verified source cutoff.
WITH calendar AS (
  SELECT (q + interval '3 months' - interval '1 day')::date AS period
  FROM generate_series(date '2015-01-01', %s::date, interval '3 months') q
), actual AS (
  SELECT DISTINCT report_date AS period FROM fct_bank_financials
)
SELECT coalesce(c.period,a.period) AS period,
       c.period IS NOT NULL AS expected, a.period IS NOT NULL AS observed
FROM calendar c FULL JOIN actual a USING(period) ORDER BY 1;
