# #16 / #33 — Original-byte pre-census Yearbook 2-1A candidate

**Initial checkpoint (before A/B).** The exact original-byte candidate has since
received a staging-only A/B decision; see the [separate public-candidate profile](POPULATION-PRECENSUS-1872-PUBLIC-PROFILE.md). C/D and public release are still pending.
The descriptions and digests below document the original draft checkpoint.
The previous [rendered-evidence checkpoint](POPULATION-PRECENSUS-1872-FEASIBILITY.md)
remains immutable. The exact original XLSX is now available via an ordinary
public download verified by Rose and a private authorized transfer.

## Exact source and acquisition

- [Chapter 2 catalog](https://www.stat.go.jp/data/nenkan/76nenkan/02.html),
  [original Table 2-1A XLSX](https://www.stat.go.jp/data/nenkan/76nenkan/zuhyou/y760201a00.xlsx),
  [methodology overview and table PDF](https://www.stat.go.jp/data/nenkan/76nenkan/pdf/02.pdf).
- 76th Japan Statistical Yearbook (2027), edition availability announced
  [2026-11-20, p.1](https://www.stat.go.jp/info/mail/pdf/20261120_no1918.pdf#page=1).
  Not a claimed exact HTTP file modification date.
- Direct official public download reported at 2027-01-02 11:31 JST
  (02:31 UTC; minute precision, normalized to seconds in schema).
  Original 26,187 bytes, SHA-256
  `efffb325dfd0507348834aae16a8599674a94d6cc545635dbbae964b97c8c1de`.
  Local bytes and size independently confirmed. No HTTP headers or separate
  timestamp seconds available to this task. Private acquisition receipt hash
  `7ff087cd0fdbca2fb6823378ecad54149b3422924caa0251f675a0ef9fe58dc3`.
- Sheet `y0201a00`, two repeated table headers and source notes A40/A81,
  attribution A41/A82; verify exact notes by hash. Literal positive integral
  published thousands. Selected exactly C13:C37 and C54:C76 (48 rows, 1872–1919).
  C77 (1920 January 1) and D/E sex counts are diagnostic only. Check all 49
  totals against adjacent sex counts and retained PDF rendered evidence
  (SHA-256 `c233469284cd17d4c9fc7aa9e8ddcc79bce15745cea6aeaea983aeab563ed06d`).
  Same underlying agency data rendered independently, not independent surveys.
  Neither sex counts nor 1920 nor any PDF value contributes staging facts.
  Original A-cell era token and B-cell year retained with native type.
  Raw workbook contains printer settings and custom XML; only literal selected
  cells and necessary year metadata are interpreted; do not copy other content.

## Rights evidence (pending exact A)

Rechecked [official Bureau terms](https://www.stat.go.jp/info/riyou.html)
2027-01-02 JST: PDL1.0 (2025-03-07). The page distinguishes numerical facts
and simple tables/graphs from copyrighted content, requires attribution
and separate processing disclosure, and requires third-party rights
checks/exclusions. Selected agency-attributed numeric totals have no
observed separate third-party marking. This is not a blanket clearance:
exclude original workbook/layout, other series, custom XML, marks, imagery,
third-party content, and any government endorsement. No API usage.
Scoped rendered terms evidence hash
`f59364fa0388bae5469e228a3541abdc4695dfe0753434e5c6ec9bd79bdb99bb`
binds this precise workbook and proposed reuse, not HTTP response bytes or
a human attestation. Preserve prior raw rendered terms observation separately
as corroboration. No inherited e-Stat license or other cohort approval.
Attribution: Statistics Bureau of Japan, Japan Statistical Yearbook 2027
(76th), Table 2-1A, original URL and date accessed; processed by NihonMetrics
by selecting total cells, multiplying integer thousands by 1000 without
adding precision. Human A review must address exact rights scope; B exact
scientific mapping, source and private artifact pins.

## Distinct national-population concept and breaks

Dataset `demographics.estimates.precensus1872` v1, indicator
`demographics.estimates.precensus1872.count`. Japanese nationals in historical
Japan proper, all ages, both sexes; not modern all-person total. Assigned
`JP-PROPER-PRECENSUS` under `nihonmetrics.jp.archive`, level other;
no verified territorial crosswalk, no modern JP equivalence. No invented
geographic harmonization. The annual calendar IDs are Gregorian
representations of source references, not identical elapsed-year intervals:

- 1872 lunar January end (day 29), converted per overview to 1872-03-08.
- From 1873 January 1 in solar calendar; calendar reform boundary recorded.
- 1899 reconstruction boundary: agency forward estimate from registered
  domicile population for 1872–1898, backward from October 1920 census
  for 1899 onward, proportional linkage adjustments already in source.
  This is not an independently observed year-by-year survey nor a
  NihonMetrics reconstruction. 1920 Jan1 vs Oct1 not equivalent.

All 48 selected cells observed; no gap, imputation, zero substitution or
padding; precision remains thousands (multiply exactly by 1000). No
approved comparison across dates, boundaries, or editions. Metadata bindings
and release joins empty, default-deny comparison/review unaffected. All
EN/JA/ZH/KO localizations are machine drafts needing human review.

## Reproduce and gate status

```sh
python -m nihonmetrics.population_precensus_original \
  /private/y760201a00.xlsx /private/bureau-terms-recheck.json \
  /private/acquisition-receipt.json /private/rendered-table-observation.json \
  /private/new-output-directory
```

At the initial checkpoint the adapter was registered as a candidate decoder only.
Replays 48 records into deterministic gzip CSV and Zstd Parquet; verifies exact
decoded rows and original source locators. The builder now records actual
current gate results (the exact original-byte A/B may pass); generic and
historical public profiles still reject it. The prior ZIP and its original audit
are retained unchanged; only the live audit result changes with review state. The canonical manifest declares publication disabled.
Private review ZIP omits original workbook, held separately with exact
source pin; it includes scoped evidence, receipt, semantic/manifest/mapping,
compressed candidate and QA. Restore original at manifest snapshot path
only in the private bundle directory for a future reviewed replay. This
step commits only code, documentation, synthetic tests and metadata pins.
Initial A/B decision was pending at this checkpoint. See the separate current
profile for actual A/B and pending C/D. #16/#33 remain open.

Private candidate hashes (all SHA-256):

- manifest: `71833e392392b3021d2129c091b74b74166342854e2c40fd9b37b4e56daf8d55`
- semantic entry: `86dd6bbef53397ca040ec2d77a16c3c79a25c6abc9241a4ac1ae6671a949720a`
- exact rights scope: `3397efd9efc7bfc5971ee9ee017a396138ae82fe0202eb8ab98fb6a2dfa1b5a4`
- mapping: `fb41cec97b53bba1d2421c64e51bafc363a9f6066208def52579b3b0c1d2b637`
- CSV.gz: `32d1d40b26e343ec9c22b424a2af2cc64955be8507558f349266c222ff64f125`
- Parquet: `56f53aa61c792bbe28b62b39e7e2448bb7a8f2b9266e211e7fd4acc24bf56b92`
