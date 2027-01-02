# #16 / #33 — 2025 annual Table 1, separate Census-base edition

**Private draft only. Not admitted, reviewed or published.** A separate one-cell
candidate `demographics.estimates.censusbase2025` v1; preserve the already
published 2000–2024 and 2021–2024 editions and both pending 1920–1971 and
1972–1999 candidates unchanged. No 2024→2025 growth, interpolation, joining
or inference of values from other editions.

## Exact source, route and rights

[e-Stat 000040526742](https://www.e-stat.go.jp/en/stat-search/files?stat_infid=000040526742),
Statistics Bureau/MIC, government statistics code 00200524, Annual Report,
table 1, 2026-11-20 14:00 JST, survey year 2025, yearly.
Japanese title: 年齢（各歳）、男女別人口－総人口、日本人人口、外国人人口（2025年10月1日現在）.
The retained receipt identifies the only offered format as **EXCEL 閲覧用**,
`/stat-search/file-download?statInfId=000040526742&fileKind=4`.
Retrieved 2026-12-30T23:05:56.417Z (2026-12-31 JST) in the previously
authorized controlled download; 24,710 bytes, SHA-256
`aa173024c2aec00d91892fef0fdb4ab2ead8cd2bba66f69939ef8b57155a1038`.
The official original filename was not exposed; local file-ID alias used.
No new download or alternate-route guessing. Retained bytes verified.

Resolution of **format**, not a rights approval: [official e-Stat notice,
2020-12-25](https://www.e-stat.go.jp/news/20201225) explains that legacy
spreadsheet layouts may be provided with the EXCEL閲覧用 icon, while the
machine-readable notation standard uses the EXCEL icon. Thus this indicator
identifies presentation format, not in itself a separate restriction on
plain numeric facts. Do not generalize to other files, content or routes.
Review the exact retained workbook's source and presentation-specific scope
only: single visible unprotected sheet, selected total row and visible columns
not hidden, literal numeric selected cell, no linked/embedded content,
no third-party rights indication on the selected cell. No extraction of the
layout, graphics, other columns or source assets for public distribution.

Rechecked 2027-01-02 JST the [e-Stat §1 English alternate](https://www.e-stat.go.jp/en/node/308)
and [Japanese terms](https://www.e-stat.go.jp/terms-of-use)
(Government Standard Terms 2.0, 2016-01-29) and [Bureau PDL1.0](https://www.stat.go.jp/info/riyou.html)
(2025-03-07). Plain numerical facts/simple tables are identified as outside
copyright; attribution, processed-content disclosure, exception/third-party
rules are preserved. No API, logo, image, layout or entire source file reuse.
The terms evidence snapshots are earlier pinned rendered observations, not
original HTTP bytes; the new rendered official evidence record is private,
hash-bound in the rights scope and mapping:
`1cde8468238f33bda82afd3876448275bc35b6f94a7bf28ec76542d04013231c`.
No inference of rights approval from format description or prior human review.
Attribution carries publisher, table, edition, file ID, original URL,
access date and processing disclosure. Apache-2.0 only covers original code.

## Original row and scientific basis

- Exact `第１表!J19`, row H19/I19 (総数 / Total), column J11 (総人口 /
  Total population), J14/J16 (男女計 / Both sexes). H8/R8 specifies 千人 /
  Thousand persons. Adjacent K19/L19 male/female cells for **private QA only**;
  independently rounded published sex sum differs from the total by one
  original thousand, so never derive the total from it. A19/D19 literal
  classification codes are retained in QA; not an assumed geographic
  classification. No Japanese-only or foreign-only cells contributed.
- P4 table title supplies exact reference date 2025-10-01 and scope. Original
  title token and cell provenance are preserved. The Bureau's
  [annual results index](https://www.stat.go.jp/data/jinsui/2.html#2)
  establishes nationwide age/single-year and sex table scope. JP is assigned
  by the transform, not a source geography column. Distinct geography version,
  methodology and population ID; no approved comparison binding.
- H145/P145–P146 note: final 2025 Census result with imputation; remaining
  age/nationality unknowns apportioned. [Base methodology](https://www.stat.go.jp/data/jinsui/11.html)
  explains apportionment; annual index states these 2025 annual figures are
  rounded below the displayed unit. This is not a separate exact census
  enumeration. Reconcile against [final Census basic population summary,
  2026-09-29, PDF p.1](https://www.stat.go.jp/data/kokusei/2025/kekka/pdf/summary_01.pdf#page=1):
  national total and each sex count round to the original selected workbook
  thousands. Keep the published total and precision; multiply by 1000
  without adding precision. No actual official total or source byte in Git.
- Exclude the [2026 March monthly report](https://www.stat.go.jp/data/jinsui/pdf/202603.pdf#page=5)
  (2025 October final estimate on previous 2020 Census base) and
  [2026-05-29 preliminary census](https://www.stat.go.jp/data/kokusei/2025/kekka/pdf/summary.pdf#page=1).
  Neither equals the new base annual value; no substitution or growth
  calculation. [Bureau estimation method](https://www.stat.go.jp/data/jinsui/1.htm)
  and [November 2026 monthly report](https://www.stat.go.jp/data/jinsui/pdf/202611.pdf)
  confirm adoption of the 2025 Census base and caution against previous
  base comparison before intercensal correction. The 2024 edition remains
  intact.
- As of 2027-01-02 JST the agency's annual index stops at 2025; no 2026
  October annual table found. The
  [December 2026 monthly report schedule](https://www.stat.go.jp/data/jinsui/pdf/202612.pdf#page=5)
  schedules October 2026 *monthly final* for late March 2027; this is not an
  annual release date. 2026 annual is explicitly unavailable in this candidate.
  No nowcast, monthly estimate, provisional figure or fabricated gap row.
  Coverage is exactly one observed reference year, not a continuing series.

## Reproduce and review

```sh
umask 077
python -m nihonmetrics.population_censusbase2025 /private/inspection16 \
  /private/census2025 /private/new-candidate-directory
python -m unittest tests.test_population_censusbase2025
```

Inputs are previously authorized retained workbook + receipt + pinned earlier
terms observations, and new private `official-observation.json` (verified
rendered official source observations, not census PDF bytes). Exact-byte
and reference/date/unit/title/scope/notes checks, comparison of each
integer-thousand total to rounded final Census values, deterministic CSV.gz
and Zstd Parquet, canonical staging-v2 registry, provenance and four
draft-language labels. No source data or raw artifacts committed.

The decoder is separate from ordinary-format editions, and validates exactly
the viewing-format receipt rather than relaxing the previous ordinary
download rule. Five actual gate denials are required: rights, staging plan,
staging admission, generic public profile (the new Census-base benchmark
requires a dedicated future profile), and historical public profile. Every
existing approval and prior candidate is untouched. A: actual named human
review of scoped reuse of the one numeric cell and precise legacy-format
evidence, attribution and conversion. B: actual named human review of exact
new Census-base definition, reference date, total, unit, rounded independent
Census corroboration, excluded editions, absence of 2026 annual data and
limits on comparison. All translations remain needs_review. C and D remain
future scoped decisions; no publication until exact gates and appropriate
new profile verified.

## Future backlog note only

The [76th Yearbook 2-1A and overview](https://www.stat.go.jp/data/nenkan/76nenkan/02.html)
([PDF](https://www.stat.go.jp/data/nenkan/76nenkan/pdf/02.pdf), overview p.4
and Table 2-1A p.9) describe separate pre-census 1872–1919 Japanese-national
population estimates for Japan proper, different date concepts (including
1872 lunar calendar and subsequent January 1) and historical reconstruction.
Analyze these as a separate edition later, not as the modern all-person
October 1 totals, and treat the table's 1920 overlap independently. No
acquisition, normalization or candidate for those years in this increment.

## Subsequent exact A/B decision

The pre-approval denials above are the original immutable draft audit.
After the exact 2027-01-02 owner A/B decision, replay the retained approved
stage via the production validator rather than replacing its reviewed bytes
or recreating the pre-approval audit. See the
[dedicated 2025 public profile](POPULATION-CENSUSBASE-2025-PUBLIC-PROFILE.md)
for the exact private QA candidate, separate C/D gates and the
notice-only monthly revision metadata. Publication remains denied.
