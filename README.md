# Banking Intelligence Platform

**[Open the interactive banking atlas](https://huseinhaji.github.io/banking-intelligence-platform/)** · [Open the Streamlit dashboard](https://banking-intelligence-platform-kbybc7urmu6uzjqohfcqee.streamlit.app/)

Explore US bank balance sheets, compare an institution with its peers and inspect how a fixed monitoring model performed on later quarters. This portfolio project connects Python ingestion, PostgreSQL, dbt, Airflow, React and Streamlit.

**244,615 bank-quarters · 6,600 FDIC certificates · 2015 Q1 through 2026 Q3**

## Explore the data

Use the [3D asset landscape](https://huseinhaji.github.io/banking-intelligence-platform/#Landscape) to select a bank, then compare its financial history with size-matched peers. The table shows exact balances in USD thousands. Tower heights follow the square root of assets. The layout is illustrative.

The [React frontend](frontend/README.md) runs entirely in the browser. Both applications use the same FDIC snapshot and recorded evaluation results. GitHub Pages serves the compiled site from the root of `gh-pages`. Streamlit Community Cloud runs `hosted/app.py` from `main`.

## Run the Streamlit dashboard

From the repository root with Python 3.11 on macOS or Linux, run

```bash
python3.11 -m venv .venv-demo
source .venv-demo/bin/activate
python -m pip install -r hosted/requirements.txt
python -m hosted.check
python -m streamlit run hosted/app.py
```

No database, API keys or secrets are needed. Start with **Sector overview**, switch to **All reporters**, then use **Bank explorer** to compare a certificate with other banks in its quarterly asset band. **Data quality** shows which ratios are available. **Macro context** links to external sources. **Model evaluation** uses recorded results independent of the dashboard filters.

## What the data show

In 2026 Q3, 4,205 of 4,284 reporters met the historical active, insured and bank-class criteria (N, NM, SM, SB, SI or SL). They reported $26.65 trillion in assets. Median annualized ROA was 1.29% and the median noncurrent loan share was 0.48%. Assets are quarter-end sums. Ratios are unweighted institution medians with missing observations excluded. Certificates identify institutions, not consolidated holding companies. Directory names can reflect later changes.

### Retrospective monitoring experiment

**This is a retrospective research demonstration, not an operational failure or default prediction system.** The joint event requires a decline in ROA and a rise in the noncurrent loan share of at least 0.25 percentage points each, at the exact next quarter for the same certificate.

The frozen compact classifier (6.3.1, dataset 6.2b.1) ranked banks within each quarter. At 10% review capacity, known-outcome precision moved from 10.71% in validation to 10.88% in the reserved sample. Six usable origins from 2025 Q1 through 2026 Q2 produced 26,118 eligible cases. Of 2,614 reviews, 268 were confirmed events, 2,195 were negatives and 151 remained unknown. That represents 10.25% confirmed yield, 31.20% recall and 3.25× lift among known outcomes.

Only six quarterly environments were observed. Later data revisions, incomplete publication timestamps and missing outcomes limit real-time interpretation. The final quarter lacks a subsequent observation. The reserved period has been consumed. See the [evaluation report](docs/phase64/README.md) and [capacity results](docs/phase64/capacity.csv).

## Architecture

```text
FDIC BankFind → banking_pipeline → PostgreSQL raw → banking_warehouse (dbt)
                                                      ↓
                                     institution dimension + bank-quarter facts
                                                      ↓
                                  financial KPIs → FDIC extract → Streamlit
research → frozen evaluation tables ────────────────────────────→ Streamlit
```

The [local setup guide](LOCAL_SETUP.md) covers database configuration, historical ingestion and optional orchestration. The local macro extension uses separate transformations in macro_warehouse. The hosted entry point always selects the packaged FDIC extract. It never schedules a refresh or trains a model. Historical research notes reference locally generated files, including notebooks, model binaries and macro tables, which are excluded from this edition.

## Sources and reuse

The [FDIC financial reports](https://catalog.data.gov/dataset/institution-financial-and-regulatory-data) and [institution directory](https://catalog.data.gov/dataset/fdic-institutions-name-and-location) are listed as public domain. The compressed extract contains 16 bank fields, including derived KPIs and classifications. It is an independent analysis without agency endorsement.

Local research referenced FRED, Federal Reserve Bank of St. Louis, including the Federal Reserve Board’s [FEDFUNDS](https://fred.stlouisfed.org/series/FEDFUNDS), BLS [UNRATE](https://fred.stlouisfed.org/series/UNRATE) and [CPIAUCSL](https://fred.stlouisfed.org/series/CPIAUCSL), BEA [GDPC1](https://fred.stlouisfed.org/series/GDPC1) and the Federal Reserve Bank of St. Louis’s [T10Y2Y](https://fred.stlouisfed.org/series/T10Y2Y). The original mixed snapshot and macro series are excluded. Review [FRED terms](https://fred.stlouisfed.org/legal/) and obtain any required permissions before using economic data, particularly for software or model development.

## Community Cloud

Select the public repository, branch `main`, entry point `hosted/app.py` and Python 3.11. Leave secrets empty. Streamlit resolves [dependencies beside the entry point](hosted/requirements.txt). For updates, review the extract and attribution, refresh the expected results in the check script, test locally and push reviewed changes to main. Delete the app from its Community Cloud workspace menu to stop hosting. The public GitHub copy remains separate.
