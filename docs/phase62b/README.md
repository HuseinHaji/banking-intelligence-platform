# Final econometric assessment

[Financial measurement](measurement.md) · [Inference](inference.md) · [Predictive release](dataset.md) · [Consolidated matrix](../../research/finalize/tables/matrix.csv)

## Executive summary

The [original protocol](../phase62/plan.md) and [primary estimates](../../research/econ/tables/primary.csv) stand. All new comparisons are post-estimation diagnostics on historical insured candidates through 2024 Q4. The table shows primary slopes and the range after separately omitting every estimation date. H3 uses quarterly medians. Other studies use certificate-quarter data.

|Study|Original slope|Date omissions|Range|Decision|
|---|---:|---:|---:|---|
|H1 funding × rate change|−0.000176|39|−0.000343 to +0.000019|Inconclusive|
|H2 lending × unemployment change|−0.000053|38|−0.000585 to +0.000043|Inconclusive|
|H3 lagged spread|+0.054131|39|+0.001235 to +0.084986|Inconclusive|
|H4 operating expense ratio|+0.000280|39|+0.000133 to +0.000733|Inconclusive|
|H5 capital × contraction|−0.666881|38|−1.481923 to +0.100310|Inference unavailable|

All four valid primary intervals span zero. No equivalence margin was prespecified. Economically material associations remain possible. H3 has a stable sign across single-quarter deletions but flips with a trend or differencing. H4 remains positive under date deletions but changes sign under clipping. Fixed initial exposures and asset weighting change the target population or relative influence. H1 changes sign under weighting. H2 changes sign after omitting the bank with the largest absolute summed slope score. Alternative nominal p-values have no confirmatory role. H5 cannot sustain a primary test. No causal claim follows.

## Reproduction

Use the populated local Phase 6.1 and original Phase 6.2 tables. The current snapshot is already installed. No dbt rebuild is required. The source investigation refreshes two public FDIC extracts. For offline replication use the saved extracts and call only the register function as shown in the measurement note.

```bash
# Start in the repository root
source .venv-research/bin/activate
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
(
  set -e
  set -a
  source .env.history
  set +a
  export PGHOST="$DB_HOST" PGPORT="$DB_PORT" PGUSER="$POSTGRES_USER"
  export PGDATABASE="$POSTGRES_DB" PGPASSWORD="$POSTGRES_PASSWORD"
  python -m research.finalize.investigate
  python -m research.finalize.robust
  python -m research.finalize.freeze
  python -m pytest -q research/econ research/test_panel.py research/finalize
)
python -m research.finalize.books
TEST_DOCKER=1 DBT_TARGET_PATH=/tmp/bip-p62b-tests .venv-history/bin/python -m pytest -q tests
```

The previous research tests check structural feature integrity across dates. New analysis uses no reserved labels. The ten prior econometric tests, nine panel tests, seven finalization tests and 32 application tests passed in separate runs. The notebook generator writes only notebooks 19–22. Reproduction requires unchanged upstream revisions. A mismatch stops the freeze instead of replacing existing data.
