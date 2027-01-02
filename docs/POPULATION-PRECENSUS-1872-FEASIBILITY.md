# #16 / #33 — Pre-census population, Yearbook 2-1A, 1872–1919

**Historical checkpoint:** the original XLSX was subsequently obtained and its exact, separate staging-only A/B approved. This rendered observation remains diagnostic only, not a release or rights-reviewed original payload. See [original-byte staging](POPULATION-PRECENSUS-1872-STAGING.md) and [current profile](POPULATION-PRECENSUS-1872-PUBLIC-PROFILE.md).

**Private rendered-evidence checkpoint only; original-file acquisition hold.**
No A/B, C/D, rights admission, canonical release, public data or site changes.
Distinct proposed identity `demographics.estimates.precensus1872` v1 and
indicator `demographics.estimates.precensus1872.count`; do not replace or
join to any other historical or annual edition.

## Edition, source, permitted route and missing evidence

- Agency: Statistics Bureau, Ministry of Internal Affairs and Communications.
  [76th Japan Statistical Yearbook (2027)](https://www.stat.go.jp/data/nenkan/76nenkan/index.html).
  Its foreword is dated November 2026; the Bureau's
  [2026-11-20 Statistics Mail News No. 1918, p.1](https://www.stat.go.jp/info/mail/pdf/20261120_no1918.pdf#page=1)
  announces the edition has been published. Use the announcement date as
  confirmed availability evidence, not an inferred exact file modification date.
- [Chapter 2 catalog](https://www.stat.go.jp/data/nenkan/76nenkan/02.html)
  lists Table 2-1A (1872–1920, Excel 26 KB), and 2-1B separately.
  Listed [XLSX](https://www.stat.go.jp/data/nenkan/76nenkan/zuhyou/y760201a00.xlsx)
  was not returnable by the available web tool; browser connector reported
  originating browser context unavailable. No alternate URL guessing or
  repeat attempts on the unavailable surface.
- Official [chapter PDF](https://www.stat.go.jp/data/nenkan/76nenkan/pdf/02.pdf),
  overview PDF p.4, Table 2-1A [PDF p.8](https://www.stat.go.jp/data/nenkan/76nenkan/pdf/02.pdf#page=8)
  (printed p.38, 1872–1896) and
  [PDF p.9](https://www.stat.go.jp/data/nenkan/76nenkan/pdf/02.pdf#page=9)
  (printed p.39, 1897–1920). Read the agency's actual rendered table text
  and visually cross-checked each selected total against the official PDF
  page images. This is a single source in two rendering modes, not an
  independent population survey. Original PDF and XLSX binaries unavailable.
- Exact captured private rendered observation: 6,698 bytes, SHA-256
  `c233469284cd17d4c9fc7aa9e8ddcc79bce15745cea6aeaea983aeab563ed06d`,
  captured 2027-01-02T02:06:07Z. **This is the hash of the private canonical
  observation JSON, not a source PDF/XLSX checksum.** Source file SHA-256
  and size remain unknown. The capture is never registered as a v2 raw
  snapshot, original-file binary or publication manifest.

## Rights scope — evidence, not attestation

Rechecked 2027-01-02 JST [Bureau site terms](https://www.stat.go.jp/info/riyou.html):
PDL1.0 (2025-03-07), numerical facts/simple tables specifically distinguished
from copyright-protected content. Attribute original source and separately
disclose processing; never imply government authorship of modifications.
Third-party content and other separately governed content must be excluded.
The exception list covers marks, characters, certain photos/maps/images,
not these agency-attributed numeric total cells. No third-party notice
observed on selected column/rows; no redistribution of the PDF, spreadsheet,
layout, marks, photos, other numerical series or API usage. Only literal
numeric total facts and source locators are being considered. Retained
rendered terms evidence hash
`603a2e0e74acfffd0e0b7587f8179069be15e384af19386fb7e4d4b4c3fee83b`;
not HTTP source bytes. No Apache-2.0 relicensing of the source facts.
The earlier owner approvals apply only to their exact other datasets.
File-level review, exact scope and actual A/B evidence remain open.

Citation: Statistics Bureau of Japan, Japan Statistical Yearbook 2027
(76th), Table 2-1A, printed pp.38–39, linked PDF, accessed 2027-01-02 JST.
Processed by NihonMetrics: only the selected `人口 / 総数` column,
converted from published thousands to persons, without increasing precision.
Independent project, no government endorsement.

## Scientific definitions and actual table inventory

- Table title `人口の推移 A 明治5年～大正9年`; columns `年次 / Year`,
  `人口 / Population` under (1,000), `総数 / Total`; adjacent
  `男 / Male` and `女 / Female` are private QA only. Original era-cell
  tokens, Western year, page, table and column preserved in evidence.
  The original total is selected directly; never calculated from male/female.
- All 49 calendar-year labels 1872–1920 observed, no within-slice blank
  totals or absent rows. Exactly 48 selected 1872–1919, and all 49
  original thousands reconcile exactly to adjacent published sex totals.
  No fabricated annual measurement or missingness interpolation. No male/female
  series, population change, births/deaths, rate, sex ratio or density contribution.
- Point estimates of Japanese nationals in historical Japan proper (both
  sexes), not the modern total resident population. Assigned geography code
  `JP-PROPER-PRECENSUS` is not an agency code, no verified row-specific
  territorial crosswalk to present-day JP or later historical scopes.
- 1872 reference is end of lunar January (day 29, solar 1872-03-08),
  per overview p.4 and table note. From 1873 annual reference is January 1,
  solar calendar. The superscript a) on the 1872 row marks the change total
  and change rate, not the population total. It describes exceptional
  calendar-reform change interval; that measure is excluded.
- Through 1898 the Bureau describes agency reconstruction forward from the
  historical registered-domicile population, accounting for vital events,
  registration and nationals overseas; from 1899, reconstruction backward
  using Japanese nationals in Japan proper from the 1920-10-01 Census.
  The agency adjusted the linkage proportionately across both periods and
  within years. We retain its linked estimates; no new adjustment,
  independently calculated estimate or assumption of comparable boundaries.
  Mark 1872, 1873 and 1899 explicitly. Calendar/year labels, original
  precision (1,000 persons) and reference dates are distinct from release date.
- Table A 1920 Jan1 total is separate private diagnostic only; Table B
  [PDF p.10](https://www.stat.go.jp/data/nenkan/76nenkan/pdf/02.pdf#page=10)
  (printed p.40) 1920 October 1 census-total marker a) is a different
  observation and definition. Neither contributes facts to this checkpoint.
  No difference, percentage change, interpolation or joining these series.
  All earlier and later cohorts remain immutable, with comparisons denied.

## Reproduce private evidence preview (not a release)

```sh
umask 077
python -m nihonmetrics.population_precensus \
  /private/rendered-table-observation.json \
  /private/inspection16/evidence/bureau-terms.json \
  /private/new-checkpoint-directory
python -m unittest tests.test_population_precensus
```

The private entry point pins the exact rendered evidence JSON and retained
terms observation, validates source identity, all years/era labels/pages,
positive integer cells and exact adjacent-sex QA, excludes 1920 and every
non-total series, converts thousands via integer multiplication, and
replays JSON / CSV.gz / Zstd Parquet with deterministic byte and typed-row
parity. Metadata contains language drafts EN/JA/ZH/KO all needing review;
dates and methodology partition labels are explicit; comparison policy
denies all. No actual historical values are committed to Git. The artifacts
are private previews, deliberately **not** canonical normalized records,
and have no release manifest or approved registry entry. The real rights
and staging-registry checks reject them. Existing official adapter, review,
semantic, normalization, comparison and publication gate registries unchanged.

### Exact next steps before requesting A/B

1. Obtain the actual listed workbook or original chapter PDF binary through
   an ordinary permitted agency route or authorized transfer. Record source
   URL, receipt/time, exact byte count/SHA-256; independently inspect title,
   date, notes, column and all 49 totals/QA against this rendered observation.
   If discrepant, preserve and investigate instead of repinning silently.
2. Develop a pinned original-byte decoder using the supported format.
   Prepare exact v2 stage mapping/semantic/manifest/rights scope, with
   separate population ID and explicit discontinuities. Only then request
   A (scoped attributed numeric-facts reuse and unit conversion), B (exact
   row/date/population/method/precision and diagnostic evidence). Both must
   refer to the new exact pins, not this feasibility report or another
   cohort's review. Later, a separate public profile and C/D are required;
   no automatic comparisons, and no website integration until admission.
3. Pending review and access limitations belong in the future archive
   timeline; do not display these private numbers or represent the
   1872–1919 candidate as released.

Every previous cohort, review and public edition is unchanged.

## Subsequent acquisition (2027-01-02 JST)

The earlier rendered checkpoint remains unchanged. See the distinct
[original-byte private staging candidate](POPULATION-PRECENSUS-1872-STAGING.md)
for the verified original XLSX, exact scoped evidence and pending A/B review.
No public release or approval is implied.
