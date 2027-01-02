# 2025 Census-base: exact approved private staging, separate release profile

Refs #16/#33. **Not an actual public release or C/D approval.**
The [assistant-transcribed exact owner A/B receipt](https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8295840600)
records the authenticated owner selection at 2027-01-02 01:01:34.977897 UTC.
A applies only to the attributable factual total cell J19 and original
precision; B to the reviewed exact date, scope, new base, rounding and
exclusions. No raw file redistribution, independent peer/expert review,
language certification or cross-edition comparison is implied.
Administrative expiry is 2027-03-31 UTC (exclusive).

## Unchanged evidence and separate identity

- Dataset `demographics.estimates.censusbase2025` version `1`,
  staging 2.0.0, semantic 2.2.0, distinct population and methodology IDs.
  [Official e-Stat catalog 000040526742](https://www.e-stat.go.jp/en/stat-search/files?stat_infid=000040526742)
  (annual Table 1, published 2026-11-20, original reference 2025-10-01).
  See [original staging evidence](POPULATION-CENSUSBASE-2025-STAGING.md)
  for workbook, exact legacy viewing-format receipt, terms, footnotes,
  source meaning, and independent publication corroboration.
- Immutable approved staging ZIP `67b4a8aabdcf3b3fc83374eea86fb7384f7f2c6f78e8f1cf37514cf808780932`.
  Staging manifest `652e62535bc6c0a0d1f9deaa2070d68d78d410e671e663ee2218410e4ffc8d94`;
  semantic `23ac96e5919429fb5daaa3f750b996c8c0bcc0df8263383b03df7fb57839eb14`;
  mapping `e9bb485610c919085801ad9b413bed2bbd31e42a5e196d33a26b524d246a8f9f`;
  rights scope `7555456493aa019cbb0fe032e0a7d4b2b6eb08ead95edb12cd8cc166c157b78d`.
  Approved stage bytes and other reviews are not altered.
- New narrowly scoped contract `public-censusbase2025-aggregate-1.0.0`,
  proposed immutable release tag `population-censusbase-2025-v1`.
  No tag or public assets exist in this increment. The existing ordinary,
  corrected historical and early archive release profiles are unchanged.
- The new profile selects **one** national, both-sex, all-age observation
  from 第１表!J19, precision 1,000 persons. The final 2025 Census result
  is used for private rounding QA, not substituted as the exact enumeration.
  Other sex, age, nationality and Census values, old-base monthly estimates
  and preliminary census values are not contributed. No fabricated 2026
  row, splicing, interpolation, connecting line, growth or joins.

## Selected fact and gate

The selected-fact projection contains the existing 18 common fields and
four additional text fields: `original_reference_label` (literal P4),
`observation_type` (rounded_final_census_base_benchmark),
`methodology_boundary` (new_census_base), and `segment_id`
(censusbase-2025-only). All original identity, cell locator, source vintage,
unit, precision, attribution and provenance remain exact. JP is the assigned
national scope code, not an assumed original geography field. One boundary
and one point only. All comparison and join policy permissions are false or
empty; display_points_only is true and does not grant comparison.

`prepare` actually replays the reviewed workbook via the existing v2
production staging verifier, under current trusted A/B, including matching
original mapping/rights/source checksums. The separate selected-fact profile
then reconstructs the approved full normalized record from the proposed
public observation and checks the byte digests of both original staging
formats. JSON, deterministic CSV.gz and Zstd Parquet share that exact fact.
The public validator reads only the immutable manifest and the three fact
assets (never source sheets or private evidence bytes); verifies all
descriptors, exact stage/semantic/mapping/rights/review pins and all
projected observation fields and encodings. A manifest repin cannot change
facts or bypass the exact stage. No official values or source files in Git.

A separate C release-quality review of the exact public manifest, including
artifact hashes and semantic/staging pins, and six exact EN plus six exact
JA D translation reviews are required independently. C expiry cannot
exceed A/B. Translation targets are prospective, not verified translations;
they are provided privately for competent review. The verifier refuses
before reading any of the fact assets if C or D is absent or invalid.
ZH/KO remain unreviewed; future consumers use reviewed EN fallback with
explicit notice, not draft labels represented as reviewed.

## Pending correction, not comparable growth

The Bureau [December 2026 bulletin, p.2 final note](https://www.stat.go.jp/data/jinsui/pdf/202612.pdf#page=2)
announces correction of monthly first-day population from November 2020
through September 2025 using the two census benchmarks. It does not specify
a correction release date. The proposed manifest binds a notice-only
metadata record: monthly first-day product, specified interval,
announced_in_bulletin_not_admitted, null correction release date.
This describes the notice, not a claim that a revision is published,
approved or a new annual estimate. Track the release separately under #30;
check the official index and comparability before any corrected series.
Do not calculate endpoint differences or growth across 2020/2025 bases.
No #30 edit in this increment.

## Actual private replay and tests

The original draft builder remains an audit of pre-approval denials.
After the exact A/B admission use the retained bundle; do not overwrite
the original reviewed draft or its audit.

```sh
umask 077
python -m nihonmetrics.validate --multisource /private/staging demographics.estimates.censusbase2025 1
python -m nihonmetrics.censusbase2025_publication prepare /private/staging \
  demographics.estimates.censusbase2025 1 \
  https://github.com/nihonmetrics/demographics/releases/download/population-censusbase-2025-v1/ \
  /private/new-candidate-directory
python -m nihonmetrics.censusbase2025_publication inspect-private /private/new-candidate-directory demographics.estimates.censusbase2025 1
python -m nihonmetrics.censusbase2025_publication verify /private/new-candidate-directory demographics.estimates.censusbase2025 1
python -m unittest tests.test_censusbase2025_publication
```

The first two operations and inspect are private; verify must deny until
C and D are separately recorded from genuine reviews. Later protected
domain PR, immutable release creation, download/readback checks and separate
publisher integration require their own verified steps. Prior two published
releases, 1920–1971 C/D-held private candidate and 1972–1999 A/B-held
candidate are not changed. #16 and #33 remain open.

## Scoped owner C/D receipt — 2027-01-02

The owner selected “Reviewed and approve C, EN and JA” at
2027-01-02T02:44:42.974140Z for the exact previously delivered candidate.
[Assistant-transcribed receipt](https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8297161293).
This records the actual owner confirmation, not independent expert, peer,
or credentialed translation review. The approved C manifest digest is
`09fbcc2b910d956f4b6a86561017453dbdb510aad2ab9f401a8308181e1ac055`.
Twelve exact D payloads are separately bound in the trusted review inventory;
ZH and KO remain unreviewed. No changes to A/B, candidate bytes, comparison
policy, or other cohorts. C administrative validity ends no later than A/B
(2027-03-31 UTC). Protected domain publication is independently gated;
this receipt alone does not establish an actual public release.
