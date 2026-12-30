# Predictive dataset 6.2b.1

[Machine-readable manifest](../../research/finalize/manifest.json) · [Exporter](../../research/finalize/freeze.py) · [Reproduction](README.md) · [Financial definitions](../phase61/dictionary.md)

Local files live in research/outputs/6.2b.1, excluded from Git. Read gzip CSV with empty fields as null and t/f as booleans. Order by certificate and date. Read the manifest for PostgreSQL types, release timestamp, financial run references, source binding status, macro run, model hashes and per-file SHA-256. A repeated export in a consistent read-only transaction must match prior metadata and hashes apart from the creation timestamp. Existing versions are never replaced. Fingerprints detect changes but cannot recreate historical filings from an upstream warehouse that has since changed. Preserve the local snapshot.

|Partition|Dates|Rows|Labels|
|---|---|---:|---|
|train|2015 Q1–2022 Q4|176574|Separate|
|validation|2023 Q1–2024 Q4|37197|Separate|
|test|2025 Q1–2026 Q3|30844|Withheld|

The 104 allowlisted columns comprise 32 bank measures and continuity features, 12 macro measures, eight rule-based flags and 52 corresponding null indicators. Six metadata fields remain outside the feature matrix. Use historical eligibility at origin. Do not select survivors or require subsequent eligibility. Retain every reporter for audit. Restrict joins to identical certificate and date. Use only manifest feature keys, never all numeric fields.

## Timing review

- Financial stocks, flows and ratios require released current filings. The latest stored revision may include later corrections. Historical accounting flags require the same inputs.
- Consecutive count only uses prior and current reporting. Lags, changes, year-over-year growth, trailing means and volatility reset at gaps and never use centered windows. Earlier training history can inform validation features.
- Monthly and daily macro means, quarterly GDP and their changes need all required releases. Current revised values and lags are retrospective. An older observation date does not prove availability.
- Each missing indicator inherits its parent's release requirement. A value missing before publication cannot be interpreted as structural absence. No imputation, scaling, clipping or empirical threshold fitting was performed.
- Asset changes of at least 50%, loan changes of at least 100%, their divergence, thin lending below 1% of assets, efficiency outside 0–200%, negative equity and excess deposits trigger review. These flags are screening rules without confirmed event labels.
- Exclude certificate, reporting date, eligibility, population, size band and macro run ID from the fitted matrix. No latest-directory attributes, exits, full histories, future sample membership, post-origin outcomes or residual-based flags enter the allowlist.

Outcomes use the exact subsequent quarter of the same certificate within each partition. Missing reports and final origins retain unavailable targets. Preferred ROA, reported NIM and noncurrent share are percentages. Profit deterioration is a fall of at least 25 bp, quality deterioration a rise of at least 25 bp. Joint deterioration requires both comparisons observed. No test outcome query or label file exists in this release. Access boundaries are enforced by the exporter and project procedure, not database permissions.

## Machine learning readiness checklist

- [x] Release fingerprints verified twice and split-local labels checked.
- [x] Original estimates and research artifacts preserved.
- [x] Development features and reserved inputs separated. No reserved outcome evaluation.
- [ ] Before fitting, specify scoring rules, forecast origin, reporting embargo and population.
- [ ] Fit preprocessing inside chronological training folds. Keep test inputs sealed during model selection.
- [ ] Before real-time claims, reconstruct decision-time filings, release timestamps and eligible economic vintages. Require available training labels.
- [ ] Freeze the model and evaluation protocol before separately authorizing test-label creation.

Ready for retrospective predictive experiments under those safeguards. Genuine point-in-time deployment remains unverified.
