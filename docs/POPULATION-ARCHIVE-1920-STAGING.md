# #16 / #33 — 1920–1971 earlier archive: private candidate

**Draft, not admitted or public.** `demographics.estimates.archive1920` v1 is
a separate as-published December 2007 archive slice. It is neither a modern
national geography series nor a revision or extension of the pending
1972–1999 candidate or either immutable public edition. No automatic
comparisons, joins, interpolation or edition splicing.

## Exact source, rights and selection

[e-Stat file 000000090261](https://www.e-stat.go.jp/en/stat-search/files?stat_infid=000000090261),
survey 00200524, Statistics Bureau/MIC, catalog release 2007-12-18 19:44 JST.
Workbook title: 第１表 男女別人口 (各年10月1日現在) - 総人口（大正9年～平成12年）,日本人人口（昭和25年～平成12年）.
Ordinary download path `/stat-search/file-download?statInfId=000000090261&fileKind=0`.
Reuse the prior controlled local retrieval (2026-12-30T23:03:33.015Z),
18,283 bytes, SHA-256
`ae796bc30f543f883bae2420a1a0070db6352eb2914c056e988a773818132cc0`.
The download filename was not exposed; the local file-ID alias is used.
No fresh download or raw publication.

Rechecked 2027-01-02 JST:
[e-Stat English terms §1](https://www.e-stat.go.jp/en/node/308),
[Japanese terms](https://www.e-stat.go.jp/terms-of-use),
[Bureau PDL1.0](https://www.stat.go.jp/info/riyou.html).
The English /en/terms-of-use route did not render on recheck; the official
English alternate and Japanese texts describe numerical facts/simple tables
as outside copyright and specify attribution, treatment of processed content,
third-party rights and separate rules. Earlier rendered e-Stat and Bureau
terms observations are retained and checked by their existing SHA-256 pins;
not represented as original HTTP bytes. Proposed scope is only 52 original
numeric facts from the ordinary file; byte and workbook structure checks
verify the exact file, one visible worksheet, no embedded/linked content,
literal integer data and original labels/notes. No logos, figures, layout,
raw workbook, nationality or sex data, API access or third-party-labelled
selected cells. Factual-only attributed reuse remains subject to exact human
A review; no blanket rights clearance asserted. Cite agency, source table,
catalog ID, edition, source URL, access date and transformation disclosure.
Apache-2.0 applies to original software, not source data.

## Meaning, dates and coverage

Select `第1表!D11:D62`, both-sex, all-age total population, not Japanese-only
population. Check D7–D9 and unit A5/I5 (thousand persons). Original values
are scaled by 1000 without added precision; the normalized observation
retains the exact published unit, source revision, source snapshot, cell
locator, C-cell marker and source year (A era text including spaces and
digit width plus B Gregorian year, serialized as an exact pair). E/F are
diagnostic only. All 52 totals present; 1941–1946 sex counts are not
estimated (literal dashes, never zeros and never missing total population).
Other years: 38 sex sums identical, eight differ by one published thousand.
This tolerance is QA only: preserve the total, not the sex sum.

- Annual reference October 1 except 1945 November 1 per note 3. No substitute
  of earlier or later standalone survey dates. Source note 1 marks nine
  ordinary census years; note 2 marks corrected 1940 census, note 3 corrected
  1945 population survey (ordinary census cancelled), note 4 1947 extraordinary
  census. Archive notes identify intercensal adjusted figures (補間補正人口).
  Preserve flags and estimate transitions; not all data are census counts.
- 1944 Table 1 is the October 1 archive estimate, not the separate February 22
  survey. 1946 October 1 and 1948 October 1 estimates are not respectively
  April 26 and August 1 special-survey dates. The Bureau's
  [census history](https://www.stat.go.jp/data/kokusei/2010/final/pdf/02-01.pdf#page=3)
  and [Yearbook](https://www.stat.go.jp/data/nenkan/76nenkan/02.html)
  contextualize these exceptional surveys. The Yearbook overview describes
  change from de facto through 1947 to de jure census from 1950.
- A95 expressly excludes Okinawa **1945–1971 in this particular workbook**.
  Five conservative archive scope codes, assigned by transform, not source
  fields or exact geography polygons: 1920–1944, 1945–1951, 1952–1953,
  1954–1967 and 1968–1971. Partition at documented territory-context changes
  around 1945, 1952 (Toshima-mura return December 1951), 1954 (Amami return
  December 1953), 1968 (Ogasawara return June 1968). No equation of these
  historical areas with today's JP, no inference of precise territory
  composition or same-scope comparability from proximity of dates.
- Five series x 52 periods with one observed scope per period: 208 explicit
  nonapplicable scope combinations, **not 208 missing population totals**.
  The draft semantics and inventory preserve all actual source dates and
  archive bounds. No pre-1920 coverage claim; 1972–1999 remains a separate
  review-held immutable candidate, 2000–2024 and original 2021–2024 are
  distinct published editions, 2025 onward separately held.

## Independent rendering, not independent survey

Read the official [76th Statistical Yearbook Table 2-1B](https://www.stat.go.jp/data/nenkan/76nenkan/pdf/02.pdf#page=11)
PDF pages 10–11 (printed pages 40–41), notes a–i and marked rows.
The private rendered-text observation includes row/page/marker locators,
source URL, actual observed values and notes, pinned by SHA-256
`5ed9e2e4f632bba0b5add274d7ca05e4b59088ec6557e3f900dd1b84d677adc3`.
This is a pinned observation of accessible PDF text, not PDF file bytes;
the underlying agency statistical series is not independently surveyed.
No row from the Yearbook contributes to normalized observations.

- 46 of 52 selected totals match exactly at the published thousand.
  Six expected scope differences: 1950/1955/1960/1965/1970 Yearbook
  benchmark rows explicitly include Okinawa (note f); Yearbook's general
  exclusion ends 1970, while the archive exclusion continues through
  1971. The Yearbook totals are higher, not rounding discrepancies.
  Do not subtract them to derive Okinawa-only counts or treat those
  values as substitutes for the selected workbook.
- 1940 note b explains the corrected total (estimated overseas personnel
  subtraction). 1945 note c explains the corrected November 1 survey
  (estimated addition). 1947 note e describes addition for flood omission;
  published adjusted total equals the archive, whose own note 4 specifies
  the extraordinary census but not the flood adjustment. Do not infer
  an exact unrounded population from these adjustments.
- 1944 Yearbook note d gives a different value excluding Okinawa for
  calculation of the 1945 change, **not the 1944 total**. Notes g/h/i
  give territory-context dates above, not complete detailed archive
  boundary polygons. Matching other values corroborates the file but
  does not prove those polygons or authorize comparability.

## Replay, fail-closed policy and next gate

```sh
umask 077
python -m nihonmetrics.population_archive1920 /private/inspection16 \
  /private/archive1920 /private/new-candidate-directory
python -m unittest tests.test_population_archive1920
```

The inspection directory is the existing protected local receipt, exact
ordinary workbook and pinned rendered terms observations; the second
directory contains the separately pinned Yearbook observation JSON
(`yearbook-observation.json`). Output is local-only, includes raw source
and terms bytes for eventual production replay, and must never be committed
or publicly distributed. The private review ZIP excludes those raw bytes.
Staging v2.0.0 / canonical semantic v2.2.0. Deterministic CSV.gz and Zstd
Parquet share the exact normalized 52 rows, original labels, and lineage.
All four languages are `needs_review`; no approved language payloads.
Decoder registration is not an approval. Rights, exact staging plan,
staging admission and both existing publication profiles must actually
deny; no approved cross-domain binding or official comparison evaluation.

A: actual named human must review exact 52-cell scope, reuse and attribution.
B: exact staging plan/mapping and semantic digest, original values and dates,
source precision, census/survey adjustments, six scope differences, missing
sex detail and nonapplicable scope partitions, territory/methodology limitations.
No prior rights/plan review covers this scope. C/D require future specific
candidate and competent review; existing public profiles intentionally deny
this dataset identity/geography. Any later public profile must explicitly
handle these dates, partitions, and no unsupported comparisons, preserving
all originals and immutable prior editions. Neither #16 nor #33 is closed.

## Subsequent exact A/B staging decision

The pre-approval instructions and denial evidence above describe the original
immutable draft. After the scoped owner A/B receipt on 2027-01-02, do not
rerun the draft CLI expecting those denials or overwrite its reviewed bytes.
See [dedicated archive public profile](POPULATION-ARCHIVE-1920-PUBLIC-PROFILE.md)
for the exact approved stage replay and separate private C/D candidate.
Publication remains disabled until independent C/D review and release gates.
