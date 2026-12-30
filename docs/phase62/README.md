# Funding, credit risk and bank performance across the cycle

## Abstract

Across 40 development quarters, four prespecified associations have intervals spanning zero. A fifth, the interaction between capital and contraction, has no valid primary standard error. Economic conclusions depend particularly on tail treatment, choice of period and the definition of lending growth. The data support further measurement work before stronger claims. [Protocol saved before fitting](plan.md) · [Estimates](../../research/econ/tables/main.md) · [Complete model comparisons](../../research/econ/tables/specifications.md) · [Control coefficients](../../research/econ/tables/controls.md)

## Motivation and theory

Interest margins depend on both asset repricing and funding costs. [Borio, Gambacorta and Hofmann](https://www.bis.org/publ/work514.htm) motivate separating the interest-rate level and curve slope. The [bank lending channel literature](https://www.bis.org/publ/work345.htm) motivates heterogeneous responses by balance-sheet capacity. [Klein's work on nonperforming loans](https://www.imf.org/en/Publications/WP/Issues/2016/12/31/Non-Performing-Loans-in-CESEE-Determinants-and-Impact-on-Macroeconomic-Performance-40413) motivates conditioning credit risk on aggregate conditions, though its regional evidence does not establish a US coefficient. [Berger and DeYoung](https://www.federalreserve.gov/econres/feds/problem-loans-and-cost-efficiency-in-commercial-banks.htm) motivate considering both directions between cost performance and problem assets. An accounting expense ratio is an imperfect proxy for managerial efficiency.

## Data and selection

[FDIC BankFind](https://banks.data.fdic.gov/bankfind-suite/financialreporting) financial reports and [FRED](https://fred.stlouisfed.org/series/T10Y2Y) indicators use the [governed definitions](../phase61/dictionary.md). SQL retrieves 213,771 records for 2015–24, of which 2,752 are outside the historical candidate population. Current directory status and survival after the observation play no role. Required adjacent dates must also be eligible. Each row below starts at 211,019. Losses are sequential, including calendar boundaries. Full histories refer to complete estimation windows within each equation.

|Study|Prior unavailable|Next unavailable|Missing outcome|Missing inputs|Singletons|Used|Banks|Quarters|Full histories|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|H1|6491|0|40|13|81|204394|6334|39|4415|
|H2|6491|6416|1436|45|85|196546|6205|38|4380|
|H4|0|6491|0|1635|85|202808|6289|39|4319|
|H5|6491|0|1503|6347|87|196591|6207|38|4380|

H5 uses lagged deposit growth, losing another initial quarter. H3 drops 43 unavailable NIM values from the candidate pool and forms 40 equal-bank medians. The earliest median (6,418 contributions) lacks a prior development quarter, leaving 39 time observations with 6,419 unique contributing banks. No singleton filter applies to national aggregates. The balanced comparisons select on continued reporting. Forward outcomes require reporting at t+1, so attrition may be informative. The development window permits transitions from 2022 to 2023 for retrospective estimation. No outcome extends beyond December 2024.

## Estimands and inference

Use the notation and directional alternatives in the [plan](plan.md). With bank effects α, time effects τ and disturbance ε, the five conditional projections are

- H1. Mᵢₜ = αᵢ + τₜ + β Fₜ Dᵢ,ₜ₋₁ + γ′(D,Z,K,L)ᵢ,ₜ₋₁ + εᵢₜ
- H2. Aᵢ,ₜ₊₁ = αᵢ + τₜ + β Uₜ Lᵢ,ₜ₋₁ + γ′(L,Z,K,A)ᵢ,ₜ₋₁ + εᵢₜ
- H3. median(M)ₜ = α + β Sₜ₋₁ + γ₁ fundsₜ₋₁ + γ₂ GDPgrowthₜ₋₁ + εₜ
- H4. Rᵢ,ₜ₊₁ = αᵢ + τₜ + β Eᵢₜ + γ′(Z,K,A,R)ᵢₜ + εᵢₜ
- H5. Gᵢₜ = αᵢ + τₜ + β Bₜ Kᵢ,ₜ₋₁ + γ′(K,Z,A,deposit growth)ᵢ,ₜ₋₁ + εᵢₜ

Ratios and growth are percentage points. H1 uses the signed change in the quarterly average funds rate. H2 estimates subsequent noncurrent share conditional on prior quality, not a binary transition. H5 uses three negative real GDP growth quarters (2020 Q1–Q2 and 2022 Q1). Exposure slopes vary with a national shock. Identification comes from differential responses after removing common dates, stable institution differences and controls. Complete time effects absorb the common national response. Absolute macro marginal effects are unidentified in these models. H4 uses within-bank deviations in costs net of date effects. H3 uses only aggregate variation in the lagged spread conditional on lagged rate and activity.

[Multiway clustering](https://www.nber.org/papers/t0327) allows dependence within certificates and within dates. Use linearmodels group debiasing for each component and a t reference with the smaller cluster count minus one degrees of freedom. Compare ordinary, heteroskedasticity robust, single-cluster and Bartlett Driscoll–Kraay (4) alternatives. These corrections are approximate with 38–39 dates. A one-way wild bootstrap would omit a dependence dimension and cannot create extra downturn episodes. No bootstrap p-values are claimed. H3 uses corrected Bartlett HAC(4), t(35). The pandemic exclusion compresses the time index for that exploratory HAC comparison. [Holm's procedure](https://www.ime.usp.br/~abe/lista/pdf4R8xPVzCnX.pdf) uses five two-sided tests at 5%. Reserve the untestable fifth slot conservatively with 1 for adjustment only, suppressing its reported p-values. All four available adjusted p-values equal 1. Intervals are pointwise.

## Results and economic significance

![Primary coefficient estimates](../../research/econ/figures/coefficients.png)

See [all test statistics and R-squared measures](../../research/econ/tables/primary.csv) and [scaled contrasts](../../research/econ/tables/effects_bp.md). Each panel observation has equal weight. Within, between and overall fit statistics from linearmodels have distinct denominators and may be negative. Control slopes remain associational.

1. **H1 inconclusive.** A 100 bp rise corresponds to −0.51 bp differential NIM (95% interval −2.70 to +1.68) comparing prior loan/deposit ratios 90.31% and 61.47%. The sign matches funding compression. A grossly dispersed exposure makes the IQR more representative than a 434 pp standard deviation.
2. **H2 inconclusive.** For a 1 pp unemployment rise, comparing 75.20% and 52.96% loan intensity gives −0.12 bp in subsequent noncurrent share (−0.83 to +0.59), opposite the prediction but imprecise.
3. **H3 inconclusive.** A 1 pp steeper lagged curve corresponds to +5.41 bp median NIM (−9.92 to +20.75). One SD of spread corresponds to +3.62 bp. A meaningful negative or positive association remains possible.
4. **H4 inconclusive.** Ten additional expense-ratio points correspond to +0.28 bp next ROA (−0.19 to +0.75), opposite the prediction. The result changes materially after tail treatment.
5. **H5 inconclusive.** The 12.52% versus 9.06% equity comparison implies −2.31 pp differential loan growth. Two-way inclusion–exclusion yielded variance −0.47798. No real SE, t, p or interval exists for this estimate. Raw point estimates remain visible. Bank, quarter and DK standard errors are 0.882, 1.042 and 0.921 per unit. They do not repair the planned test. Negative diagonal estimates also cause missing intervals in exploratory tables.

## Diagnostics

[Independent residualization](../../research/econ/diagnose.py) with pyhdfe and NumPy least squares, or centered aggregate least squares, matches every primary slope within 1e−10. [Diagnostics](../../research/econ/tables/diagnostics.csv) include maximum VIF, correlations of absolute residuals with absolute fitted values, extreme score contributions, residual shape and maximum absolute mean residual by fitted decile. Scores approximate local influence without leverage correction. These are descriptive screens, not independent-error tests.

Maximum absorbed VIF is below 1.15 for all panels and 4.07 for H3. Consecutive residual correlations are 0.629, 0.459, 0.872, −0.180 and −0.028 in order. H2 absolute residual and fitted magnitudes correlate 0.46. H5 residual skewness exceeds 425 and complete-history mean pair correlation is 0.90. The outlying common-date adjustment can itself induce co-movement. Time demeaning and survivor selection preclude interpreting this measure as an ordinary Pesaran test. With clustering and unbalanced histories, naive Breusch–Pagan and independent-pair significance levels are inappropriate. Serial correlations are screens rather than Wooldridge tests.

[ADF diagnostics](../../research/econ/tables/adf.csv) with constant and AIC over up to two lags give p=0.084 for spread and 0.220 for median NIM. Low power limits conclusions about stationarity. Adding a trend changes H3 to −0.229 and differencing to −0.098. Common trends remain a concern.

For H4 compare random intercepts with time dummies and correlated random effects adding bank means of all regressors. The bank-clustered Mundlak joint test rejects zero means coefficients (p<0.001), cautioning against simple random effects. Its covariance ignores cross-bank dependence. An initial two-way joint test was unreliable, so this is exploratory. Other panels compare pooled, bank-only, date-only, TW and exact first differences with date effects. Differencing can amplify noisy ratios. Lagged outcomes in H2 and H4 raise dynamic bias. No credible excluded instrument was established.

## Sensitivity and limitations

[Specification plots](../../research/econ/figures/sensitivity.pdf) · [Exposure contrasts](../../research/econ/figures/marginal.pdf) · [Size splits](../../research/econ/figures/size.pdf) · [Residuals](../../research/econ/figures/residuals.pdf)

- H1 switches positive with asset weighting or dropping 2020–21. Prior assets below versus above $1B give −0.000114 and −0.00150 slopes. These separate estimates do not test equality. A fixed 2015 Q1 exposure gives a precise but tiny −0.0000124 slope for a selected cohort. Positive-only rate changes give −0.000799.
- H2 outside 2020–21 becomes +0.00452 (nominal p=0.044). This exploratory test is sensitive to shock composition and receives no confirmatory interpretation. The panel exclusion applies to origin and outcome dates, allowing pre-origin histories. Requiring every input outside the period would leave H5 without shock support.
- H4 local ROA gives +0.000258. Balanced observations give +0.000935. Clipping financial inputs and outcomes at sample percentiles 1 and 99 gives −0.00849. The tails determine even the direction. No alternative official NIM reconstruction is available.
- H5 certificate 27389 moves from $336 thousand to $7.727 billion in net loans in 2017 Q3, a 2.30 million percent increase despite only 3.2% asset growth. The 50% absolute asset jump exclusion misses it. This warrants reviewing classifications and original filings. [Post-estimation checks](../../research/econ/tables/followup.csv) omit that single growth observation (+0.0895 slope) or use 200 × change / sum of current and prior loans (−0.0115). Omitting each downturn separately also moves the slope. No observation was altered in source.
- Alternative lag fits shift bank inputs back one additional quarter or macro inputs back one quarter for H3. Fixed exposures use initial-quarter reporters and omit the time-invariant exposure main effect. Weighted fits use assets at the bank-control date. No-jump fits screen absolute asset changes of at least 50% at origin, outcome or control dates. These are proxies for structural breaks, without confirmed merger attribution.

## Conclusion

No prespecified relationship is established. Economic relevance cannot be dismissed solely from these p-values. Funding adjustment ahead of policy, endogenous capital choices, omitted portfolio duration, simultaneous credit demand, changing reporter populations, denominator error and revised macro data restrict identification. Further work should audit extreme filings, obtain richer exposure measures and expand independent shock history. The held-out predictive window remains unused. This is retrospective research only.

## Reproduce

From the repository root with populated Phase 6.1 data and the existing Python 3.11 research environment, run the following. On a clean machine install requirements-research.txt first as described in [Phase 6.1](../phase61/README.md). No migrations or refreshes are needed.

```bash
source .venv-research/bin/activate
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
(
  set -e
  set -a
  source .env.history
  set +a
  export PGHOST="$DB_HOST" PGPORT="$DB_PORT" PGUSER="$POSTGRES_USER"
  export PGDATABASE="$POSTGRES_DB" PGPASSWORD="$POSTGRES_PASSWORD"
  python -m research.econ.run
  python -m research.econ.diagnose
  python -m research.econ.explore
  python -m research.econ.report
  python -m pytest -q research/econ
)
python -m research.econ.books
```

The square-root warnings from linearmodels reflect invalid variance entries. Missing intervals are retained. The notebooks rebuild exhibits from saved estimates and each runs in a new kernel. LaTeX fragments use booktabs and longtable. The CSV files retain full precision.
