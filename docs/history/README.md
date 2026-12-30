# FDIC historical profile · December 29, 2026

The persistent banking-history PostgreSQL project holds 244,615 bank-quarters from 6,600 certificates across 47 consecutive quarter ends. The source maximum was September 30, 2026. The separately extracted directory has 27,839 distinct certificates. It is an unfiltered directory, not the reporting population.

[Reproduction and resume commands](operations.md) · [Quarter checks](quarters.csv) · [Field missingness](missing.csv) · [Population transitions](population.csv) · [Coverage](coverage.csv)

## Population and capital availability

Each row shows financial certificates by quarter and the observation-weighted share of missing CET1 for that year. 2026 is partial.

| Year | Q1 | Q2 | Q3 | Q4 | CET1 missing |
|---|---:|---:|---:|---:|---:|
| 2015 | 6496 | 6425 | 6345 | 6255 | 0.2664% |
| 2016 | 6193 | 6129 | 6051 | 5983 | 0.2792% |
| 2017 | 5925 | 5856 | 5806 | 5738 | 0.2915% |
| 2018 | 5674 | 5610 | 5544 | 5473 | 0.3049% |
| 2019 | 5428 | 5369 | 5325 | 5244 | 0.3183% |
| 2020 | 5182 | 5131 | 5098 | 5067 | 36.4000% |
| 2021 | 5044 | 5015 | 4979 | 4904 | 37.0625% |
| 2022 | 4861 | 4838 | 4813 | 4773 | 35.2087% |
| 2023 | 4740 | 4714 | 4686 | 4658 | 36.3124% |
| 2024 | 4640 | 4610 | 4589 | 4560 | 37.1922% |
| 2025 | 4536 | 4494 | 4452 | 4411 | 38.9258% |
| 2026 | 4353 | 4314 | 4284 | — | 42.7612% |

Reporters declined every quarter, down 2,212 (34.1%) overall. Changes are net certificate counts. The largest decline was 90 in Q4 2015. Only CERT 18342 reappeared after a gap, between December 2025 and June 2026. A direct BankFind financials query for that certificate in March 2026 returned zero rows. No value was imputed. No conclusions about mergers or failures follow from absence alone.

## Reconciliation

Pilots covered Q1 2015, Q4 2018, Q1 2020, Q4 2022, Q4 2025 and Q3 2026. Resume reused those six runs. All 47 financial runs and one institution run succeeded without rejected rows. Every financial period matched expected, retrieved, stored and fact counts. No invalid keys, unexpected dates, duplicate keys, missing quarters or fact-to-latest-source differences in timestamps or projected amounts were found. There was one successful version per period. Multiple revisions were exercised in the disposable integration test only.

All 27,923 bank dimension keys were unique. The snapshot had 27,923 distinct certificates. The 84 financial-only certificates account for 2,542 bank-quarters, including 60 in the latest period. The directory lookup for 18342 also returned no match. The dimension union preserves referential integrity, but name-based filters can exclude these banks. Do not equate name coverage with key coverage.

## Financial checks

- 243,816 balance sheets were comparable. 236,323 matched exactly and 7,493 differed by one reported unit (USD 1,000 under the working convention). None exceeded the existing tolerance. The 799 untestable observations are excluded from passes.
- No nonpositive assets. Maximum assets were 4,174,631,000 reported units. Negative equity occurred 223 times across 49 certificates, with a minimum of −141,689. All 80 instances of deposits exceeding assets coincided with negative equity. These source values warrant review, not automatic exclusion.
- All 16 projected fields were present as keys. Equity, net income, interest income and expense, noninterest income and expense, credit loss provisions and net charge-offs were explicitly null on the same 799 rows (0.3266% each), covering the same 17 certificates each quarter. This pattern suggests different reporting coverage. The cause was not verified. All other fields except CET1 had zero missing values.
- CET1 was null in 48,147 observations (19.6828%). Missingness rose from 0.3242% in Q4 2019 to 33.4427% in Q1 2020 and reached 45.3548% in Q3 2026. The [FDIC leverage framework guidance](https://www.fdic.gov/resources/bankers/capital-markets/regulatory-capital/cblr-presentation-transcript-2020-02-25.pdf) describes an alternative to risk-based reporting. Timing is consistent with this change but individual elections were not collected. Compare coverage alongside any capital statistics.
- Original YTD flows remain unconverted. See [field conventions](../../FDIC.md). Source counts cannot establish completeness beyond BankFind or rule out later amendments.

## Execution

Financial run durations totaled 151.22 s across a 162.52 s span including pilot checks. Directory ingestion took 6.39 s, overlapping the pilots. PostgreSQL database size grew from 161,494,719 bytes after ingestion to 189,396,671 bytes after reconstruction. These exclude cluster-wide WAL and Docker overhead. dbt reported 0.98 s for eight models, 0.38 s for one snapshot and 0.61 s for 17 passing tests, excluding process startup. All 20 Python tests passed in 7.09 s with Docker enabled.

Prioritize explicit directory-match flags, missingness and conditional balance checks, gap monitoring and historical comparability before adding derived metrics.
