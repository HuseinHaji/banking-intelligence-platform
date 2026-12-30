# Research design

## Outcomes and evaluation

For the exact next calendar quarter retain official annualized ROA and NIM and noncurrent loan share. Define profit deterioration as ROA falling by at least 25 basis points and quality deterioration as the noncurrent share rising by at least 25 basis points. A quarter percentage point is a fixed economically readable change rather than a fitted cutoff. Also evaluate 10 and 50 basis points. Joint deterioration requires both comparisons to be observable and true. Missing next reports, gap crossings and partition boundaries yield missing outcomes. Study reporting attrition separately and report evaluable denominators.

Train on 2015–22, validate on 2023–24 and reserve 2025 Q1 through 2026 Q3. The [calendar](../../research/tables/folds.csv) provides seven one-quarter validation origins with expanding history and a 20-origin rolling alternative. Origins through t−2 can supply labels through t−1. Refit on earlier validation history only as it becomes available. The final validation origin is 2024 Q3. Freeze specification, sample, transformations and scoring before opening the test labels. Seven reserved quarters permit at most six within-test one-step transitions.

At each proposed decision timestamp require released t inputs, unavailable t+1 outcomes and released training labels. Drop or postpone an origin lacking timing evidence. Use the latest archived economic cutoff no later than decision time, reconstruct **all** transformations within it and check series release dates. Never use later vintages to backfill earlier knowledge. Four historical cutoffs cannot resolve all origins. Historical FDIC publication and revision times are incomplete. This exercise is retrospective. The split is a research convention, not a database access control. Use separate restricted views before multi-user evaluation.

## Diagnostics

[Variation](../../research/tables/variation.csv) reports sample SD of bank-demeaned observations, SD across bank means, SD of quarterly medians and pooled correlation with exact prior observations. ROA has respective SDs of 2.684, 5.880 and 0.106 percentage points and serial correlation 0.901. Persistence can include stable bank differences. [Cross-bank dependence](../../research/tables/dependence.csv) averages pairwise level correlations among complete nonconstant histories using standardized column sums. NIM averages 0.212 across 4,454 banks. This selected sample and the level diagnostics cannot establish residual dependence.

Pearson and Spearman tables use pairwise available rows with companion counts. National relationships use only 40 development quarters out of 47 observed. The inverse macro correlation matrix diagonal gives VIFs of 5.27 for funds and 5.44 for spread, suggesting sensitivity to simultaneous inclusion. Common quarter effects absorb every national main effect. Estimate differential exposure with predetermined heterogeneous interactions or investigate national associations separately using quarterly aggregates. Consider bank and time clustering with small-time corrections and block sensitivity. No causal inference follows from these statistics.

## Five proposed studies

|Theory and signed prediction|Outcome and explanatory variable|Controls|Identification risk and proposed approach|
|---|---|---|---|
|Liability repricing erodes margins more at funding-constrained banks|NIM, negative funds change × prior loans/deposits interaction|Prior size, capital and liquidity proxies|Endogenous funding and asset duration. Bank and quarter effects with predetermined exposure and distributed lags|
|Borrower income shocks weaken repayment|Next noncurrent share, positive unemployment change × prior net loans/assets|Prior asset quality, capital and size|National shocks coincide with relief policies. Two-way effects with exposure contrasts and policy-period sensitivity|
|Maturity transformation rewards a steeper curve|Median NIM, positive lagged spread|Funds and real growth|Joint policy response and short time series. Parsimonious quarterly distributed lags with autocorrelation-robust uncertainty|
|Operating frictions reduce persistence of profitable operations|Next ROA, negative prior efficiency ratio slope|Size, capital, prior ROA and credit costs|Accounting overlap, reverse causality and dynamic bias. Compare within-bank estimates with bias-corrected dynamic panels|
|Capital buffers moderate credit contraction|Loan growth, positive prior equity/assets × downturn indicator where real GDP growth is negative|Prior deposits growth, size and credit quality|Capital selection and few downturn quarters. Bank and quarter effects with continuous growth interaction sensitivity and leave-one-episode-out checks|

These are proposals only. No predictive training, final coefficient estimation or hypothesis significance testing has been performed.
