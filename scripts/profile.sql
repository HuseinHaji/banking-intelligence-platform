-- Latest published raw population versus the actual fact. Run with the dbt
-- target schema on search_path. A missing fact or unexpected extra key fails.
WITH latest AS (
  SELECT DISTINCT ON (period) period,run_id,expected,retrieved,loaded,rejected,elapsed
  FROM raw.ingestion_runs WHERE status='success' AND endpoint='financials'
  ORDER BY period,revision DESC
), source_rows AS (
  SELECT l.period, (payload->'data'->>'CERT')::bigint cert, payload->'data' d,
         b.ingested_at AS source_time
  FROM latest l JOIN raw.bank_financials b ON b.ingestion_run_id=l.run_id
), joined AS (
  SELECT coalesce(s.period,f.report_date) AS quarter_end, s.d, f.*,
    (s.cert IS NULL OR f.cert IS NULL OR
      ROW(s.source_time,(d->>'ASSET')::numeric,(d->>'LIAB')::numeric,
          (d->>'EQTOT')::numeric,(d->>'DEP')::numeric,(d->>'NETINC')::numeric)
      IS DISTINCT FROM ROW(f.ingested_at,total_assets,total_liabilities,total_equity,
                           total_deposits,net_income_ytd)) AS mismatch,
    abs(total_assets-total_liabilities-total_equity) AS residual
  FROM source_rows s FULL JOIN fct_bank_financials f
    ON s.cert=f.cert AND s.period=f.report_date
), stats AS (
  SELECT quarter_end,count(d) AS stored,count(cert) AS facts,
    count(cert)-count(DISTINCT cert) AS duplicates,count(*) FILTER(WHERE mismatch) AS mismatches,
    count(*) FILTER(WHERE cert IS NULL OR cert<=0 OR total_assets IS NULL OR
          d->>'REPDTE' IS DISTINCT FROM to_char(quarter_end,'YYYYMMDD')
          AND d->>'REPDTE' IS DISTINCT FROM quarter_end::text) AS invalid,
    count(residual) AS comparable,count(*) FILTER(WHERE residual>0) AS nonzero,
    count(*) FILTER(WHERE residual>1) AS failures,max(residual) AS max_residual,
    count(*) FILTER(WHERE total_assets<=0) AS nonpositive_assets,
    count(*) FILTER(WHERE total_equity<0) AS negative_equity,
    count(*) FILTER(WHERE total_deposits>total_assets) AS deposits_above_assets,
    max(total_assets) AS max_assets
  FROM joined GROUP BY quarter_end
)
SELECT quarter_end,expected,retrieved,loaded,rejected,stored,facts,
       facts-lag(facts) OVER (ORDER BY quarter_end) AS net_change,
       duplicates,mismatches,invalid,comparable,nonzero,failures,max_residual,
       nonpositive_assets,negative_equity,deposits_above_assets,max_assets,
       extract(epoch FROM elapsed) AS seconds
FROM stats FULL JOIN latest ON period=quarter_end ORDER BY quarter_end;
