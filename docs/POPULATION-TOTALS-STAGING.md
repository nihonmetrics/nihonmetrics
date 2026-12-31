# #16 — Private facts-only national population totals, adapter v1

**Code and candidate metadata only. No admission, data release or public
figures.** This increment consumes the earlier controlled local inspection
checkpoint (2026-12-31 JST), not a new download, data permission, or a human
review. It implements five exact ordinary-download decoders for the v2.0.0
staging contract. Continue #16; #10, #12 and #13 remain separate.

**Jan 1 follow-up:** the [separate exact 2021–2024 owner review](POPULATION-TOTALS-REVIEW-V1.md)
records a narrow four-source plan. The five-source draft below remains
unapproved. Its previous missing-plan denial now may be an exact-plan
mismatch; neither path grants publication. The text below documents the
earlier bounded adapter/checkpoint.

## Exact scope and rights evidence

Rechecked the [e-Stat terms §1](https://www.e-stat.go.jp/en/terms-of-use)
(2016-01-29, Government Standard Terms v2.0) and the [Statistics Bureau
copyright policy](https://www.stat.go.jp/info/riyou.html) (PDL 1.0,
2025-03-07) on 2026-12-31. Both distinguish factual numerical data/simple
tables from protected content; qualified copying/transformation of covered
content is allowed, with citation, notice of processing and no government
endorsement. Third-party rights, separate rules and exceptions remain
the user's responsibility. Logos, protected expressions, images/drawings,
API/GIS and microdata are not in scope. Free/noncommercial intent does not
clear a third party or grant an independent human review.

The source catalog is survey 00200524, Statistics Bureau, MIC (総務省統計局).
The seven ordinary Excel routes inspected earlier are listed below.
The stable file ID and observed `fileKind=0` href, not an invented original
filename, are the source identity. The prior browser did not expose original
download filenames; the private filenames are file-ID aliases. The candidate
pins actual source SHA-256 and byte length, catalog date as edition (not an
agency-issued revision number), and UTC retrieval time. The previous
inspection holds millisecond-resolution download receipts. No new raw files
or values are committed.

| Exact catalog file | Catalog date | Workbook scope / disposition |
|---|---|---|
| [000000090261](https://www.e-stat.go.jp/stat-search/files?stat_infid=000000090261) | 2007-12-18 | Table 1, 男女別人口; 1920–2000 source total. Stage only 1972–2000, sheet 第1表, D63:D91. Earlier geographic/date scope held. |
| [000000090263](https://www.e-stat.go.jp/stat-search/files?stat_infid=000000090263) | 2008-01-11 | Table 3, age groups/sex; embedded drawings and shape warnings. Hold entire file from candidate output. Prior numeric diagnostic only; do not copy drawings. |
| [000000090264](https://www.e-stat.go.jp/stat-search/files?cycle=0&layout=datalist&stat_infid=000000090264&tclass1=000000090004&tclass2=000000090005&tclass3val=0&toukei=00200524&tstat=000000090001) | 2008-01-11 | Table 4, single ages/sex; ordinary numeric cells, no embedded material in snapshot. Exact all-age both-sex crosscheck only, 1972–2000. Conflicting vintage, excluded from output. |
| [000032191042](https://www.e-stat.go.jp/stat-search/files?cycle=7&layout=dataset&page=1&stat_infid=000032191042&tclass1=000001011679&tclass2val=0&toukei=00200524&toukei_kind=6&tstat=000000090001) | 2022-04-15 | 2021, Table 1, all-age total at 第１表!K10. |
| [000040045487](https://www.e-stat.go.jp/stat-search/files?page=1&stat_infid=000040045487) | 2023-04-12 | 2022, same literal scope. |
| [000040166025](https://www.e-stat.go.jp/stat-search/files?page=1&stat_infid=000040166025) | 2024-04-12 | 2023, same literal scope. |
| [000040268910](https://www.e-stat.go.jp/stat-search/files?stat_infid=000040268910) | 2025-04-14 | 2024, same literal scope. |

Three other inspected files remain held: 000013168601 and 000013168604
(2000–2020), and 000040526742 (2025). Their selected route was the
viewing-format `fileKind=4`; do not construe the numerical exception as a
blanket grant for that exact variant, surrounding content or unresolved
source-specific restrictions. The 2025 census-base edition is also distinct,
not a monthly provisional or an unadjusted census series. No new access
attempt made in this increment. The exact earlier catalog links, dates and
scope remain in the [rights dossier](POPULATION-ESTIMATES-RIGHTS-DOSSIER.md).

For the five primary ordinary files: the exact earlier inspection showed
one visible sheet per file, no formulas/comments or embedded drawings,
media, macros, external links or attachments. The workbook notes concern
methodology, geography, census/imputation and sex ratio, not a detected
third-party owner or restrictive notice in those selected cells. This is
a narrow facts-only **candidate assessment**, not a warranty of absence of
all third-party rights. The workbook layout, footnotes, protected expression,
age-specific and nationality series and sex-ratio measures are not output.
Table 4's totals are checked privately; no publication of its values.

The code pins the earlier e-Stat and Bureau terms evidence snapshots
(UTF-8 JSON browser text observations, not claimed original HTML bytes).
The current primary-source text was independently rechecked as above.
The proposed rights scope references e-Stat terms, the Bureau policy and
the factual-data exception. Its supported contract license token records
the applicable terms reference; it does not Apache-license the facts or
grant rights. Human review must confirm the evidence representation is
sufficient and bind the exact scopes, snapshots and mapping digests.

Attribution for each contributed row: Statistics Bureau of Japan,
Population Estimates, Table 1, e-Stat file ID, catalog edition date,
its exact catalog URL, accessed 2026-12-31 JST. **Processed by
NihonMetrics:** select the original both-sex all-age total and scale the
published integer-thousand-person value by exactly 1000; no new precision,
interpolation, rounding or derived totals. Independent, not government
produced/endorsed. No API credit is asserted because no API is used.

## Coverage, meaning, and conflict

- **Candidate primary scope:** 1972–2000 (29 observations in the historical
  Table 1 edition) and 2021–2024 (4 observations, each annual edition);
  33 staged observations. The period inventory explicitly marks 2001–2020
  as 20 held gaps, not zero or unavailable at the agency. This is not
  continuous coverage and not a complete historical release.
- The historical source has all-age totals back to 1920; 1920–1971 is
  outside this bounded adapter. See A94:A112: sex estimates absent
  1941–1946 (not necessarily all-age absent); 1945–1971 excludes Okinawa;
  the 1945 total is based on November 1. The age tables also note
  different 1944/1946 dates and age conventions. Do not project those
  dates onto Table 1 without exact evidence. Use distinct geographic
  definitions/series for incompatible boundaries in later review.
- Exact archive census marker C distinguishes census years in this cohort.
  No guess of the agency's underlying revision vintage for unmarked cells.
  Preserve catalog edition and source-cell locator. The annual source
  labels include 時点, 年齢, 総数, 総人口, 男女計, 千人; original
  time-axis code and all-age/classification codes are checked literally.
  The national scope comes from the catalog, not an invented workbook
  geography field. JP is a project candidate national identity.
- Every staged row uses the publisher's own total (not a sum of age or
  sex cells), no denominator. Exact person integer is *scaled from the
  published thousands*, not an exact unrounded enumeration.
  Blanks, nonnumeric status tokens, formulas, changed code, unit or scope
  are rejected; no missing marker is inferred. The v2 state schema
  distinguishes numeric zero from missing, unknown and suppressed.
- Private QA found 27 both-sex totals equal to male+female, 6 differ by
  one published thousand, none beyond one. This is a diagnostic tolerance
  for independently rounded published figures, not proof of an agency
  rounding algorithm. The published total is retained in every case.
- Table 4 exact-snapshot replay independently compared 29 overlapping
  both-sex totals: **6 equal and 23 different, all 23 beyond one
  published thousand**. The earlier Table 3 inspection also found 23
  different both-sex totals; it is not replayed because of embedded
  material. Table 1 includes intercensal adjustments according to its
  notes; the exact vintage/revision explanation is not yet approved.
  We retain Table 1 as a source-specific draft, not a cross-source
  reconciliation, and do not choose a later table just by its date.
  All conflicting year/locator pairs are in the private metadata-only
  review checkpoint.
- Previous inspection (not re-acquired/replayed now) compared 2000
  overlapping Table 1 editions: all six total/Japanese by-sex values
  matched literally; 2015 overlap also matched six. Neither the
  held viewing-format archive nor its values enter this candidate.
  A reviewed explicit overlap decision is still required when admitted.
- Draft canonical dataset `demographics.estimates.total`, indicator
  `demographics.estimates.total.count`, four-language definitions,
  source mapping and versioned semantic/rights scope; **all translations
  need review**, including the authored Japanese definition. No
  approved joins, historical comparison or interpolation.

## Reproducible private entry point

Install pinned requirements. From the core root, against the previously
authorized **private** inspection directory (not public Git):

```sh
# inspection_directory contains raw/<file ID>.xlsx,
# evidence/{estat-en-terms,bureau-terms}.json,
# review/sanitized-manifest.json
umask 077
python -m nihonmetrics.population_totals /path/to/inspection-directory /private/new-checkpoint.json
python -m unittest tests.test_population_totals
```

The executable verifies receipt route, source and terms pins, checks
exact sheet and selected cells, constructs a draft v2.2 semantic entry
with per-source v2.0.0 mapping/rights scope and replays the shared
normalizer. It verifies native total parity, the separate Table 4
diagnostic, global period coverage, both compressed encodings and
byte-identical round trips in memory. It returns only a canonical
metadata checkpoint (scopes/mappings, draft manifest and SHA-256,
artifact descriptors with hashes, source and comparison QA, no actual
values or source bytes); output is exclusive-create. No network, upload,
raw duplication, registry location, public release or downloadable
artifact. A rerun of the same immutable inputs must reproduce the
metadata digest. Code registration in OFFICIAL_ADAPTERS means only
decoder availability. The unchanged rights and exact-plan gates reject
the real candidate; the CLI verifies both denials. It does not create
mock reviews, change the approval inventory or call the approved release
reader before human admission. The regular v2 validator checks rights
and exact plan **before reading any raw assets**; publication is always
disabled in staging. Existing synthetic contracts unchanged.

## Specific decisions needed before the next step

1. Named reviewer: confirm the five exact ordinary file scopes and
   factual-only selected-cell use, applicable terms snapshots/exception
   evidence, attribution and processing; record actual date, expiration,
   exact scope and evidence URL in the core rights inventory only after
   review. Not a blanket raw-workbook redistribution clearance.
2. Named semantic/quality reviewer: inspect Table 1 vs Table 4 differing
   cell locations and agency adjustment/vintage notes; confirm a
   source-specific, non-misleading historical selection or split; do not
   treat the 23 differences as rounding. Consider first admitting only
   the 2021–2024 cohort if historical evidence cannot be resolved.
   Review exact semantic/provenance/mapping+manifest hashes, translation
   state and no join permission; separately record trusted plan approval.
3. Resolve the viewing-format editions and 1920–1971 historical scope;
   acquire only ordinary eligible exact alternatives if authorized and
   verify bytes, terms, periods, revisions and 2000 overlap. The complete
   historical coverage criterion is still open. If a cohort is held,
   record the gap; don't invent or interpolate.
4. Only after actual named rights/quality/semantic admission, execute
   the full validator and independently verified release process. #13
   and #12 are still required for actual site chart/download parity.

No source payloads, official population figures, or data assets are kept
in this repository by this increment.
