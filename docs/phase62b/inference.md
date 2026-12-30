# Inference limitations

The [independent calculation](../../research/finalize/robust.py) absorbs bank and origin date effects, then computes each row's slope contribution from residual times residualized regressors multiplied by the inverse cross-product. Sum contributions within cluster before forming outer products. Apply the residual degrees-of-freedom correction and G/(G−1) × (N−1)/N per component. The connected panel has five slopes plus bank and date effects. Results reproduce the Phase 6.2 interaction variance to 1e−8.

|Term|Clusters|Size range|Median|H5 variance contribution|
|---|---:|---:|---:|---:|
|Banks|6207|2–38|38|+0.778336|
|Quarters|38|4446–6141|5049.5|+1.085783|
|Intersection|196591|1|1|−2.342095|

The [combined matrix](../../research/finalize/tables/covariance.csv) has eigenvalues approximately −1.32750, 0.0000197, 1.25162, 7.30634 and 2575.44793. The negative interaction variance (−0.477976) remains negative without finite-sample adjustments (−0.490560). Grouping permits opposite row scores to cancel within each bank and quarter, while singleton intersection squares cannot cancel. The inclusion–exclusion estimator is indefinite. No variance was clipped, made absolute or replaced.

The [bank scores](../../research/finalize/tables/banks.csv) rank 27389 first (−0.757) followed by 59113 (−0.298). Dropping 27389 changes the slope to +0.0894. [Quarter scores](../../research/finalize/tables/quarters.csv) rank 2017 Q3 first (−0.707). Dropping this date gives +0.1003. Separate bank, quarter and Driscoll–Kraay(4) SEs are 0.882, 1.042 and 0.921. None guarantees both dimensions of dependence in a short panel. Finite corrections cannot create additional shock histories. A one-way bootstrap would miss dependence, and resampling two contraction episodes would provide little independent information. No bootstrap inference is advanced.

## Cycle support

|Contraction|Observations|Summed slope score|Slope omitting quarter|
|---|---:|---:|---:|
|2020 Q1|5074|−0.171|−0.375|
|2020 Q2|5025|+0.526|−1.482|
|2022 Q1|4757|−0.395|−0.072|

There are 14,856 contraction observations but only two distinct contiguous episodes, with independence unproven. Removing both 2020 contraction dates gives −1.825 (SE 1.725). Removing the 2022 episode gives −0.072 with unavailable SE. A capital interaction with continuous quarterly GDP growth gives −0.0477, while unemployment change gives +0.1745. Both use percentage-point shocks and retain invalid two-way variances. Neither resolves identification.

The [robustness matrix](../../research/finalize/tables/matrix.csv) includes selected historical estimates and 193 single-date refits. Omission removes estimation rows at that origin while preserving correctly dated inputs on other rows. H3 HAC uses the remaining ordered observations and compresses the missing date. Panel refits remove new singletons. Bank deletion uses the largest absolute summed score per panel. H3 uses a sector median, so there is no bank-level regression score. All alternative comparisons are exploratory. Blank uncertainty fields denote unavailable inference.
