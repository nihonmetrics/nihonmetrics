# #16 — 2000–2024 historical population totals: exact A/B

**Private staging only.** No historical public release, translation
approval, or permission to publish. The distinct existing
[2021–2024 original-edition release](https://github.com/nihonmetrics/demographics/releases/tag/population-totals-v1)
and website are unchanged.

## Attestation and expiry

The [assistant-transcribed receipt on #16](https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8271125244)
records the actual owner response supplied by Rose. Amir Hossein
Alikhah Mishamandani, repository owner, selected **“Reviewed and approve A
and B”** at 2027-01-01 11:25:02 JST (2027-01-01T02:25:02Z), directly
answering:

> After personally reviewing the attached 2000–2024 candidate, can you confirm
> A (attributed reuse of the exact 25 population-total cells) and B (mapping,
> original precision and explicitly flagged census/estimate boundaries)?
> This approves staging only; publication quality and language checks
> remain separate.

The exact dossier and candidate ZIP preceded that confirmation. The
response is transcribed, not a claim that the owner personally computed
digests, an independent human peer review, a legal opinion or a GitHub
PR review. Rose checked the dossier against the Bureau's official table,
five census markers, release date and terms; that is AI verification,
not another human attestation. The contract date is the actual UTC
review date (2027-01-01). Conservative administrative expiry is
2027-03-31 00:00 UTC (89 days, not owner-specified; no later than the
earlier population review expiry). Reassess changed terms, source or
scope; do not transfer approval to another candidate.

## A — exact factual scope

[Statistics Bureau copyright policy](https://www.stat.go.jp/info/riyou.html)
(PDL 1.0, 2025-03-07) distinguishes factual numeric data from protected
expression and provides attribution and processing conditions as well as
third-party and separate-rule exclusions. Rechecked the live policy
and [release page](https://www.stat.go.jp/data/jinsui/2024np/index.html)
on Jan 1 JST; the earlier pinned rendered-text terms observation is
not a raw HTTP-content hash. The owner confirmed only the attributed
reuse of 25 exact numeric cells in the [Bureau April 14, 2025
publication, Table 2, printed p.2](https://www.stat.go.jp/data/jinsui/2024np/pdf/2024gaiyou.pdf#page=2).
No third-party columns (including the columns attributed to MHLW
and Immigration Services Agency), other protected material, raw
document redistribution, additional series, joins or API routes.
The rights decision's eligibility flags relate to those facts only;
they do not grant public release-quality approval. The literal
[scope record](../nihonmetrics/population_history_reviews.py) preserves
the source-specific terms, full attribution, exact transformation and
mapping scope, not the official observations.

## B — exact private staging plan

Dataset `demographics.estimates.historical`, version `1`, semantic
version `1`, sole local source ID `bureau-2024np-table2`. National,
all ages, both sexes, October 1 annually; 2000–2024 as published in the
April 2025 historical vintage only. Exactly 25 source cells, converted
from integral thousands of persons by multiplying by 1000; precision
retained. The five census benchmarks (2000/2005/2010/2015/2020) and
their five following-estimate transitions are explicit semantic
breaks. Do not infer comparability, original annual editions or
new observations. No earlier/2025 rows or diagnostic workbooks
are admitted by this decision. The registry remains four-language
draft metadata; language verification is separate.

| Reviewed or recorded object | SHA-256 |
|---|---|
| Private staging manifest | `e787b60f49db42241bbd84ab7bc00d2a04e0bfd0dc809581ea7d9d136a4315f2` |
| Semantic entry | `6f6db1e1a6bad0185099c96a073a75f5fb50c8ab69ff30c1aa2670d484975bcf` |
| Rights scope | `ec53fe56407afca61f5edb6165c2083b64f5c5980b5ae6d40bbfa990ffe7bbf1` |
| Mapping | `9bce40f410a032bd0dc38d069a11c894c34daa2f9c5fdcc7699b8b095f94e6ce` |
| Private registry bytes | `fe336e9c1ef55604aefb092225832a68c1b53fde17acac6dcef0f13a8dfbc2f1` |
| PDF snapshot | `3031cd2d5347371865f2b816ecc1794244a699a90f8007bfe552c689b9014b5d` |
| Bureau rendered terms evidence | `603a2e0e74acfffd0e0b7587f8179069be15e384af19386fb7e4d4b4c3fee83b` |
| Private staging CSV.gz | `8592e0be1ebf48c61eccbeb5d3f77090d69828bea5a4610c44c77f4a10a4383f` |
| Private staging Parquet | `a75348f7a862f73166bae5f90c0d868f5ca0d53c97352170aaafcac4091e1df2` |
| Private dossier | `ef34d642a113689158c1f0ca749264ba44cda7c50268f79bdb5d69fecc73f0c7` |
| Private review ZIP | `a9cfc62f0af144470e86339e1a242242afd583cb50c02624796a52869ae40501` |

None of the listed private source or staging files, or their observation
values, are committed. Only metadata/review pins are committed. The registry bytes were
confirmed on the unchanged private local bundle; the existing
location-independent gate binds the release record, exact semantic
entry and manifest (which in turn binds mapping, coverage, source,
terms and both staged artifacts). Do not repin for staging admission.
The ZIP intentionally omits source/terms bytes: use the existing
private replay bundle, which also contains those locally retained,
pinned materials.

## Replay and regression

Use the existing staging validator with the real UTC clock, not a
test clock or review override:

```sh
python -m nihonmetrics.validate --multisource /private/exact-reviewed-bundle demographics.estimates.historical 1
```

It reads exact registry and manifest, verifies source and plan decision,
replays from the pinned PDF bytes and mapping, validates exact source
scope and coverage, and checks deterministic CSV.gz and Parquet
round trips. Success reports 25 staged observations and the reviewed
manifest digest; publication remains disabled. The old
`population_history` CLI is for pre-review candidate preparation and
deliberately rejects an unexpected approval state; do not use it to
replace or repin the reviewed candidate. The separate exact-review
tests cover changes of scopes, digests, dataset/version, dates,
coverage, precision, and absence of historical C/D or join reviews.
Original v1 public review inventories, format and profile remain intact.

## Separate historical public profile (implemented; publication remains gated)

See [the historical profile contract](POPULATION-HISTORICAL-PUBLIC.md).
The following requirements are preserved; A/B is still staging only.

The original public-aggregate-1.0.0 profile rejects internal methodology
breaks. Do NOT delete the breaks or repurpose the initial cohort's
quality/translation review. Design the new historical public profile
under an explicit contract/profile identifier so old readers reject it
unless upgraded; preserve the original v1 facts schema, public manifest,
hashes, and verifier behavior independently. The historical profile
must:

- Admit only the distinct historical identifier and the explicitly reviewed
  single April 2025 source, with all 25 ordered, exact annual dates,
  source precision, pinned semantic/manifest/review linkage and no joins.
- Include machine-verifiable benchmark/estimate type and the ten
  explicit dated boundary annotations in manifest and corresponding
  facts/CSV/Parquet representation, preserving the original source
  locators. Bind markers to the staging locator plus semantic coverage;
  do not infer from values, allow relabeling, duplicate, omit or move
  markers, or silently join to the original-edition series.
- For chart/table consumer design, segment at boundaries and mark census
  benchmarks; do not display computed changes or trends across
  boundaries, and do not silently enable cross-series comparisons.
  Make missing/unsupported methods fail closed. Require exact
  chart/table/download equality and accessible labels.
- Test adversarial missing/extra/reordered benchmark and transition
  flags, altered dataset/edition/date/precision/units/source IDs,
  altered bytes and semantic/review pins, unknown contracts,
  accidental publication of raw bytes, and C/D absence or mismatch.
  Add checked regressions that prove the original profile remains
  unchanged. Use synthetic fixtures plus private exact real replay.
- Only after the profile is implemented, prepare a private public
  candidate and require new exact human C (quality) and D (language)
  decisions on its digests and display targets before any immutable
  release or site update. The candidate and review dossier are private;
  no C/D decision is recorded here.

Issue #16 remains open. Do not change the publisher or other domain
assets in this review-admission increment.
