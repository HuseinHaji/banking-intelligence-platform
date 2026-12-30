WITH latest AS (
  SELECT DISTINCT ON (period) period,run_id FROM raw.ingestion_runs
  WHERE endpoint='financials' AND status='success' ORDER BY period,revision DESC
), cells AS (
  SELECT period,extract(year FROM period)::int AS yr,k,
         payload->'data'->>k IS NULL AS missing,
         NOT ((payload->'data') ? k) AS absent
  FROM latest JOIN raw.bank_financials ON ingestion_run_id=run_id
  CROSS JOIN unnest(%s::text[]) k
)
SELECT coalesce(period::text,yr::text,'all') AS interval_label,k AS field,
 count(*) AS observations,count(*) FILTER(WHERE missing) AS missing,
 count(*) FILTER(WHERE absent) AS absent_key,
 round(100.0*count(*) FILTER(WHERE missing)/count(*),4) AS missing_pct
FROM cells GROUP BY GROUPING SETS ((period,k),(yr,k),(k)) ORDER BY 1,2;
