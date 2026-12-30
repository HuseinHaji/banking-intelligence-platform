# Bank structure, profitability and the economic cycle

[Data dictionary and treatment rules](dictionary.md) · [Research design](design.md) · [Statistical tables](../../research/tables/) · [Executed notebooks](../../research/notebooks/) · [Figures](../../research/figures/)

## Population and selection

The December 2026 local build contains 244,615 certificate-quarters covering 2015 Q1 through 2026 Q3. The first 32 quarters form training history, the next eight support validation and the final seven are reserved. Only structural integrity, coverage, missingness and accounting screens extend into the reserved period. No test outcome distributions were examined. The warehouse was previously profiled in earlier phases, so this is a prospective evaluation rule for this project, not a historically unseen data source.

|Sample|Rule|Rows|Certificates|Interpretation|
|---|---|---:|---:|---|
|A|All reporters|244,615|6,600|Includes heterogeneous reporting regimes|
|B|Historical insured candidate at observation date|241,342|6,504|Primary proposed banking sample, membership can change|
|C|B in every one of 47 quarters|193,969|4,127|Continuously eligible survivors only|
|D|All rows in a contiguous spell of at least eight reports|242,530|6,065|Two years for dynamics, excludes short spells|

Samples overlap. Recreate with research.analysis.samples on the ordered extract. C and D use future membership and are restricted to retrospective sensitivity. For forecasting use only consecutive_n known at the origin. Do not select on future reporting. Of 4,187 complete histories, 60 fail continuous eligibility. There are 77 one-report certificates. Only certificate 18342 has an internal gap, in 2026 Q1. The first quarter contains 6,496 reporters and the last 4,284. Across the interval 104 first appear after the start and 2,316 last appear before the end. The boundaries censor true entry and exit. Disappearance cannot distinguish acquisition, closure, charter change or reporting interruption.

The [quarterly audit](../../research/tables/population.csv) counts 492 consecutive class changes, two population changes and 737 absolute asset moves of at least 50%. Large changes warrant combination and filing review before interpreting growth as organic. No merger labels are inferred. Inspect [lengths](../../research/tables/lengths.csv) and [spells](../../research/tables/spells.csv) before restricting duration.

## Statistical methodology

[Summary](../../research/tables/summary.csv) and year, size, by_population and era tables use available observations for each field. Each bank contributes once per observed quarter. Longer histories carry more pooled weight. Annual and era macro tables count quarters once. National series have no separate within-quarter size or population variation. Eras separate 2015–19, the 2020–21 disruption and the 2022–24 tightening and adjustment period. These descriptive cuts do not constitute an event study.

Use sample standard deviation, linearly interpolated quantiles, interquartile range, adjusted skewness and excess kurtosis. Sector series distinguish equal-weight means, end-asset weighted ROA on reporting rows, medians and the ratio of summed noncurrent loans to matched adjusted gross loans. Asset weighting of annualized ratios differs from aggregating income and average assets. Growth uses four-quarter changes in sector sums, including composition effects. Concentration uses the largest ten certificates each quarter, without parent consolidation.

## Findings from 213,771 development rows and 40 quarterly contexts

1. [Size](../../research/figures/assets.pdf) is strongly skewed. Mean assets were $3.799 billion against a median of $246.827 million. The 99th percentile was $40.79 billion.
2. [Profitability](../../research/figures/returns.pdf) had median ROA of 0.98% and median ROE of 9.11%. ROA ranged from −123.58% to 679.49%. Check small denominators before interpreting extremes.
3. [Tail sensitivity](../../research/figures/tails.pdf) is material. Clipping ROA at −2.31% and 7.91% reduced mean ROA from 1.251% to 1.069% and standard deviation from 6.534 to 1.119 percentage points.
4. [Growth](../../research/figures/growth.pdf) reached 17.20% nominal and 15.76% real year over year in 2020 Q4. By 2024 Q4 nominal growth of 1.93% translated to a real decline of 0.77%.
5. [Concentration](../../research/figures/concentration.pdf) edged down from 52.74% in 2015 Q1 to 51.78% in 2024 Q4 even as nominal assets rose from $15.98 trillion to $24.36 trillion.
6. [Funding](../../research/figures/funding.pdf) shifted sharply in 2020. Median net loans to deposits fell from 81.64% at end-2019 to 73.82% at end-2020, recovering to 79.03% at end-2024.
7. [Margins](../../research/figures/margins.pdf) narrowed from 3.73% to 3.34% over 2020. The median was 3.54% by 2024 Q4.
8. [Size groups](../../research/figures/size.pdf) show a 75 basis point median NIM difference between banks below $1 billion and those at or above $100 billion (3.60% versus 2.85%). Business mix may confound this comparison.
9. [Weighting](../../research/figures/weights.pdf) changed 2024 Q4 ROA from 0.96% median to 1.18% equal-weight mean and 1.11% asset-weighted mean. Aggregate noncurrent share was 0.98% against a 0.35% bank median.
10. [Rank correlations](../../research/figures/correlation.pdf) reveal sensitivity to tails. ROA and efficiency correlated at −0.766 by rank and −0.064 in levels. The ratios also share income components.
11. [Quarterly associations](../../research/figures/macro.pdf) were modest between funds and median ROA (0.119), spread and median ROA (−0.311), and unemployment and median noncurrent share (0.266). These contemporaneous associations do not establish causal transmission.
12. [Coverage](../../research/figures/missing.pdf) changed abruptly. Missing CET1 increased from 0.32% in 2019 to 36.40% in 2020 and reached 42.76% in partial 2026. A complete-case filter would change the economic population.

Exact values are in sector, bands, summary, winsor, annual_missing and the correlation CSVs. Figures use public FDIC and FRED data through the governed Phase 5 build. The current warehouse can change on source revision. Archive a dated input snapshot and hashes before formal estimation.

## Reproduction from the repository root

Requires the populated Phase 5 schemas, .env.history, Python 3.11 and the existing locked dbt environment. Skip environment creation if already installed. No scheduler or API refresh is required.

```bash
docker compose --env-file .env.history up -d --wait
python3.11 -m venv .venv-research
.venv-research/bin/python -m pip install -r requirements-research.txt
.venv-research/bin/python -m pip check
(
  set -e
  set -a
  source .env.history
  set +a
  .venv-history/bin/dbt build --project-dir research/dbt --profiles-dir research/dbt
  PGPASSWORD="$POSTGRES_PASSWORD" psql -X -v ON_ERROR_STOP=1 -h "$DB_HOST" -p "$DB_PORT" -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f research/audit.sql
  .venv-research/bin/python -m research.analysis
  .venv-research/bin/python -m pytest -q research/test_panel.py
)
source .venv-research/bin/activate
python -m research.notebooks
TEST_DOCKER=1 DBT_TARGET_PATH=/tmp/bip-p61-tests .venv-history/bin/python -m pytest -q
```

The notebook generator replaces the eight generated notebooks from source and executes each in a fresh kernel. Edit research/notebooks.py for permanent changes. The analysis recreates CSVs and 300 dpi PNG and vector PDF charts. The ignored outputs directory holds local sensitivity data. No model fitting is performed.
