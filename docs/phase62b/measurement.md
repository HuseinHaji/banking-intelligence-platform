# Financial measurement investigation

## Certificate 27389

The [FDIC financial API](https://api.fdic.gov/banks/financials?filters=CERT%3A27389%20AND%20REPDTE%3A%5B20170331%20TO%2020171231%5D&fields=CERT,NAME,REPDTE,ASSET,LNLSNET,FREPO) and [history endpoint](https://api.fdic.gov/banks/history?filters=CERT%3A27389) were checked directly. The [financial extract](../../research/finalize/tables/financials.csv) and [institution events](../../research/finalize/tables/history.csv) retain query URLs. The [FDIC dictionary](https://api.fdic.gov/banks/docs/risview_properties.yaml) identifies net loans and leases (LNLSNET), federal funds and repos (FREPO), and quarterly efficiency expense and income (EEFFQ and IEFFQ).

|2017 quarter|Net loans ($000)|FREPO ($000)|Assets ($000)|
|---|---:|---:|---:|
|Q1|6,382,925|2,239,300|8,980,568|
|Q2|336|8,277,341|8,574,091|
|Q3|7,726,602|711,656|8,850,937|
|Q4|4,013,924|4,855,297|9,289,511|

The institution reported under Wells Fargo Financial National Bank in 2017. The history feed has five records, including a 2019 name event for Wells Fargo National Bank West and no 2017 event. Net loans rose $7.726266B while FREPO fell $7.565685B. Combined balances rose only $160.581M and assets increased $276.846M. The Q4 partial reversal and March balances reinforce the importance of portfolio mix. Reclassification, transfers or temporary placement are plausible. The aggregates do not identify a transaction or establish a filing error or merger. Retain the report, flag the discontinuity and request filing-level support before attributing organic growth.

The [investigation register](../../research/finalize/tables/register.csv) combines the five largest absolute ratios and five largest absolute row scores per equation, deduplicated to 17 rows. Amounts are USD thousands and ratios percent. Prior amounts require an adjacent filing. An empty prior is unknown. Scores are linear influence contributions, not actual deletion effects. Certificate 27054 moved from 136 to 28,339 in 2018 Q1. Certificate 57083 moved from 25,748 to 4,616,106 in 2023 Q4. These large movements have different initial scales. Their economic causes remain open.

## H5 measurement

The [matrix](../../research/finalize/tables/matrix.csv) reports slopes per percentage point of prior equity/assets in contractions relative to other dates. L is net loans and A assets. Subscript 0 denotes the previous report. New definitions use original exposure controls and adjacency. All intervals are pointwise.

|Outcome|N|Slope|95% interval|
|---|---:|---:|---|
|100 × change / positive L₀|196591|−0.6669|Unavailable|
|100 × ln(L/L₀), both positive|196571|+0.0494|−0.0064 to +0.1053|
|200 × change / (L+L₀), L≥0, L₀>0|196591|−0.0115|−0.0861 to +0.0630|
|100 × change / A₀|196591|−0.0395|−0.1385 to +0.0596|
|Conventional with L₀ at least 1% of A₀|196404|+0.1141|−0.1071 to +0.3352|
|Original 1st/99th percentile sensitivity|196591|−0.1054|−0.2928 to +0.0820|

Log growth excludes zero endpoints. Symmetric growth bounds changes, while scaling by assets measures balance-sheet allocation. The illustrative 1% floor screens thin portfolios and changes sample composition. The original winsor comparison clips controls and outcomes in the estimation sample. None of these retrospective choices changes the predictive files.

## H4 measurement

Certificate 59265 in 2021 Q3 recorded 1,094 expense on income of 2, yielding 54,700%. Certificate 9070 in 2016 Q3 recorded 516 on 3, yielding 17,200%. Small denominators amplify even modest expenses. Other large score contributions such as 33831 occur at comparatively ordinary ratios.

Replacing the ratio by both quarterly flows as percentages of current assets gives [joint estimates](../../research/finalize/tables/components.csv) on 202,808 rows. An extra 0.1 percentage point of expenses corresponds to −0.257 pp subsequent annualized ROA holding income fixed. The same increase in income corresponds to +0.291 pp holding expense fixed. These measures share earnings components and an asset scale with profitability. Persistence can generate these signs even without managerial efficiency effects. The original slope of +0.000280 becomes −0.008493 after retrospective clipping. Preserve raw measures and compare decompositions separately.

Offline register refresh uses `python -c 'from research.finalize.investigate import register; register()'` with the database environment loaded.
