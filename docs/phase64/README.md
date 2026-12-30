# Final reserved evaluation | 6.3.1 on 6.2b.1

**The compact classifier retained monitoring value.** In six reserved quarters, reviewing the highest-scored 10% identified 268 of 859 observed joint events, 17 more than logistic regression at the same workload. Precision among known reviews was 10.88%, compared with 10.71% in validation. The advantage over logistic narrowed and reversed in the last quarter. This supports a retrospective portfolio case study. Real-time reliability remains unverified.

## Audit and boundaries

The [timestamped preflight](20261230T031914Z/before.json) records UTC time, evaluation code 6.4.0, source fingerprints and all twelve artifacts. Archived [model choices](20261230T031914Z/model_selection.json), [thresholds](20261230T031914Z/thresholds.csv) and [input manifest](20261230T031914Z/manifest.json) preserve the release independently of the current workspace. The dataset manifest contains financial ingestion references and macro run 1. The source tree included uncommitted work, so SHA-256 file fingerprints identify the executed code.

Following the [frozen protocol](../phase63/README.md), no fit, recalibration, selection or cutoff update was permitted. Six selected hashes matched. Six benchmark files lacked separately frozen hashes. We verified their configurations, ledger entries and stored validation predictions, then recorded their hashes before reconstruction. All twelve reproduced validation predictions. Training origins ran from March 2015 through September 2022 with labels through December 2022. The two compact boosters used 11 ordered fields, the full profitability booster used 104, and the level forecasts copied the corresponding current column. Native missing handling and logistic preprocessing were preserved.

A [single reconstruction](receipt.json) used decimal comparisons on the frozen same-certificate levels. No API refresh or database writes. Require the exact next quarter, without conditioning on subsequent eligibility. Decline in ROA of at least 0.25 pp and increase in noncurrent share of at least 0.25 pp define the joint event. Either missing comparison leaves it unknown. The algorithm reproduced every validation label before reserved access. The original 6.2b.1 release remains unchanged. The new 30,844-row outcome file is separate under research/outputs/phase64 and includes null rows at the boundary.

There were 26,118 historically eligible forecast origins across 4,472 certificates from March 2025 through June 2026. September 2026 is the last usable outcome date. Its 4,205 eligible rows cannot be scored as origins. Validation comprised 32,141 eligible origins over seven quarters. Each bank-quarter carries equal weight. See [coverage by quarter, size and availability](coverage.csv).

|Outcome|Validation known / unknown|Reserved known / unknown|Reserved positives / negatives|Prevalence validation → reserved|
|---|---:|---:|---:|---:|
|Joint|31676 / 465|25636 / 482|859 / 24777|3.20% → 3.35%|
|Profit|31945 / 196|25849 / 269|4216 / 21633|20.85% → 16.31%|
|Quality|31676 / 465|25636 / 482|3596 / 22040|11.26% → 14.03%|
|Next ROA|31945 / 196|25849 / 269|—|—|
|Next NIM|31938 / 203|25843 / 275|—|—|
|Next noncurrent share|31680 / 461|25643 / 475|—|—|

Joint coverage slipped from 98.55% to 98.15%. Of 482 unknowns, 269 lacked an adjacent record and 213 lacked required values. Seven known future noncurrent values lacked a current persistence input. Never count unknowns as negatives.

## Classification

All metrics below show validation → reserved. AP is average precision. Calibration intercept and slope come from diagnostic regressions on raw score logits, without changing probabilities. Ideal values are 0 and 1. [Full metrics](metrics.csv) include thresholds, confusion counts, F1, log loss, size, quarter and missingness groups. The CPI group uses the missing inflation flag.

|Target or joint benchmark|ROC AUC|AP|Brier|Calibration intercept / slope|
|---|---:|---:|---:|---|
|Joint compact|.714 → .733|.0856 → .0982|.03030 → .03140|−.011 / .932 → .296 / 1.072|
|Joint logistic|.672 → .700|.0810 → .0878|.03048 → .03172|−.501 / .802 → −.098 / .945|
|Joint rule|.557 → .549|.0372 → .0377|.03098 → .03235|.270 / 1.060 → −.121 / .948|
|Joint prevalence|.500 → .500|.0320 → .0335|.03102 → .03239|Constant score|
|Profit full|.735 → .749|.4684 → .4329|.14256 → .11664|.027 / .883 → −.150 / .951|
|Quality compact|.650 → .646|.1927 → .2215|.09707 → .11795|.021 / .918 → .172 / .924|

Mean reserved predictions were 3.13%, 17.31% and 10.63% for joint, profit and quality. Quality underprediction occurred in every quarter, including 2025 Q1 with 10.12% predicted versus 14.72% observed. The higher quality AP coincided with higher prevalence and worse Brier. At the frozen .096328 joint cutoff the classifier found 150 events with 870 false positives, 709 misses and 23,907 true negatives. This is separate from the capacity rule.

## Monitoring

Rank each quarter before looking at outcomes. Apply the original certificate hash tie-break and round workload up. [Pooled comparisons](capacity.csv) and [quarterly queues](queue.csv) count repeated bank reviews. Lift divides known precision by known event prevalence. Confirmed yield divides hits by all reviews.

|Capacity|Reviews|Hits|Known negatives|Unknown|Missed known|Known precision|Confirmed yield|Recall|Lift|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|1%|264|46|214|4|813|17.69%|17.42%|5.36%|5.28|
|5%|1308|168|1056|84|691|13.73%|12.84%|19.56%|4.10|
|10%|2614|268|2195|151|591|10.88%|10.25%|31.20%|3.25|
|20%|5226|423|4594|209|436|8.43%|8.09%|49.24%|2.52|

|10% comparator|Validation precision → reserved|Reserved hits / negatives / unknown|Confirmed yield|Recall|Lift|
|---|---:|---:|---:|---:|---:|
|Compact|10.71% → 10.88%|268 / 2195 / 151|10.25%|31.20%|3.25|
|Logistic|9.00% → 10.21%|251 / 2208 / 155|9.60%|29.22%|3.05|
|Rule|4.29% → 4.20%|107 / 2440 / 67|4.09%|12.46%|1.25|
|Prevalence|3.04% → 2.97%|76 / 2484 / 54|2.91%|8.85%|0.89|

The constant benchmark ranks by tie break alone. Joint validation lift was 3.34 and recall 31.72%. Unknown status affected 5.78% of reserved top-decile reviews versus 1.85% overall. Selective missingness can bias precision.

|Origin|Known events|Compact hits|Logistic hits|Precision|Lift|
|---|---:|---:|---:|---:|---:|
|2025 Q1|118|47|41|11.30%|4.19|
|2025 Q2|133|39|39|9.40%|3.07|
|2025 Q3|217|50|45|12.14%|2.41|
|2025 Q4|147|58|51|14.29%|4.12|
|2026 Q1|103|40|36|9.76%|3.98|
|2026 Q2|141|34|39|8.42%|2.49|

Below $1B there were 689 events in 19,460 observed cases (AUC .737). At $1–10B there were 157 in 5,263 (.732). At $10–100B only 13 in 726 (.576). At or above $100B there were no events in 187 cases. AUC and AP are uninformative there. Ignore the library's zero AP placeholder and undefined calibration. Repeated certificates and only six dates preclude treating these rows as independent economic episodes.

## Level forecasts

Persistence was itself frozen for all three targets. Relative R² versus persistence is therefore zero. The historical training mean is the other benchmark. Errors are percentage points.

|Level|Usable pairs|MAE validation → reserved|RMSE validation → reserved|Reserved mean benchmark MAE / RMSE|Reserved R² vs mean|
|---|---:|---:|---:|---:|---:|
|ROA|25849|.516 → .454|3.318 → 1.937|.816 / 5.552|.878|
|NIM|25843|.189 → .221|.584 → 2.679|.785 / 3.758|.492|
|Noncurrent|25636|.213 → .278|.583 → .854|.906 / 1.612|.719|

Diagnostic review tied 71.2% of reserved NIM squared error to two transitions. Certificate 59362 went from 286.16% to 5.37% after 2025 Q4 and 33831 from 219.15% to 449.69% after 2025 Q2. Read-only checks against p5_finance.mart_bank_kpis confirmed both reported levels. Their accounting causes remain unresolved. The worst 1% contributed 99.3% of NIM squared error. No values were trimmed. Median absolute NIM error was .13 pp. Exact sign accuracy for persistence counts unchanged outcomes only.

## Readiness and replay

Suitable for a retrospective portfolio demonstration of governed evaluation and constrained monitoring. The modest incremental lift over logistic, quality calibration gap, NIM instability and sparse large-bank evidence limit operational reliance. Phase 6.1 and earlier warehouse work already examined portions of this period descriptively, including missingness and accounting exceptions. This was the first label-based reserved evaluation. The assumed 60-day reporting delay does not prove filing availability. Financial amendments and revised economic data can incorporate later information. The 2025 Q4 origin had missing inflation inputs. No point-in-time claim is supported. This holdout is consumed. Any post-test redesign is exploratory and needs genuinely new evaluation dates.

Two preflight tests passed before generation. The combined run passed 13 tests, including exact reconstruction against historical validation labels, gap and threshold behavior, workload reconciliation, prior metric checks and artifact integrity. Replay matched all four evaluation CSVs byte for byte. The no-positive-class warning concerns sparse groups. DataFrame fragmentation warnings affect processing efficiency.

From the project root, keep the existing binaries, release, validation caches and generated labels. Only the original execution used the one-time creation flag. The following replay does not regenerate labels.

```bash
source .venv-research/bin/activate
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 VECLIB_MAXIMUM_THREADS=1
python -m research.reserved.verify
python -m research.reserved.run
python -m pytest -q research/reserved research/ml
```
