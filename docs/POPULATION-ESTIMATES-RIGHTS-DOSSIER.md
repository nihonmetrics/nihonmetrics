# #16 — National Population Estimates: exact-source review dossier

**Status: pending human scoped review. NOT a rights decision, acquired
dataset, release, or approval.** Catalog and terms examined 2026-12-31 JST;
no original workbook or terms snapshot bytes retrieved for ingestion, no
SHA-256, row counts, sheet labels, exact observed coverage or license
approval claimed. This dossier extends the #4 [metadata candidate](../sources/population/pop.estimates.json)
and [bootstrap report](https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8236217951).
Publisher: Statistics Bureau, Ministry of Internal Affairs and
Communications (総務省統計局); e-Stat statistical survey code 00200524
(人口推計). Only public aggregate national annual stock observations are
proposed, not microdata, private data, monthly/provisional figures, charts,
logos, or other datasets.

## Exact catalog inventory for review

Official [1920–2000 archive](https://www.e-stat.go.jp/stat-search/files?tclass=000000090004&cycle=0&layout=datalist),
[2000–2020 archive](https://www.e-stat.go.jp/stat-search/files?tclass=000001039703&cycle=0&layout=datalist),
[annual agency index](https://www.stat.go.jp/data/jinsui/2.html#2) and
[2025 file list](https://www.e-stat.go.jp/stat-search/files?layout=datalist&lid=000001495006&page=1).
Individual links are catalog identifiers, not hashes or license grants.
Dates are catalog publication/update dates (JST); years are catalog scope,
**not** verified nonmissing years, counts, or exact source-cell grain.
For each, route is ordinary listed Excel download (not API), rights
evidence below applies provisionally; file-specific exception/notice,
snapshot SHA, revision vintage and actual scope are all PENDING.

| File ID / table | Original Japanese catalog title / distinguishing dimensions | Declared years / population scope | Update |
|---|---|---|---|
| [000000090261](https://www.e-stat.go.jp/stat-search/files?cycle=0&layout=datalist&stat_infid=000000090261&tclass1=000000090004&tclass2=000000090005&toukei=00200524&tstat=000000090001), 1 | 男女別人口（各年10月1日現在） | Total 1920–2000; Japanese 1950–2000 | 2007-12-18 |
| [000000090263](https://www.e-stat.go.jp/stat-search/files?stat_infid=000000090263), 3 | 年齢（5歳階級及び3区分），男女別人口 | Total 1920–2000; five-year and three age categories | 2008-01-11 |
| [000000090264](https://www.e-stat.go.jp/stat-search/files?cycle=0&layout=datalist&stat_infid=000000090264&tclass1=000000090004&tclass2=000000090005&tclass3val=0&toukei=00200524&tstat=000000090001), 4 | 年齢（各歳），男女別人口 | Total 1920–2000; single age | 2008-01-11 |
| [000013168601](https://www.e-stat.go.jp/stat-search/files?stat_infid=000013168601), 1 | 男女別人口（各年10月1日現在） | 2000–2020 total/Japanese by sex | 2022-07-20 |
| [000013168604](https://www.e-stat.go.jp/stat-search/files?stat_infid=000013168604), 4 | 年齢（各歳）、男女別人口（各年10月1日現在） | 2000–2020 total/Japanese, single age | 2022-07-20 |
| [000032191042](https://www.e-stat.go.jp/stat-search/files?cycle=7&layout=dataset&page=1&stat_infid=000032191042&tclass1=000001011679&tclass2val=0&toukei=00200524&toukei_kind=6&tstat=000000090001), 1 | 年齢（各歳）、男女別人口及び人口性比 | 2021 total/Japanese; separate sex-ratio measure | 2022-04-15 |
| [000040045487](https://www.e-stat.go.jp/stat-search/files?page=1&stat_infid=000040045487), 1 | 年齢（各歳）、男女別人口及び人口性比 | 2022 total/Japanese; same declared grain | 2023-04-12 |
| [000040166025](https://www.e-stat.go.jp/stat-search/files?page=1&stat_infid=000040166025), 1 | 年齢（各歳）、男女別人口及び人口性比 | 2023 total/Japanese; same declared grain | 2024-04-12 |
| [000040268910](https://www.e-stat.go.jp/stat-search/files?stat_infid=000040268910), 1 | 年齢（各歳）、男女別人口及び人口性比 | 2024 total/Japanese; same declared grain | 2025-04-14 |
| [000040526742](https://www.e-stat.go.jp/stat-search/files?cycle=7&layout=dataset&stat_infid=000040526742&tclass1=000001011679&tclass2val=0&toukei=00200524&toukei_kind=6&tstat=000000090001), 1 | 年齢（各歳）、男女別人口－総人口、日本人人口、外国人人口(2025年10月1日現在) | 2025 total/Japanese/foreign, rounded 2025 census base | 2026-11-20 |

The 2000–2020 index also lists table 3 (five-year and three age groupings);
exact file ID/contents for that cross-check remain to be confirmed.
Foreign-nationality stock candidates: [2020-base DB 0003448219](https://www.e-stat.go.jp/dbview?sid=0003448219),
[2022 reference 000040045500](https://www.e-stat.go.jp/stat-search/files?stat_infid=000040045500),
[2023 reference 000040166086](https://www.e-stat.go.jp/stat-search/files?stat_infid=000040166086),
[2024 reference 000040268922](https://www.e-stat.go.jp/stat-search/files?stat_infid=000040268922).
2021 exact separate reference-file ID unresolved. These references may
contain estimation inputs rather than October 1 stocks: verify first,
never derive foreign population by subtraction. The historical archive
lists a methodology/base-source appendix updated 2022-11-18; retain
and inspect its exact metadata/terms as review evidence, not observations.

## Scope and comparability questions

- [Japanese method](https://www.stat.go.jp/data/jinsui/1.html) and
  [English outline](https://www.stat.go.jp/english/data/jinsui/1.html):
  intercensal estimates are distinct from census and form a stock series;
  the census base and adjustments matter. Annual estimates began 1921
  with 1920 base. Verify past definitions, 2007 Japanese short-stay
  migration revision, 2012 immigration rule change, intercensal revisions.
- [Indexed historical notes](https://www.e-stat.go.jp/stat-search/files?layout=dataset&query=%E4%BA%BA%E5%8F%A3%E6%8E%A8%E8%A8%88+%E9%95%B7%E6%9C%9F%E6%99%82%E7%B3%BB%E5%88%97+%E5%85%A8%E5%9B%BD):
  1941–1943 age-estimate gaps; 1941–1946 sex-estimate gaps (table 1);
  Okinawa omitted in historical periods (table 1 1945–1971, table 3
  1947–1971); wartime reference dates differ from October 1 and traditional
  age counting (数え年) differs from modern completed age. These warnings
  are not a final per-series gap inventory. Preserve off-date observations
  as such; do not falsely label them October 1. Distinct geography, age
  concepts and definitions may require stable separate datasets/indicators.
- Reconcile 2000 overlap by original table, sex, age, population scope,
  geography, exact date, unit/precision, revision and cell provenance;
  retain both originals and review exact conflict/choice before output.
  Do not sum age groups, infer missing sex cells, merge rounded estimates
  as exact census counts, or replace missing with zero.
- [Annual agency index](https://www.stat.go.jp/data/jinsui/2.html#2)
  identifies 2020 rounded census imputation reference and 2025 rounded
  census-base results. November 2026 2025 release refers to October 1
  2025; distinguish from monthly provisional and the actual census.
  Keep national totals (総人口), Japanese population (日本人人口), foreign
  population (外国人人口) separate. Count measure, no denominator; ratio is
  different measure, excluded from the first count contract pending review.
  Original unit/scale/rounding, literal Japanese header/sheet labels,
  age boundaries, national region identifiers, every observed date and
  status token remain to be verified from the individual files.
- EN/JA/ZH/KO must comply with existing semantic review schema. Japanese
  catalog labels are source evidence; other descriptions here are
  explanatory draft glosses, not verified translations. Translation provenance,
  definition hash and actual human review remain pending (#10).

## Terms and exception evidence (reviewed metadata, not legal approval)

| Applicable source / official URL | Version and date | Conditions for proposed route and remaining review |
|---|---|---|
| [Statistics Bureau Japanese site terms](https://www.stat.go.jp/info/riyou.html) | PDL 1.0, Bureau rule 2025-03-07 | General qualified reuse, public transmission and adaptations; numerical/simple-table exception. Cite specific survey, agency, URL and usage date; separately state processing and avoid apparent government authorship. Third-party permissions may be needed even if not labeled. Appendix contains separate-use items; exclude visual branding and any non-data content. |
| [e-Stat Japanese terms](https://www.e-stat.go.jp/terms-of-use), [English terms](https://www.e-stat.go.jp/en/terms-of-use) | Government of Japan Standard Terms of Use v2.0, portal established 2016-01-29 | General qualified reuse and numerical/simple-table exception. Cite supplying agency and portal, exact table/file URL, edition, usage date; separately identify edits. Third-party terms and external API conditions remain applicable; check distinct API, GIS/map, logo/mark exceptions. Ordinary listed file download proposed; no API/GIS/branding. |

Terms pages say numerical/simple tabular content is not subject to
copyright and otherwise allow reuse subject to conditions. A portal rule
does not settle a specific workbook's notices or third-party content.
For **every** file above (and any supplementary evidence file), confirm
publisher/rights notice, terms in effect for the download route, actual
reused sheets/cells, exceptions, redistribution and adaptation
compatibility, exact attribution, release/retrieval dates and terms/source
SHA-256. None is marked cleared. Do not rely on Apache-2.0 for data
(software only). If API access is proposed later, separately verify
provider conditions and required API credit; no current API access.

Draft transformed attribution (fill exact scope only after review):
"Source: Statistics Bureau, MIC, Population Estimates, [Japanese title],
e-Stat [exact file ID and URL], [publication/update edition], accessed
[date]. Processed by NihonMetrics (original units/rounding retained,
documented normalization and revision selection). Independent project;
not produced or endorsed by the Government of Japan." Japanese draft:
「出典：総務省統計局『人口推計』［統計表名・ファイルID・URL・版・利用日］。
NihonMetricsによる加工。政府機関による作成・推奨ではありません。」
Draft only; do not publish unresolved placeholders or claim human review.

## Actionable human decision

**Question for Amir/Rose:** Based on the exact candidate list and terms
above, do you authorize controlled local inspection of only their
publicly listed aggregate workbooks and corresponding terms/footnote
evidence (no public Git/upload/release of raw bytes, no microdata/API,
no inferred values), to determine file-level rights, observed scope and
quality? If an exception or term is unclear, exclude the file and seek
clarification rather than acquire for release. This scope decision is
not final redistribution/adaptation clearance.

After scope approval: match exact catalog ID and listed filename before
download; keep local immutable originals and terms snapshot, retrieval
time, SHA-256 and evidence/exception inventory; inspect all relevant
original labels, cells, vintage, precision and gaps; document source-specific
maps and parity checks; prepare exact #3 rights and v2 plan decisions with
real named human review and evidence in protected core PR. Only after
approved scoped gates and quality validation can a domain release be
considered. Review/expiry and approvals are not inferred from a software
PR merge. Website #12/#13 wait. This bounded PR cannot close #16.
