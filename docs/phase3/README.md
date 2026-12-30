# Historical financial warehouse

The December 2026 development build covers 2015 Q1 through 2026 Q3. The [source dictionary](../../FDIC.md), [complete field missingness](../history/missing.csv), [quality counts](quality.csv), [population statistics](population.csv) and [bank validation panel](validation.csv) accompany this guide.

## Reproduce in isolation

From the repository root in the locked Python 3.11 environment with the historical database running:

```sh
set -a
source .env.history
set +a
export DBT_SCHEMA=phase3_dev
python -m scripts.phase3_source
TEST_DOCKER=1 python -m pytest -q
cd banking_warehouse
dbt build --profiles-dir profiles --vars '{historical: true}'
dbt docs generate --profiles-dir profiles --vars '{historical: true}'
dbt docs serve --profiles-dir profiles --port 8081
```

The separate input schema stores a frozen BankFind supplement keyed by certificate and date. The loader reads the existing successful financial calendar, caches one API projection per period under ignored data/raw/phase3 and inserts missing keys only. Reusing the cache avoids redownloads. It does not update revisions. Compare a new vintage in a separate input schema before replacing any frozen data. Metadata and ratios were fetched separately from raw. Coverage and matching ASSET and NETINC are enforced, but other fields could have changed between requests. Without the historical variable the base build retains unsupplemented data, with unknown population and null supplemental measures. Always supply the variable for this analysis. Existing analytics tables are not promoted or replaced. Build in an isolated schema and require a successful complete build before any release. dbt does not roll back an entire failed graph.

## Architecture

```mermaid
flowchart LR
  Raw[Raw JSONB and run ledger] --> S[Typed staging]
  S --> L[Latest successful period revision]
  L --> T[Quarter calendar and prior values]
  Extra[BankFind historical supplement] --> T
  T --> F[Bank quarter fact]
  F --> K[Performance and subject marts]
  F --> P[Population and concentration]
  K --> Q[Quality and peers]
  Directory[Latest directory] --> Bank[Bank dimension]
  Bank --> K
  Bank --> Snap[Observed directory snapshot]
```

```mermaid
erDiagram
  DIM_BANK ||--o{ FCT_BANK_FINANCIALS : cert
  DIM_REPORTING_DATE ||--o{ FCT_BANK_FINANCIALS : report_date
  INGESTION_RUNS ||--o{ FCT_BANK_FINANCIALS : ingestion_run_id
  FCT_BANK_FINANCIALS ||--o| SUPPLEMENT : cert_and_date
  DIM_BANK ||--o{ SNAP_BANK_ATTRIBUTES : cert
  FCT_BANK_FINANCIALS ||--|| MART_BANK_KPIS : cert_and_date
```

Keys are logical dbt relationships. The bank dimension combines directory and historical certificates. First and last observations are sample boundaries, not opening or closure dates. Directory match means a certificate joined, regardless of name completeness. Snapshot checks remain limited to name, city and state. Validity is observation time only. Changes in financial sample boundaries must not create spurious directory versions. Quarter IDs equal 4 × year + quarter. Size bands use nominal quarter-end assets in dollars with lower boundaries inclusive at $1B, $10B and $100B. A bank may change peers each period.

## Reporting scope

[BankFind schema](https://api.fdic.gov/banks/docs/risview_properties.yaml) defines the reporting-date insurance flag INSFDIC and BKCLASS. [QBP scope and definitions](https://www.fdic.gov/quarterly-banking-profile/qbp-notes-users-first-quarter-2025.pdf) exclude uninsured reporters, foreign branches and nondeposit trust companies in the usual universe. Use original quarterly classifications, never today's directory status. Assign uninsured first (NC in this sample), then OI foreign branches. Active insured N, NM and SM commercial banks and SB, SI and SL savings institutions are candidates. Anything else stays unknown. No direct QBP membership flag or independent trust exclusion was established. Of 244,615 observations, 241,342 are candidates, 2,850 uninsured and 423 foreign branches. None were unclassified.

| December | All | Uninsured | OI | Candidates | Published Q4 2025 vintage |
|---|---:|---:|---:|---:|---:|
|2015|6255|64|9|6182|6182|
|2016|5983|61|9|5913|5913|
|2017|5738|59|9|5670|5670|
|2018|5473|58|9|5406|5406|
|2019|5244|58|9|5177|5177|
|2020|5067|56|9|5002|5002|
|2021|4904|56|9|4839|4839|
|2022|4773|58|9|4706|4706|
|2023|4658|62|9|4587|4587|
|2024|4560|64|9|4487|4487|
|2025|4411|64|9|4338|4336|

The [Q4 2025 historical table](https://www.fdic.gov/quarterly-banking-profile/statistics-glance-historical-trends-fourth-quarter-2025.pdf) shows $25,258B of 2025 assets. The [Q1 2026 QBP, pp. 10 and 15](https://www.fdic.gov/quarterly-banking-profile/quarterly-banking-profile-first-quarter-2026.pdf) reports 4,338 and $25,257.2B for that same year-end. Our $25,257.188B matches the later rounding. The earlier vintage remains a warning. The documents do not identify the two specific changes. Matching totals do not prove identical members.

## Transformation and metric dictionary

[FFIEC schedules RI, RI-B and RC](https://www.ffiec.gov/sites/default/files/data/reporting-forms/FFIEC031_202606_f.pdf) and the FDIC schema above support the monetary and time conventions. Monetary fields are USD thousands. CERT and REPDTE identify each row. ASSET is required. LIAB, DEP, LNLSNET and NCLNLS were complete. EQTOT and all seven flows were unavailable on 799 rows. RBCT1CER was missing on 48,147. Nulls remain null. Additional BankFind inputs are optional, in the same monetary units except percentages, flags and class codes.

The current complete revision is selected before LAG. For NETINC, INTINC, EINTEXP, NONII, NONIX, ELNATR and NTLNLS, Q1 uses YTD directly. Q2–Q4 subtract only the preceding calendar quarter within that year. A missing prior value or period gives null. An observation after a gap can serve as the next baseline. LEAD identifies a subsequent gap. No imputed opening balance or merger adjustment is used. Reported NETINCQ remains distinct. All 56,810 complete income years reconcile. Telescoping confirms arithmetic, not economic continuity.

All calculated ratios are percentages. Divide only by positive denominators, propagate missing operands and allow negative numerators. Reported fields pass through as provided. For grouped returns and ratios use sums of paired eligible numerators and denominators before division. Never sum percentages. Aggregate stocks only within one date, and sum flows across nonoverlapping periods with explicit coverage. Do not mix YTD with quarterly amounts. For growth use the same matched population on both dates. In the following table Q denotes a derived quarter and avg means arithmetic mean of consecutive opening and closing stocks.

| Measure | Formula and interpretation |
|---|---|
| ROA, ROE | 400 × Q NETINC / avg ASSET or avg EQTOT. Simple annualization. Negative average equity suppresses ROE. Endpoint averages can differ from FDIC ASSET2 and EQ2, especially across changes in organization. |
| Net interest income | Q INTINC − Q EINTEXP, additive USD thousands earned after interest costs. |
| NIM | NIMYQ reported quarterly margin in percent, using annualized net interest income over average earning assets. No local reconstruction or portfolio average. A compatible average earning asset series and source adjustments would be required. |
| Efficiency | 100 × EEFFQ / IEFFQ. FDIC adjusted operating expense over operating income. Excludes intangible amortization under QBP conventions. Lower means less expense per revenue dollar. No annualization. |
| Noncurrent loans | 100 × NCLNLS / LNLSGRJ, quarter-end noncurrent share of adjusted gross loans and leases. Not a net loan denominator. |
| Net charge-offs | 400 × Q NTLNLS / avg LNLSGRJ. Annualized realized credit losses net of recoveries. FDIC NTLNLSQR may use different averages or adjustments. |
| Provision burden | 400 × Q ELNATR / avg ASSET. Annualized broad credit cost relative to assets, not solely loan losses. |
| Funding and leverage | 100 × LNLSNET / DEP, 100 × DEP / ASSET, 100 × EQTOT / ASSET. Quarter-end net lending intensity, deposit funding and book capital. Not regulatory liquidity or capital measures. |
| Growth | 100 × (current − prior) / prior for ASSET, DEP and LNLSNET. One quarter or four quarters back with exact calendar continuity, no annualization. |
| CET1 | Reported RBCT1CER percentage, no recomputation. Group coverage = 100 × nonnull reporters / all reporters in scope. Calculating pooled CET1 requires regulatory capital and risk-weighted assets. |
| Rolling income | Sum of four consecutive nonnull Q NETINC values. No further annualization. |
| Peers | Quarter × population × asset band. Mean ROA is an equal-bank descriptive statistic. Percentile = 100 × (ascending rank − 1)/(valid count − 1), tied values share rank, singleton null. Asset rank descends. |
| Deterioration | Negative consecutive ROA change or positive noncurrent share change in percentage points. Signals are descriptive, not distress forecasts. |
| Concentration | For each quarter and population, top-five asset share and 10,000 × sum of squared asset shares. Certificates are separate institutions. Neither measure consolidates holding companies or measures local deposit competition. |

## Controls and independent checks

Critical dbt checks cover key integrity, relationships, source values and counts, quarter ends and gaps, annual sums, denominator guards, balance residual above one reported unit, frozen supplement alignment and controlled arithmetic examples. Warning tests flag annual benchmark deviations, changes above 5% in quarterly population, source limitations and published KPI differences. Quality counts are per period. Critical failures block release. Warnings require review. No tests were removed.

The 799 unavailable income/equity rows comprise 423 OI and 376 NC observations. The 84 unmatched certificates include 79 with NC observations and five other certificates. Counts by historical class can overlap as classifications change. All 223 negative equity observations belong to insured candidates, including the 80 where deposits exceed assets. Among 48,147 missing CET1 values, 423 are OI and 725 NC. Missingness does not prove a regulatory election. Certificate 18342 moved from NM in December 2025 to NC in June 2026 with March absent. June income and average balances are null. September income resumes at 9,433.

[Validation panel](validation.csv) stores bank-level comparisons. For CERT 14 in June 2015, raw NETINC 882,414 becomes net_income_ytd. Subtract March 384,208 for 498,206, matching NETINCQ. ASSET values 274,919,084 and 289,425,299 give avg_assets 282,172,191.5. Annualized ROA is 0.7062%, matching ROAQ 0.71% at source precision. Of 243,736 paired quarterly amounts, 561 differ. Another 80 published quarterly values lack a computable local flow. For example CERT 364 in June 2015 yields −401 versus 220. Preserve both. Possible reporting changes and amendments require filing-level evidence. Different average equity accounts for part of the ROE differences. No bank-specific cause is assumed.
