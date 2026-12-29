# Decision 004 · Population/aging source discovery (metadata only)

[Issue #4](https://github.com/nihonmetrics/nihonmetrics/issues/4) · research date 2026-12-29 JST

**Four candidates; zero approved sources or acquired datasets.** This is a
catalog/primary-source review, not a release inspection, license determination,
human translation review, or coverage certification. No real observations,
raw files, credentials, release manifests or site changes are included.

## Independently reviewable records

| Candidate (legacy roadmap ID → canonical ID) | Observed table anchors and time selectors | Publication on catalog (JST) |
| --- | --- | --- |
| [Population Census](../sources/population/pop.census.json): pop.census → demographics.census | [2 / 0003410380](https://www.e-stat.go.jp/dbview?sid=0003410380) national 1920–2020, every five years + 2015/2020 imputed variants; [2-7-1 / 0004065920](https://www.e-stat.go.jp/dbview?sid=0004065920) 2025 original, national/prefectures/municipalities | 2022-03-31; 2026-09-29 |
| [Population Estimates](../sources/population/pop.estimates.json): pop.estimates → demographics.estimates | [010 / 0003448237](https://www.e-stat.go.jp/dbview?sid=0003448237) prefecture/national and [001 / 0003448228](https://www.e-stat.go.jp/dbview?sid=0003448228) national, 2020–2024; [file 000040526975](https://www.e-stat.go.jp/stat-search/files?cycle=7&layout=dataset&stat_infid=000040526975&tclass1=000001011679&tclass2val=0&toukei=00200524&toukei_kind=6&tstat=000000090001) 2025 catalog; [file 000000090264](https://www.e-stat.go.jp/stat-search/files?cycle=0&layout=datalist&stat_infid=000000090264&tclass1=000000090004&tclass2=000000090005&tclass3val=0&toukei=00200524&tstat=000000090001) historical title 1920–2000, not an observed year axis | 2025-04-14, 2026-11-20, 2008-01-11 |
| [Vital Statistics](../sources/population/pop.vital.json): pop.vital → demographics.vital | [3-2-1 / 0003411561](https://www.e-stat.go.jp/dbview?sid=0003411561) and [4-1 / 0003411595](https://www.e-stat.go.jp/dbview?sid=0003411595), 1899–2024, 123 year labels excluding 1944–1946. 2025 final report available separately | 2026-11-30 (both DBs); 2025 report 2026-09-30 |
| [Life Tables](../sources/population/pop.life.json): pop.life → demographics.life | [abridged / 0003109558](https://www.e-stat.go.jp/dbview?sid=0003109558), 2007–2025 annual; [complete / 0003109570](https://www.e-stat.go.jp/stat-search/database?statdisp_id=0003109570), 2005/2010/2015/2020; historical complete editions in [MHLW Table 2](https://www.mhlw.go.jp/toukei/saikin/hw/life/23th/dl/23th-02.pdf) | 2026-07-24; 2023-01-16 |

The records retain exact Japanese display labels and table IDs (leading zeros
significant), published timestamps, observed selector labels, exceptions,
source-specific citation drafts and separate rights/semantic/acquisition state.
A file catalog reference year is not an inspected workbook axis; a historical
title or agency report is not proof that each year/granular cell is available.
Do not infer observation count or availability from a pair of endpoints.
A catalog update timestamp is a revision marker, not a source content hash.

## Scope and comparability

* Census counts residents, not just Japanese nationals; 1945 wartime age
  reckoning/territory differs, 1947 extraordinary census not in the selected
  five-year series. Preserve original and unknown-age-imputed variants,
  age totals/re-grouped categories, and historical boundary exceptions.
* Estimates are Oct 1 point estimates; total vs Japanese population,
  age bands vs single age and 2020 vs 2025 census bases are distinct.
  The [Japanese outline](https://www.stat.go.jp/data/jinsui/1.htm) describes
  rounding; the [English outline](https://www.stat.go.jp/english/data/jinsui/1.html)
  documents the November 2026 change back to October 2025. The 2024 annual
  publication counts in thousands of people; verify exact database unit
  before normalizing. No artificial precision or interpolation.
* Vital final main report concerns Japanese nationals in Japan (check
  historical exceptions); separate provisional/flash totals and foreign or
  overseas events. The 1944–46 omissions and 1947–72 Okinawa exclusion are
  explicit. Crude birth/death rates are per 1,000 population; the table
  uses total population in 1920–66, so do not apply today's Japanese-only
  denominator to earlier years. Fertility rates, infant mortality and
  stillbirth measures have different denominators. Count-only initial draft
  excludes these rates until historical denominators are individually mapped.
  Table 4-1 explicitly identifies IPSS and MHLW as sources; those attributions
  are retained. 2025 final release is not in the *observed selectors* of the
  cited DBs despite newer catalog publication dates; the 2025 birth file
  catalog lists table 4-1 with a 2026-11-27 update. Resolve exact file ID,
  content revisions, corrections and prefecture definitions for acquisition.
* Life expectancy at age x is period expected remaining years, not an
  actual lifespan forecast; T_x (hypothetical person-years) / l_x
  (hypothetical survivors). Complete and abridged series use different
  population/death inputs; preserve edition and age unit. Complete historical
  editions 1–6, 8–23 are listed with multiyear periods in MHLW Table 2;
  the 7th is absent, not a fabricated annual observation. 1947–1970
  excludes Okinawa; 1995 earthquake-adjusted variant is separate. No
  inferred prefecture life expectancy or averages across prefectures.

National-only tables have no source area code asserted here. The
[official regional code reference](https://data.e-stat.go.jp/lodw/index.php/provdata/lodRegion)
documents the standard code system from April 1970 and changes over time;
[the official prefecture code list](https://www.e-stat.go.jp/stat-search/file-download?fileKind=2&statInfId=000007916805)
has 01–47, e.g. 01 Hokkaido, 13 Tokyo, 47 Okinawa. This does not establish
the exact class codes in a particular DB, or historic boundaries. Retain
leading zeros, version code tables at source release, do not turn national
into a prefecture, and don't union current and historical municipality
boundaries. Retrieve exact class/area metadata before mapping.

## Terms and notices

For each selected table, the record cites the actual e-Stat URL, catalog
revision, survey and publisher; it includes a separate modification disclosure
and the conditional API credit as prescribed by [Article 7 and credit
page](https://www.e-stat.go.jp/api/api-info/credit/). These are prospective
citations, not claims of retrieval. [Publisher and portal policies](RIGHTS.md)
were rechecked. Statistics Bureau's 2025-03-07 PDL policy has an appendix
for logos, characters, third-party photographs, maps and other material.
MHLW's default PDL policy and [local exceptions](https://www.mhlw.go.jp/chosakuken/exhibit.html)
do not automatically extend to all attached or historical documents.
The cited IPSS compilation has its [own PDL policy](https://www.ipss.go.jp/site-ad/link/anlink.html);
it requires credit and processing disclosure, but exact contributing edition
and third-party status are unresolved. e-Stat terms under the Government
Standard Terms 2.0 and agency-level PDL conditions must both be considered
for the actual route and content; don't silently choose either in place of the
other. Preserve IPSS and other attributions where applicable. No government
logos or endorsement. Software Apache-2.0 never relicenses data.

The offline evidence pins are SHA-256 of canonical **research metadata**,
not source/terms bytes. They detect accidental scope changes unless the
reviewed pins also change in a protected core PR; they cannot prove live
metadata accuracy, legal clearance or human review. Exact terms snapshots,
rights decisions covering each input revision, access permission/policy,
retrieval timestamps and payload checksums remain absent/null. A changed
record needs updated source evidence and review; changing pins alone is
not verification.

## Contract and reproducible path

The candidate schema v1 imports the canonical v2 localized, field and
indicator definitions; the Python gate resolves the local schema dependency.
The draft uses stable fields, four language labels and definitions, AI-assisted
provenance bound to the authored Japanese definition hash, needs-review flags
and null human reviews. Original source labels are not coded raw columns.
State fields are proposed derivations, never mapped numeric zero to missing.
Candidate-specific life expectancy unit (year) and quinquennial/irregular
periods are deliberately **not** accepted into the v2 released-entry gate.
A later explicitly versioned semantic migration must support them.
No joins permitted here. #10 owns human review; #11 owns comparability.

For #16, after scope/rights preflight and separate domain authorization:

1. Open exact catalog URL; confirm ID, publication timestamp, publisher,
   table label and complete selector axis; capture read-only metadata and terms,
   including notes, original class/area codes and all applicable exceptions.
   For DB, use Download or registered API `getMetaInfo` by `statsDataId` (no
   application ID in Git). For file IDs, use e-Stat file catalog's Excel/CSV
   download control only after rights clearance. Never guess download URLs.
2. Inventory **all available** historical editions and years at each
   geography/grain, including 1947 Census, 1920–2000 Estimates archive and
   2000–2020/corrected series, 2025 Vital final files and earlier MHLW Life
   Tables, prefecture series and variant releases. Verify precise gaps,
   revisions and cell coverage; the catalog observations in this ticket
   establish anchors, not a complete historical release. Do not truncate.
3. Record exact permissions/terms, source/terms hashes and rights scope for
   each independent file or DB edition in #3; no acquisition until authorized.
   Complete raw manifest, QA, semantic migration, code mapping and actual
   unit/symbol verification. Keep immutable snapshots and transforms;
   #7 governs compressed Parquet/CSV.gz and exact versioned releases.
4. Proposed first domain: **demographics**, separate repo not created.
   #16 owns provisioning, approved acquisition and coverage/quality validation;
   #13 governs release integrity and static site consumption. Website charts
   and downloads must use the same verified release/checksums; no candidate
   enters public official data.

Run:

```sh
python3 -m unittest discover -s tests
python3 -m nihonmetrics.validate --source-candidates sources/population
```

The validator rejects missing or unknown records, unpinned exact metadata,
wrong IDs/URLs, inflated ranges, gaps, scope, rights evidence, unreviewed
language claims, fabricated acquisition fields and invalid indicator bindings.
It does not call the network or bypass either the #3 rights gate or #7/#9
release validation.
