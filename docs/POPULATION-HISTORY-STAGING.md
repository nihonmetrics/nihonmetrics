# #16 — Single-vintage historical population totals (2000–2024)

Status: **private staging only; no publication.** This document describes
the pre-review candidate preparation at PR #32. The subsequent
[exact owner A/B review](POPULATION-HISTORY-REVIEW-V1.md) admits only that
unchanged candidate when replay and the current review dates pass. The existing
[2021–2024 release](https://github.com/nihonmetrics/demographics/releases/tag/population-totals-v1)
remains immutable. No source PDF, workbook or official observations are
committed.

## Source and exact scope

The Bureau's [2024 Population Estimates results page](https://www.stat.go.jp/data/jinsui/2024np/index.html)
(2025-04-14) links the ordinary [results summary PDF](https://www.stat.go.jp/data/jinsui/2024np/pdf/2024gaiyou.pdf#page=2).
This is a different source from the e-Stat viewing-format workbooks.
The local source key is `bureau-2024np-table2` (not an agency file ID);
the actual table identifier is the file, printed page 2, 表2
(総人口の推移（2000年～2024年）). Only the 25 literal factual total
cells under 10月１日現在人口 are selected. Year is 年次, the unit is
千人, and geography is national (the candidate JP code is assigned,
not extracted). All ages and both sexes, point-in-time October 1,
annual. No denominator, imputation, interpolation, nationality subtotal,
age/sex breakdown, migration, natural change, rate, graphic or text
reproduction. Store integers scaled by 1000, retaining source precision.

Source byte pin: `3031cd2d5347371865f2b816ecc1794244a699a90f8007bfe552c689b9014b5d`,
742093 bytes, 15 physical PDF pages, retrieved 2027-01-01T01:58:00Z
through the official PDF link using browser document export. The page
title, original column headers, year order, row count, numeric grouping,
census footnote markers and exception footnotes are checked by the pinned
pypdf 6.21.4 layout extraction. The byte pin prevents a different
edition or format from inheriting the mapping. Source PDF remains local.

Footnote 5 marks 2000, 2005, 2010, 2015, 2020 as census populations.
Footnote 1 states net population change through 2020 includes intercensal
adjustment; corrected Table 1 independently confirms the selected totals.
The historical workbook notes 2020 census result with imputation.
Do not infer annual original editions or underlying correction values;
the publication vintage is April 2025 for every selected PDF cell.
The canonical semantic entry conservatively marks the benchmark and
following estimate transition for each census; no automatic cross-series
or cross-boundary comparability is granted.

## Source-specific rights candidate

Rechecked the [Bureau copyright policy](https://www.stat.go.jp/info/riyou.html)
(PDL 1.0; 2025-03-07) and [e-Stat terms §1](https://www.e-stat.go.jp/en/terms-of-use)
on Jan 1 JST. Numerical facts and simple tables are distinguished from
copyright-protected expression; applicable reuse conditions include
source citation and indication of processing, with exceptions including
third-party rights and separately restricted content. The PDF is hosted
by the Bureau, not supplied via e-Stat API; no API credit. PDF Table 2
notes identify MHLW Vital Statistics (note 2) and Immigration Services
Agency immigration statistics (note 3) for other columns. **Those columns
and all protected expression are excluded.** The selected total is the
Bureau's published population figure, not a sum from those columns.
No separate restriction or third-party credit was observed on the selected
total column; this is a proposed exact facts-only rights scope, subject
to named human exception/rights review. No blanket license or warranty.

The earlier Bureau rendered-text evidence snapshot (captured 2026-12-30
23:06:53Z, not claimed HTTP response bytes) is pinned:
`603a2e0e74acfffd0e0b7587f8179069be15e384af19386fb7e4d4b4c3fee83b`.
The live primary terms were independently rechecked. PDL-1.0 in the
scope is the contract terms reference, not a relicensing of source facts.
Use the exact publisher, table, page, edition, URL, access date and
"Processed by NihonMetrics" attribution and conversion disclosure from
the mapping. Independent project, no endorsement.

## Historical inventory, separate vintages

The new source contributes one 25-year table, with 21 additional years
relative to the public 2021–2024 cohort. The other sources remain
diagnostics or held, even when they agree. Local source IDs and dates follow
the earlier [source dossier](POPULATION-ESTIMATES-RIGHTS-DOSSIER.md)
and [total staging checkpoint](POPULATION-TOTALS-STAGING.md).

| Years | Exact source | Evidence / disposition |
|---|---|---|
| 1920–2000 | e-Stat [000000090261](https://www.e-stat.go.jp/stat-search/files?stat_infid=000000090261), Table 1, 2007-12-18 | 81 distinct years and 81 numeric total cells, no absent year in Table 1. 1940 adjusted census; 1945 corrected survey **Nov 1** and excludes Okinawa through 1971; 1947 extraordinary census; sex estimates absent 1941–46. Separate historical geography/date definitions required. Exact 2000 cell D91 agrees with PDF. No years before 2000 staged here. |
| 1972–2000 | e-Stat [000000090264](https://www.e-stat.go.jp/stat-search/files?stat_infid=000000090264), Table 4, 2008-01-11 | Prior exact Table1/4 comparison: 29 years, 6 exact, 23 different. Unresolved revision/scope; do not substitute age totals for corrected totals. |
| 1920–2000 archive | e-Stat [000000090263](https://www.e-stat.go.jp/stat-search/files?stat_infid=000000090263), Table 3, 2008-01-11 | Embedded material; excluded. |
| 2000–2020 | e-Stat [000013168601](https://www.e-stat.go.jp/stat-search/files?stat_infid=000013168601), Table 1, 2022-07-20 | Viewing-only route; private diagnostic. All 22 original row occurrences (21 distinct years; 2015 appears twice) exactly agree with PDF. Source footnotes mark intercensal correction and census. |
| 2000–2020 | e-Stat [000013168604](https://www.e-stat.go.jp/stat-search/files?stat_infid=000013168604), Table 4, 2022-07-20 | Viewing-only diagnostic; among 22 occurrences, 10 agree and 12 differ (2001–04, 2006–09, 2011–14). Preserve differences; no automatic choice or combined output. |
| 2021–2024 | e-Stat 000032191042, 000040045487, 000040166025, 000040268910 | All four previously published selected original edition totals exactly agree with PDF; no inheritance of v1 review or change to v1. |
| 2025 | e-Stat [000040526742](https://www.e-stat.go.jp/stat-search/files?stat_infid=000040526742), 2026-11-20 | Viewing-format, distinct Census-base scope/revision; not appended to corrected 2000–2024 vintage. Recheck actual new base and any later intercensal adjustment independently. |

Exact diagnostic raw pins from earlier controlled local inspection are
verified on replay for every diagnostic used in this increment. The older
1972–2000 comparison and 2025 holdings are recorded from the prior
checkpoint, not new acquisition. The Bureau's own [method explanation](https://www.stat.go.jp/english/data/jinsui/1.html)
describes census reference and correction; the [2024 source itself](https://www.stat.go.jp/data/jinsui/2024np/index.html)
is authoritative for this table's edition. See the source dossier for
exact workbooks, routes, pins and retrieval evidence.

### Preserved exact earlier archive pins

All the following are previous local file byte digests, not new data or
authority. Earlier retrieval receipts identify the exact catalog and route;
the last three listed were viewing-format (fileKind=4), the first three
ordinary (fileKind=0).

| File ID | Bytes | SHA-256 |
|---|---:|---|
| 000000090261 | 18283 | `ae796bc30f543f883bae2420a1a0070db6352eb2914c056e988a773818132cc0` |
| 000000090263 | 120438 | `bb60e39c78dae515948684559395e029ab98ada2f0ba300a8f83de8f911e16f5` |
| 000000090264 | 169278 | `cc2d3c0c0ce7ec160b1b145442a070b613407bcc7e1ddbc25d1a94aae788f559` |
| 000013168601 | 17023 | `1a11c146ef957b516d266965abdb0fb7a07ebec639d3d70b946d1db31d73252c` |
| 000013168604 | 129981 | `0282cf0edb64d449501072f3b733de4d0e2aea385a279b1c80226d2234b31192` |
| 000040526742 | 24710 | `aa173024c2aec00d91892fef0fdb4ab2ead8cd2bba66f69939ef8b57155a1038` |

## Contract and reproducible private staging

Use existing release/normalizer v2.0.0 and semantic registry v2.2.0.
Distinct dataset `demographics.estimates.historical`, version 1, because
the single consolidated vintage includes explicitly marked census
observations and corrected intercensal estimates, unlike the existing
original-edition 2021–2024 dataset. No existing ID is repurposed, and no
predecessor is invented. Stable period/geo/value/state fields, count
indicator, exact source column/marker/locator, source hash, mapping and
rights scope bindings, original numeric token, semantic coverage and
row grain are retained. No internal coverage gaps; no claim of coverage
outside 2000–2024. EN/JA/ZH/KO definitions are draft, all needs_review;
no verified labels or joins.

For the original **pre-review** preparation from the checked-out core root
(private authorized local paths only):

```sh
python -m pip install -r requirements.txt
python -m nihonmetrics.population_history /private/inspection /private/2024gaiyou.pdf /private/new-history-stage
python -m unittest tests.test_population_history
```

The CLI expects the earlier `raw/` and `evidence/bureau-terms.json`
under the inspection root. It rejects changed pins, unexpected source
layout or markers and primary diagnostic parity mismatches. Before review, it ran
the shared exact replay/mapping/inventory selector, deterministic
gzip CSV and zstd Parquet round-trip checks, then the unchanged rights,
plan, staging and public-profile denials. It writes a new private
directory only, never overwrites existing evidence, and does not
acquire or transmit data. Do not commit/upload that directory: it
includes private raw source and terms copies for replay. A separate
review packet can contain the derived staging artifacts, metadata and
precise digests, excluding source bytes.

After A/B admission the pre-review builder intentionally stops on the
changed review state; do not regenerate, repin or replace the exact reviewed
packet. Use the existing production staging verifier on the unchanged private
bundle (see the exact review document).

Current public projection deliberately rejects internal methodology
breaks. A future explicit historical public profile must preserve the
breaks/markers in the manifest, chart, accessible table and downloads,
ensure no unsupported comparisons and require separate exact quality
and display-language review. Do not remove the breaks or reuse v1
review entries to fit the original profile. The full source-specific
rights and staging-plan decisions are now recorded separately for this exact
candidate only; the public-release and translation decisions remain pending.
Issue #16 remains open for historical coverage and subsequent approved
release. No website or refresh/navigation changes in this increment.
