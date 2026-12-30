# Financial validation · historical cutoff September 2026

**Universe.** 244,615 bank-quarters, 47 periods, 6,600 certificates. Each metric has a separate paired denominator. [Exception register](exceptions.csv) includes all 5,870 above-tolerance comparisons and 80 reported-only income cases. [Targeted evidence](filings.csv) contains 608 distinct bank-quarters retrieved from BankFind for income and charge-off exceptions. These are metric events and overlapping keys, not independent banks.

|Metric|Paired|Above precision|Rate|Sign reversals|Official only|
|---|---:|---:|---:|---:|---:|
|Quarter income|243736|561|0.2302%|161|80|
|ROA|237232|656|0.2765%|160|6584|
|ROE|237032|4204|1.7736%|161|6583|
|Net charge-off rate|233130|449|0.1926%|58|6425|

## Governance and evidence

Use mart_validation.preferred for published comparisons, filtered to a single metric. It is the reported value, null if absent, never backfilled with another method. Keep calc for reproducible local diagnostics and retain the existing mart_bank_kpis series. No original differences were corrected away. Income is NETINCQ in USD thousands versus NETINC first differences within a calendar year. The local ratios multiply quarterly income or NTLNLS differences by 400 over consecutive endpoint means of ASSET, EQTOT and LNLSGRJ. ROAQ, ROEQ and NTLNLSQR are reported percentage points. Income is compared exactly at source units. Ratios allow half a hundredth of a point. Relative error is absolute error divided by absolute nonzero official value. A sign reversal is a review priority. These are precision classes, not economic materiality judgments. Do not mix methods, average institution rates to represent pooled returns, or sum YTD flows. See [measure definitions](../phase3/README.md).

[FDIC computational methodology](https://banks.data.fdic.gov/bankfind-suite/help?helpTopic=disclaimers-and-methodologies) distinguishes combined prior-period bases under pooling from purchase and pushdown treatment. [FFIEC reporting instructions, glossary](https://www.ffiec.gov/sites/default/files/data/reporting-forms/FFIEC051_202503_i.pdf#page=494) describe the acquirer's new accounting basis. [BankFind metadata](https://api.fdic.gov/banks/docs/risview_properties.yaml) identifies the comparison fields. Different reporting bases can invalidate subtraction even with consecutive certificate observations. A later API lookup is corroboration, not an original filing archive.

- Of 561 income differences, 508 have a nonzero EQCMRG merger equity movement in the targeted lookup. This is a cumulative indicator and cannot date or prove the cause. The other 53 lack that signal. All targeted NETINC and NETINCQ pairs agreed with stored amounts. 240 reported quarter amounts equal the current YTD, consistent with possible resets. Filing amendments and other changes cannot be separated from a single vintage.
- Certificate 364 had March 2015 NETINC 621 and June NETINC 220. The local result −401 differs from NETINCQ +220 by 621 (282.27%). June INTINC and INTINQ both equal 403. EQCMRG is −4192 and EQCREST zero. The [FDIC history endpoint](https://api.fdic.gov/banks/history?filters=CERT%3A364%20AND%20EFFYEAR%3A2015) lists a class, regulator and Federal Reserve membership change on August 27, after Q2. A basis reset is plausible. Neither its effective date nor an accounting election has been established.
- The 80 uncomputable income observations comprise 28 first observations in Q2, 31 in Q3 and 20 in Q4, plus certificate 18342 in June 2026 following a missing March. Never subtract across the gap.
- Using reported NETINCQ with ASSET2 or EQ2 and fourfold annualization reproduces every flagged ROA and ROE within precision. ROA splits into 239 flow-only, 100 balance-only and 317 joint differences. ROE splits into 233, 3,643 and 328. These are arithmetic explanations only. Different day-count conventions are unnecessary to reproduce these cases.
- All 449 charge-off exceptions reproduce with 400 × NTLNLSQ / LNLSGR2 in targeted evidence after checking NTLNLS and NTLNLSQR. The frozen supplement lacked NTLNLSQ. The database retains its open status for that vintage, while the CSV records the additional evidence. No causal inference about individual mergers follows.

## Reassessment of five findings

Use the active insured candidate classification at period end, excluding OI and uninsured reporters. The sensitivity comparison includes all reporters unless otherwise stated. Rates are nominal, certificate-based and subject to revisions.

1. Population contracts from 6,419 to 4,205, versus 6,496 to 4,284 for all reporters. Counts are not a merger tally.
2. Summed nominal assets rise from $15.778T to $26.650T, versus $15.980T to $26.953T in the wider population. No inflation adjustment.
3. Asset-share HHI rises from 469.84 in December 2024 to 507.69 in September 2026, versus 459.97 to 496.52 overall. This is neither a local deposit market nor consolidated ownership.
4. Nonnull CET1 share falls from 100% to 54.63%, versus 99.74% to 54.65% overall. Missing does not mean zero or establish regulatory election.
5. For September 2026 candidates, consecutive ROA decline plus noncurrent share increase flags 830/4,167 locally, 807 using rounded local ROA, and 805/4,203 using FDIC ROAQ and NCLNLSR. On 4,167 common pairs 804 overlap, 26 are local-only and one official-only. Direction and approximate prevalence are stable. Individual flags and precision matter. These are descriptive signals only.
