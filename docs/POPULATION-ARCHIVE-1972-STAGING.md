# #16 / #33 — 1972–1999 Table 1 private archive candidate

**Status: draft only. No A/B admission or public release.** This is a distinct
archive slice, not a continuation of either published vintage. Previous rights,
plan, quality and language reviews remain unchanged.

## Exact source and rights assessment

[e-Stat file 000000090261](https://www.e-stat.go.jp/en/stat-search/files?stat_infid=000000090261),
survey 00200524, national Table 1, Statistics Bureau / MIC, catalog
publication 2007-12-18 19:44 JST. Workbook title:
第１表 男女別人口 (各年10月1日現在) - 総人口（大正9年～平成12年）,日本人人口（昭和25年～平成12年）.
The exact ordinary XLSX download route is
`/stat-search/file-download?statInfId=000000090261&fileKind=0`.
The retained local byte snapshot from the controlled inspection on 2026-12-31
JST (retrieval 2026-12-30T23:03:33.015Z) is 18,283 bytes,
SHA-256 `ae796bc30f543f883bae2420a1a0070db6352eb2914c056e988a773818132cc0`.
Original download filename was not exposed; use the file-ID alias. No new
download or raw publication.

Rechecked the [e-Stat §1 terms](https://www.e-stat.go.jp/en/terms-of-use)
(Government Standard Terms 2.0) and [Bureau PDL1.0 policy](https://www.stat.go.jp/info/riyou.html)
on 2027-01-02 JST. They identify numerical facts and simple tables as outside
copyright and allow reuse of covered content with conditions, including source
attribution and identification of transformations. Third-party rights and
separate rules remain excluded; no blanket workbook or graphic reuse. The source
catalog and prior ordinary-route receipt match; one visible worksheet, no
embedded/linked material in the pinned container; selected cells are literal
numeric data, not expressions or third-party-labelled material. Notes are
methodological. Assessment is a review proposal, not a human clearance.
No API route, logo, graphics, workbook layout, third-party content or
nationality/sex-specific series are contributed. The current reader verifies
both earlier rendered terms evidence pins; these are not claimed HTTP bytes.
Attribution is carried in the exact scope (agency, table, catalog ID/edition,
URL, access date, processing disclosure). Software is Apache-2.0; source
facts are not relicensed.

## Source meanings and scientific checks

- Select exactly `第1表!D63:D90`, where B is the Gregorian year, C the census
  note marker, D the published both-sex total, E/F sex totals for QA only.
  `D7` total population and `D8` both sexes, not Japanese population; unit in
  `A5/I5` is thousand persons, annual October 1. Multiply by 1000 with no
  additional precision or recomputation. Original cells, year, revision,
  snapshot and normalized lineage are retained. Observed values only; a
  changed blank, nonnumeric, invalid marker, duplicate, scope or unit rejects.
- Five explicit census benchmarks 1975/1980/1985/1990/1995 (note 1);
  five following estimate boundaries, plus a 1972 archive-scope boundary.
  Table 1 A94/A104 identifies intercensal adjustment. A95/A105 explicitly
  excludes Okinawa for 1945–1971; this note does not exclude it in 1972–1999.
  Geographic code JP is assigned by the transform, not a source field.
  No permission for cross-edition, cross-boundary, or other joins.
- Actual selected 28 cells: 23 equal the sex sum and five differ by one
  original thousand. Retain official total, not derived sex sum; tolerance
  is diagnostic only and not a claim about the publisher's rounding rule.
- 2000 `D91` is diagnostic **only**, flagged census. The exact
  [2000 census](https://www.stat.go.jp/english/data/kokusei/2000/kihon1/00/01.html)
  rounds to the same published thousand as this cell and the separate
  April 2025 historical release. Scaled value is not the exact enumeration.
  Check the latter against pinned immutable manifest/facts bytes.
- [76th Yearbook 2-1B](https://www.stat.go.jp/data/nenkan/76nenkan/02.html)
  ([chapter PDF](https://www.stat.go.jp/data/nenkan/76nenkan/pdf/02.pdf),
  PDF pp.12–13, printed pp.42–43) corroborates all 29 total cells and all six
  census flags including 2000. Same underlying official series, not an
  independent survey. Use only selected numeric observations in a private
  rendered-text record, not the yearbook as a source for candidate rows.
- Pinned Table 4 000000090264 overlaps 29 years: six identical and 23
  different, all beyond one thousand; exact reasons for individual revisions
  unresolved. Do not average, reconcile, replace, merge or treat as rounding.
  Table 1 explicitly identifies the intercensal adjustment; this is a
  source-specific vintage selection requiring exact B review.
- No missing 1972–1999 totals in Table 1. 1920–1971 is held for separate
  row-specific territory and reference-date review (1940 adjusted census,
  1945 Nov 1 corrected survey, 1947 extraordinary census, sex values absent
  1941–46; do not conflate absent sex breakout with missing total).
  The 76th Yearbook PDF p.11, notes f–i and marked rows, identifies some
  census rows including Okinawa, the 1952 Toshima-mura, 1954 Amami Islands
  and 1968 Ogasawara inclusions; its 1971 coverage differs from the archive.
  Those are leads for a separate row-specific audit, not a blanket rule
  applied to the earlier workbook or evidence of a uniform series.
  2000 is deliberately excluded here; the distinct public 2000–2024 edition
  remains available. 2025 onward held: [e-Stat file 000040526742](https://www.e-stat.go.jp/en/stat-search/files?stat_infid=000040526742), catalog 2026-11-20, viewing route, new census base and
  revision/rights verification remain separate. No new 2025 fact asserted.
  See [official method description](https://www.stat.go.jp/english/data/jinsui/1.html)
  and previous [archive inventory](POPULATION-HISTORY-STAGING.md).

## Reproduce the private candidate

The source receipt, prior rendered terms observations and raw snapshots
remain private, from the prior controlled inspection. Corroboration inputs
are separately retained private JSON observations of the official Yearbook
PDF and census web page, not original HTTP bytes. Confirm exact SHA-256,
which this adapter pins. Provide the verified previous release directory
containing its immutable manifest and JSON; no new release fetch required.

```sh
umask 077
python -m nihonmetrics.population_archive1972 /private/inspection16 \
  /private/archive1972 /private/prior-public-historical-release \
  /private/new-candidate-directory
python -m unittest tests.test_population_archive1972
```

Dataset `demographics.estimates.archive1972`, v1, semantic v1,
staging v2.0.0 / semantic registry v2.2.0, four language drafts all
needs_review. Decoder registration does **not** confer any approval.
The CLI verifies source bytes, prior receipt, terms pins, selected layout
and notes, exact source row provenance, coverage, parity, separately pinned
corroboration, deterministic CSV.gz and Parquet, and five actual denials:
rights, staging plan, staging admission and both existing public profiles.
The output directory includes local-only raw and terms assets because the
existing production validator requires those bytes after admission. Do not
commit or upload them in any public repository or distribution. A private
review package can omit raw/terms bytes; retain them locally for later replay.

A: named reviewer must approve this exact 28-cell rights scope, attribution
and reuse, under the current source terms and third-party exceptions.
B: separate exact staging-plan review must accept selected archive vintage,
original precision, mapping, bounds, five census benchmarks / eleven
boundary markers and unresolved Table 4 differences. Prior reviews cannot
approve this new identity. C/D require a separate historical publication
profile and new exact quality/language attestations; language drafts are
not reviewed. No public data, no release, no website change now.
