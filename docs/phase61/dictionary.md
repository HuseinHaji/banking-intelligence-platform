# Research dictionary and treatment rules

The [panel](../../research/dbt/models/panel.sql) contains 51 columns. The [features](../../research/dbt/models/features.sql) relation extends this to 89. [Outcomes](../../research/dbt/models/outcomes.sql) are separate. Join on cert and report_date only after establishing the permitted sample. See [financial conventions](../phase3/README.md), [governance](../phase31/validation.md) and [economic series](../phase4/README.md).

## Inputs

Use the later of all required input releases for availability. Bank stocks refer to quarter end, flows to the quarter, ratios to the reporting period. All require a released filing. National averages require publication of the final component, with later revisions excluded in prospective work. Missing inputs remain missing. Each row below specifies additional handling.

|Fields|Definition and use|Missing or leakage policy|
|---|---|---|
|cert, report_date, quarter_id|Certificate, quarter end, sequential quarter key|Reject missing or duplicate key. Certificate continuity does not imply constant ownership|
|population, eligible, bank_class|Historical class and candidate flag from active insured N, NM, SM, SB, SI or SL reporters|Unknown status stays outside B. All historical classes present|
|directory_match|Current directory coverage|2,542 rows unmatched. Keep historical reports. Exclude current lookup from prediction|
|asset_band|Nominal assets below $1B, $1–10B, $10–100B or at least $100B, lower bound inclusive|Recompute at each filing. Never assign final size retrospectively|
|total_assets, total_deposits, total_equity|USD thousands, size, funding and book capital|Require positive assets. Preserve zero deposits and negative equity. Suppress equity-based calculations if equity unknown|
|net_loans, gross_adjusted, noncurrent_loans|USD thousands, net credit, adjusted gross exposure and noncurrent balance|Do not substitute net for gross. Preserve reported zeros|
|income_q, credit_provisions_q|USD thousands, preferred quarterly earnings and calculated credit cost|Do not substitute YTD flows. Missing provisions stay unknown|
|roa_pct, roe_pct, chargeoff_pct|Preferred annualized reported returns and charge-off rate in percent|Keep absent official measures null. Inspect thin equity and small loan books|
|reported_*, calc_*|Official and calculated counterparts for income, ROA, ROE and charge-offs|Compare matched rows. Calculated Q1 flow equals YTD, otherwise difference same-year consecutive YTD. Local annualized rates use 400 times quarterly flow over positive average assets, equity or adjusted gross loans|
|reported_nim_pct|Official annualized margin on earning assets, percent|No proxy denominator|
|efficiency_pct|100 × adjusted operating expense / income, cost intensity|Require positive income. Inspect unusually small denominators|
|noncurrent_pct|100 × noncurrent loans / adjusted gross loans, asset quality|Require positive adjusted exposure|
|net_loans_deposits_pct, equity_to_assets_pct|100 × net loans / deposits and 100 × equity / assets, funding and solvency|Positive denominators only. Preserve negative capital ratios|
|cet1_pct|Reported regulatory common equity tier 1 ratio in percent|48,147 missing. Report coverage by period, keep separate restricted-sample analyses|
|funds, unemployment|Quarter averages of monthly percentages, monetary conditions and labor slack|Require all three months for each series|
|cpi, inflation_pct, real_assets_2015q1|Mean CPI index, 100 × (CPI / four-quarter lag − 1), nominal assets × base CPI / CPI in constant USD thousands|Suppress incomplete CPI and dependent transformations|
|gdp_qoq_pct|100 × (real GDP / previous quarter − 1), nonannualized activity|Require both quarters from one information set|
|spread|Mean daily ten-year minus two-year Treasury yield in percentage points|Use governed daily coverage. Missing spread leaves inversion unknown|
|run_id, split|Macro run provenance and calendar partition|Administrative fields excluded from predictors|

## Derived features

All bank lags use consecutive observations of that certificate. A new spell starts after a gap. Current information is included through t only. Retrospective economic data use the latest revised vintage.

|Feature family|Formula and economic rationale|Timing and risk|
|---|---|---|
|spell, consecutive_n|Quarter index minus row number, and number observed in current spell|Order within certificate. Use elapsed history only|
|log_assets|Natural log of positive USD thousands to reduce scale skew|After filing. Keep nonpositive missing|
|total_assets, total_deposits, net_loans with _qoq_pct or _yoy_pct|100 × (current / prior − 1) over one or four intervals, expansion and funding growth|Require positive base and contiguous history. Flag structural jumps|
|lag_*|Previous ratio or macro value, persistence and delayed transmission|Require t−1 in spell and available vintage|
|mean4_*|Mean of t−3 through t, smoother cycle signal|Require four complete values. Never center windows|
|sd4_roa|Sample SD of same four returns in percentage points, earnings instability|Require four reported ROAs|
|change_roa, change_noncurrent|Current less previous percentage in percentage points, profitability and credit momentum|Current filing required|
|funds_change_bp|100 × change in quarterly funds percentage, policy movement|Both complete macro quarters required independently of bank entry|
|inverted|One if mean spread below zero, otherwise zero for known values|Quarter mean, distinct from any inverted day|
|size_x_*|Natural log assets times each macro variable, differential exposure|Later release controls. Prefer predetermined size for identification|

Lag and mean families cover ROA, ROE, NIM, noncurrent, efficiency, loans/deposits, equity/assets, CET1, charge-offs and the five macro variables. Interactions use funds, unemployment, inflation, real GDP growth and spread. Their units are the original units multiplied by log size.

## Missingness and outliers

The 879 missing local income calculations include 799 missing official incomes and 80 additional unavailable differences. Entry during the year and an internal gap interrupt de-accumulation. Current directory coverage could depend on later exit. CET1 reporting coverage changes are consistent with changes in eligibility or reporting practice. The data cannot establish individual elections or a formal missingness classification. October 2025 missing CPI and unemployment inputs leave 2025 Q4 quarterly means, inflation and real assets unknown under the completeness rule. Never fill these from later months. Use available-case descriptions and report the matched sample for each comparison.

[Accounting checks](../../research/audit.sql) found 223 negative equity rows across 49 certificates, including all 80 deposits-above-assets rows. All reconcile to liabilities plus equity. Negative equity can permit liabilities and even deposits to exceed assets. Preserve values and compare results with flagged rows removed separately. These observations alone cannot establish regulatory status.

[Tail counts](../../research/tables/tails.csv) use 1.5 IQR beyond quartiles, outside the 1st and 99th percentiles and absolute modified deviation above 3.5 using 0.67449 times distance from the median divided by MAD. Zero MAD leaves that diagnostic undefined. Inspect filing units, denominator and discontinuities before exclusion. [Winsorized summaries](../../research/tables/winsor.csv) cap only copies at pooled development percentiles. Local sensitivity.csv.gz holds nine optional ratio copies. Fit all thresholds, scaling and any future missing-data rules inside each training fold only.
