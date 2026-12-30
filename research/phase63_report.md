# Phase 6.3 | Can a quarterly review team find more deterioration?

**Development finding.** A compact gradient booster captured 322 observed joint events in 3,217 reviews versus 272 for regularized logistic regression and 133 for the financial rule. For continuous outcomes, carrying the current value forward beat every fitted model on mean absolute error. These are selection results across seven validation origins. Reserved performance is unknown.

[Design](../docs/phase63/plan.md) · [Frozen cards and protocol](../docs/phase63/README.md) · [Experiments](ml/tables/experiments.json) · [Executed notebooks](ml/notebooks/)

## Population and timing

Use the historical insured candidate at the reporting date, with one vote per eligible certificate-quarter. Score simultaneous deterioration if annualized preferred ROA falls at least 25 bp and the noncurrent loan share rises at least 25 bp by the exact next quarter. The two component events use the same thresholds. Predict next reported ROA, net interest margin and noncurrent share in percent. No default, solvency or bank closure label is inferred.

The 6.2b.1 release has 176,574 training and 37,197 validation rows before eligibility. Training has 174,391 eligible rows across 6,479 certificates. Validation has 36,628 across 4,683 certificates. Exclude 2024 Q4 as a scoring origin because its next quarter is outside validation. Of 32,141 remaining eligible reviews, 465 have unknown joint status. Keep them in the review queue. Never impute unknown labels. The 30,844 reserved feature rows were excluded from ML development.

|Outcome|Observed training rows|Training events|Validation rows|Validation events|
|---|---:|---:|---:|---:|
|Joint|166696|5439 (3.26%)|31676|1015 (3.20%)|
|Profit|167913|35707 (21.27%)|31945|6659 (20.85%)|
|Quality|166696|19955 (11.97%)|31676|3566 (11.26%)|

[Counts and target means](ml/tables/samples.csv) distinguish all available outcomes from common persistence support. Eligibility never depends on later survival. Missing subsequent reporting can select the observed sample.

Assume scoring and label release 60 days after the respective quarter ends. Each training outcome must end before the first evaluation origin quarter end. This leaves an additional reporting buffer. Within training compare expanding annual blocks at 2019 and 2020 with trailing twelve-origin windows. A two-point grid of 7 and 15 leaves per target uses compact inputs and mean expanding AP or MAE, then transfers the chosen depth budget to broader inputs. The compact joint 7-leaf mean AP was 0.1004 expanding and 0.1003 rolling. Rolling is a sensitivity on the inner folds only. The [48 tuning records](ml/tables/tuning.csv) are development cross-validation, not in-sample fit or later validation.

Use annual expanding fits to produce out-of-time calibration predictions for 2021 and 2022 through Q3 of 2022. Fit sigmoid on raw log odds and isotonic on probabilities. Choose F1 thresholds from these same calibration observations for each variant. This shares calibration and threshold data but leaves the comparison period separate. Refit bases through 2022 Q3 with labels through Q4. Evaluate without updating on 2023 Q1–2024 Q3 origins. No random temporal partition or synthetic resampling. Retrospective data may reflect financial amendments and macro revisions. Sparse vintage cutoffs cannot recreate all releases. Three lagged financial inputs provide a timing sensitivity only.

## Features and estimators

The [104-row register](ml/tables/register.csv) lists formulas, information requirements, economic families and membership. Candidate sets are 80 bank inputs including coverage, 104 including national conditions, 11 compact financial measures, 40 financial inputs without explicit missing flags and three lagged measures. Current ROA and noncurrent share enter target changes mechanically but are observed at the assumed origin. Changes, lagged values, volatility and trailing means are backward-looking. Current size, exposure, capital and growth summarize capacity and balance-sheet composition. Missing flags inherit the corresponding input's availability. A delayed publication could produce false missingness in deployment. Exclude identifiers, population, size band, directory, administrative fields, exit data, future outcomes and full-history summaries. Size band is used for evaluation. All predictors are numeric or binary; t/f maps to 1/0. No nominal feature requires one-hot encoding.

Fit median imputation, 1st/99th percentile feature clipping and standardization inside each linear pipeline, with an unclipped logistic sensitivity. Never clip labels. Compact ROA and four-quarter mean correlate at 0.969 on training history. Regularize and avoid interpreting partial coefficients as independently identified effects. Simple trees and forests use training medians. Histogram boosting handles nulls natively. Tree models use neither clipping nor scaling. Feature sets are predetermined. No cross-fold fitted feature selection.

Compare prevalence, a count of negative ROA change, positive noncurrent change and equity/assets below 9% mapped to training frequencies, logistic regression, balanced logistic, a depth-five tree, a 32-tree forest and histogram boosting. Missing comparisons do not trigger the simple rule. Use 65 boosting iterations and no random internal early stopping. The locked environment already provides histogram boosting. External boosting and SHAP dependencies were excluded to keep the Apple Silicon runtime small. Use permutation and local perturbations instead. Regression includes historical mean, persistence, OLS, Ridge, Elastic Net, forest and boosting. The [ledger](ml/tables/experiments.json) records seeds, parameters, window, runtime and artifact locations. Thresholds, calibration maps and variants link by target and base model. The pipeline binaries and prediction caches occupy about 41 MB in research/outputs/ml63.

## Classification leaderboard

|Joint model|ROC AUC|AP|Brier|Precision at 10%|Lift|
|---|---:|---:|---:|---:|---:|
|Prevalence|.5000|.0320|.03102|3.04%|0.95|
|Financial rule|.5569|.0372|.03098|4.29%|1.34|
|Logistic|.6724|.0810|.03048|9.00%|2.81|
|Balanced logistic|.6807|.0833|.17431|9.23%|2.88|
|Tree|.6621|.0657|.03059|8.65%|2.70|
|Forest|.7078|.0844|.03032|9.90%|3.09|
|Compact booster|.7135|.0856|.03030|10.71%|3.34|
|Financial booster|.7153|.0855|.03054|10.47%|3.27|
|Full booster|.7165|.0862|.03031|10.36%|3.23|

[Full leaderboard](ml/tables/leaderboard.csv) · [All metrics by cohort](ml/tables/classification.csv) · [PR curve points](ml/tables/pr.csv)

The compact model gains 1.71 percentage points of precision over logistic at fixed capacity. Adding macro inputs to the broad financial set improves pooled AP by about 0.0007 but slightly reduces joint decile precision. Aggregate time effects may help pooled ranking without helping comparisons within dates. The lagged-only AP is .0720. Unclipped logistic AP falls to .0657. Missing-flag removal gives identical financial booster scores on these metrics. Balanced weighting severely distorts probability scale until calibrated. No business costs are assumed.

![Ranking and calibration](ml/figures/calibration.png)

Raw compact Brier is .03030 versus .03061 sigmoid and .03063 isotonic. Raw log loss is .13296, calibration intercept −.0106 and slope .9317. The raw threshold .09633 gives TN 29844, FP 817, FN 893, TP 122, precision .1299, recall .1202, F1 .1249 and balanced accuracy .5468. Thresholds optimized separately by calibration year vary from .0865 to .1063. Rank capacity and F1 classification answer distinct questions. Curves use validation score quantile bins. [Calibration](ml/tables/calibration.csv) · [Thresholds](ml/tables/thresholds.csv)

## Analyst workload

Each quarter independently rank all eligible institutions, breaking ties by deterministic certificate hash. Round requested workload upward. Count repeat reviews across quarters separately. Precision uses reviews with observed status, recall uses all known events, lift uses observed pooled prevalence. At 10% the confirmed hit yield across all allocated reviews is 10.01%. Unknown outcomes could change the apparent precision. Constant-score models have arbitrary tie ranks.

|Capacity|Reviews|Hits|Known false alerts|Unknown|Missed known|Precision|Recall|Lift|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|1%|325|51|257|17|964|16.56%|5.02%|5.17|
|5%|1610|174|1308|128|841|11.74%|17.14%|3.66|
|10%|3217|322|2685|210|693|10.71%|31.72%|3.34|
|20%|6431|469|5707|255|546|7.59%|46.21%|2.37|

![Review capacity](ml/figures/monitoring.png)

Quarterly precision ranged from 7.94% in 2024 Q1 to 13.32% in 2023 Q3. Quarterly lift ranged from 3.11 to 3.58. These seven dates share institutions and macro conditions. Treat improvements as descriptive. No independence-based significance or savings claims. [Quarterly results](ml/tables/capacity.csv)

## Regression leaderboard

MAE in percentage points on common next-outcome and current-value support.

|Model|ROA|NIM|Noncurrent|
|---|---:|---:|---:|
|Persistence|.5156|.1888|.2134|
|Historical mean|.9040|.8333|.8438|
|OLS|.9740|.2655|.2490|
|Ridge|.9737|.2654|.2488|
|Elastic Net|.9674|.2611|.2445|
|Forest|.5240|.2311|.2368|
|Compact booster|.6007|.2333|.2407|
|Financial booster|.5808|.2989|.2342|
|Full booster|.5807|.2247|.2386|

![Forecast error](ml/figures/regression.png)

Persistence RMSE is 3.3182, .5839 and .5834 respectively. Its largest 1% absolute errors contribute 95.4%, 85.0% and 61.8% of SSE. Median errors are .18, .12 and .0529. Relative R² is one minus model SSE divided by benchmark SSE. Direction compares signs of actual and predicted changes, with persistence correct only on exact ties. A level benchmark cannot signal direction reliably. [All regression metrics and groups](ml/tables/regression.csv)

## Stability and interpretation

![Permutation importance](ml/figures/importance.png)

Permutation within each date, three repeats, reduces AP by .0207 on average for ROA, .0159 for noncurrent share and .0058 for ROA volatility. ROA importance changes sign in at least one quarter. In the highest-scored observable example, replacing ROA alone by the training median changes the score from .306 to .230. This is a local sensitivity, not an additive explanation. Ratios share inputs, so independent perturbations can create unrealistic combinations. [Individual](ml/tables/individual.csv) · [Quarter stability](ml/tables/quarter_importance.csv) · [Standardized logistic coefficients](ml/tables/coefficients.csv)

Joint AP was .0877 below $1B and .0375 above $100B with only 229 observations in the latter group. AP was .0918 for reported CET1 and .0791 when missing. It was .0899 in flat funds quarters and .0821 during increases above 10 bp. No declining-rate origin met the below −10 bp cutoff. Asset, loan or efficiency flags covered 203 observed rows with AP .1686. These differences also reflect prevalence. The largest absolute compact mean shift in units of training SD was .291 for log assets. [Drift and missingness changes](ml/tables/drift.csv)

These findings support a supervised review experiment subject to release-time verification. They do not establish causal mechanisms or prospective performance.
