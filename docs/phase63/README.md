# Phase 6.3 | Candidate cards and frozen evaluation protocol

[Empirical report](../../research/phase63_report.md) · [Plan](plan.md) · [Machine-readable freeze](../../research/ml/tables/model_selection.json) · [Notebooks 23–34](../../research/ml/notebooks/)

## Model cards, version 6.3.1

All candidates use release 6.2b.1 and seed 630. Trained on outcome-specific complete labels with historical eligibility at origin. Primary use is human review of next-quarter financial changes. Do not use for credit decisions, failure assessment, or automatic intervention. Unverified release dates, amendments, few independent economic periods, informative attrition and extreme ratios constrain applicability. Development results are validation results after model comparison. No reserved score is known.

|Outcome|Candidate|Inputs|Validation n|AUC|AP|Brier|Precision at 10%|F1 cutoff|
|---|---|---|---:|---:|---:|---:|---:|---:|
|Joint deterioration|Compact histogram booster|11|31676|.7135|.0856|.03030|10.71%|.096328|
|Profit deterioration|Full histogram booster|104|31945|.7354|.4684|.14256|57.06%|.335091|
|Quality deterioration|Compact histogram booster|11|31676|.6501|.1927|.09707|23.40%|.151124|

Raw probabilities for all three. Compact predictors are current ROA, NIM, noncurrent share, equity/assets, net loans/deposits, log assets, quarterly net loan growth, changes in ROA and noncurrent share, four-quarter ROA SD and mean. The full model uses the [entire audited register](../../research/ml/tables/register.csv). The compact joint ranker has better yield than logistic. The full profit model improves precision beyond the compact tolerance. For credit quality the compact model is within tolerance of the full variant and has lower Brier error. Under the plan require AP above the base rate and Brier no worse than prevalence. Among candidates within .005 of highest qualifying precision and 90% of best qualifying AP, prefer simpler inputs and use Brier within complexity tiers. See report.py for executable ordering. No quarterly stability significance test is claimed.

|Outcome|Frozen level forecast|Validation n|MAE, pp|R² vs historical mean|
|---|---|---:|---:|---:|
|ROA|Current preferred ROA|31945|.5156|.7173|
|NIM|Current official margin|31937|.1888|.9126|
|Noncurrent share|Current noncurrent share|31676|.2134|.7927|

Persistence wins MAE on all three. Abstain on missing current values. Persistence is a column mapping without estimated parameters. The 2% simplicity rule retains these forecasts. They can miss abrupt reversals and cannot provide a signed directional warning.

## Frozen protocol for a separately authorized evaluation

1. Keep test outcomes sealed. Only after explicit authorization, verify dataset manifest and selected artifact hashes. Use existing selected binaries without refitting, recalibration, feature changes or threshold adjustments. If any mismatch occurs, stop and investigate. Re-running training is a reproduction exercise, not authorization to substitute a new freeze. Archive the existing local artifacts before a rebuild.
2. Use test origins 2025 Q1 through 2026 Q2 with labels through 2026 Q3, six possible transitions. Require exact next-quarter reports within partition. Assume day 60 after quarter end for scoring and after outcome quarter end for label availability. If publication timing cannot be reconstructed, label results retrospective. Do not infer missing outcomes or select on later survival.
3. Apply each card's exact ordered feature list and stored pipeline. Use raw probabilities and full-precision frozen thresholds. For each quarter sort descending with the original deterministic hashed-certificate tie break. Allocate ceiling of 10% of all eligible reports. Report hits, unknown outcomes, false alerts, known misses, precision among known outcomes, lift over known prevalence and all-review yield. Other capacities of 1%, 5% and 20% are secondary.
4. Compare primary ranking to prevalence, financial rule and logistic on identical dates. Report AP, AUC, Brier, log loss, calibration and threshold metrics. Report regression MAE, RMSE, median error, directional accuracy and relative R² against historical mean and persistence. Restrict regression comparisons to observed current and subsequent levels. Break out by date, size and availability. Retain unfavorable periods. No model selection, independent-row significance claims or further tuning on test outcomes.
5. Before operational use verify decision-time sources and reporting latency, track feature missingness, drift, group yields and recalibration needs on new data. No production authorization is implied.

## Replication

From repository root. No database or API access is required for ML. The five local Phase 6.2B release files must already exist. The modelling loader opens train and validation files only. Commands regenerate local Phase 6.3 outputs, so use a separate working copy to retain the original freeze byte for byte. Never deserialize untrusted joblib or pickle files.

```bash
source .venv-research/bin/activate
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 VECLIB_MAXIMUM_THREADS=1
python -m research.ml.audit
python -m research.ml.train
python -m research.ml.evaluate
python -m research.ml.report
python -m research.ml.plots
python -m research.ml.books
python -m pytest -q research/ml
```

[Research lock](../../requirements-research.txt) supplies dependencies. The ledger records model versions, parameters, training dates and paths relative to research/outputs. Files in research/outputs/ml63 are private local binaries and prediction caches. The selected model manifest contains the input release fingerprint. Keep it together with the binaries. The narrative report documents the recorded run and does not change automatically with a rerun.

Optional earlier regression suites require the existing historical project database and disposable Docker tests. These check previously established feature coverage and file hashes across the release. They never generate a reserved label file.

```bash
TEST_DOCKER=1 DBT_TARGET_PATH=/tmp/bip-p63-tests .venv-history/bin/python -m pytest -q tests
(
  set -a
  source .env.history
  set +a
  export PGHOST="$DB_HOST" PGPORT="$DB_PORT" PGUSER="$POSTGRES_USER"
  export PGDATABASE="$POSTGRES_DB" PGPASSWORD="$POSTGRES_PASSWORD"
  python -m pytest -q research/econ research/finalize research/test_panel.py
)
```
