# Phase 6.2 pre-estimation protocol

Saved before fitting. Prior Phase 6.1 descriptive evidence informed these choices. This is an internal plan, without independent preregistration. Use historical insured candidates only in 2015–24, at every required bank date. Do not select on future survival. Use available complete cases per equation and remove singleton banks for panel comparisons. Require exact quarterly adjacency. Allow transitions across 2022–23 within development. No holdout access.

Let Z denote log assets, K equity/assets, L net loans/assets, D net loans/deposits, A noncurrent share, E efficiency, R ROA, M NIM, G quarterly net loan growth. Ratios and growth in percentage points. F is the change in quarterly funds rate in pp, U the unemployment change in pp, S the average 10Y minus 2Y spread in pp, B indicates negative quarterly real GDP growth. Each panel equation includes bank and origin-quarter intercepts and an additive error. Controls enter linearly with free coefficients.

|Study|Primary equation excluding intercepts and error|Prediction and mechanism|Threats|
|---|---|---|---|
|H1|M(t) = β F(t)D(t−1) + controls D,Z,K,L at t−1|β negative. Loan-heavy funding can reprice more expensively|Deposit mix, duration and anticipatory funding choices|
|H2|A(t+1) = β U(t)L(t−1) + controls L,Z,K,A at t−1|β positive. Borrower income losses may expose intensive lenders|Forbearance, regional cycles and portfolio adjustment ahead of layoffs|
|H3|median M(t) = intercept + β S(t−1) + lagged funds level and real GDP growth + error|β positive from maturity transformation|Expected policy, duration and changing composition can drive both series|
|H4|R(t+1) = β E(t) + controls Z,K,A,R at t|β negative if operating costs persist|Shared income components, expected losses and reverse cost adjustments|
|H5|G(t) = β B(t)K(t−1) + controls K,Z,A,deposit growth at t−1|β positive if buffers support intermediation|Capital planning, loan demand, mergers and few contractions|

For each study H0 is β=0 versus the directional theory above. Use two-sided 5% tests with Holm adjustment over exactly five primary slopes. Effects are linear partial associations. Interactions measure differences in slopes per pp of exposure, H4 a within-bank conditional slope and H3 a partial aggregate time-series slope. Causal interpretation would require conditionally exogenous variation, stable measurement, ignorable selection and adequate support. These are unverified, particularly for lagged dependent variables.

Equal bank-quarter weights. Primary panel inference uses two-way clustered covariance with finite cluster corrections and t reference on smaller cluster count minus one. H3 uses corrected Bartlett HAC(4) and residual t. Compare alternative covariance methods, simpler estimators, correlated effects, differencing, balance, clipping at 1/99, asset weights, size strata, lag choices, fixed initial exposures, pandemic exclusions and large jumps. All nonprimary fits and diagnostics are exploratory. Do not replace unstable primary estimates. Use only identified contrasts under time effects.
