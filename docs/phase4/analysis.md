# US banking and economic conditions, 2015 Q1–2026 Q3

The [panel](panel.csv) has one national row and four asset bands per quarter. Use size_group=all for national comparisons. Each quarter has one vote after averaging available bank measures equally within the historical insured-candidate population. Coverage columns show eligible nonnull observations. Membership and asset bands can change. Macro variables are national and repeated bank records are not additional economic observations. These are exploratory comparisons of revised data, with no causal interpretation or statistical testing.

|Comparison|Quarters|Mean quarterly bank measure|
|---|---:|---:|
|FEDFUNDS below 1% / at least 4%|19 / 11|Reported NIM 3.520% / 3.662%|
|Unemployment at least 5% / below 5%|10 / 36|Noncurrent loan share 1.064% / 0.891%|
|Negative / nonnegative real GDP growth|3 / 44|Preferred annualized ROA 1.086% / 1.158%|
|Negative / nonnegative mean Treasury spread|9 / 38|Preferred annualized ROA 1.168% / 1.149%|

The rate comparison omits the middle 17 quarters. Unemployment omits Q4 2025. Only three GDP contraction quarters are available. Negative mean spread is different from any day of inversion. The small ROA difference across yield-curve groups does not establish a stable relationship.

|Nominal assets|NIM below 1% funds|NIM at least 4% funds|ROA in negative GDP quarters|ROA otherwise|
|---|---:|---:|---:|---:|
|Under $1B|3.526%|3.703%|1.107%|1.151%|
|$1B to under $10B|3.499%|3.530%|1.062%|1.192%|
|$10B to under $100B|3.491%|3.490%|0.474%|1.171%|
|$100B and above|2.914%|3.510%|0.645%|1.204%|

For candidates, assets grew from $15.778T to $26.650T nominally (+68.90%). Expressed in 2015 Q1 consumer purchasing power, the endpoint was $18.756T (+18.87%). CPI is a consumer-price deflator, not a bespoke bank asset price index. No real total is shown for Q4 2025. All 4,411 financial rows of that quarter retain their nominal balances.

## Vintage check and reconciliation

The exact 2025-12-31 ALFRED snapshot reports 2025 Q3 GDPC1 of 24,024.957 versus 24,112.966 in the December 2026 retrieval. Q4 GDP was unavailable in the former and 24,125.479 in the latter. The older snapshot has 231,664 financial rows through December 2025 and no financial dates beyond the cutoff. This is a fixed information set applied to later-assembled bank history. It is not a quarter-by-quarter backtest.

Current FRED supplied 5,108 rows (186 blanks). ALFRED supplied 4,810 (175 blanks). The calendar recorded 11 incomplete series-quarters across both views. In the 47-quarter financial window 46 latest quarters have all five levels. The latest bank context contains 244,615 unique keys. Bidirectional row checks and sums of assets, deposits and YTD income matched the financial source. Sums across periods are control checks only.
