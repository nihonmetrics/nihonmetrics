# ADR 016-A — Exact multi-source staging, v2

Status: proposed for #16 contract only; no data/rights approval or publication.
The first candidate is national Population Estimates; the reviewed catalog
scope is in [separate rights dossier](POPULATION-ESTIMATES-RIGHTS-DOSSIER.md).

## Decision and compatibility

Keep the #3 rights gate, #7 release v1, #9 semantic v2.0, #8 staging v2.1,
and #11 exact-pair comparability APIs unchanged as admission boundaries.
A new offline v2.0.0 staging release envelope explicitly uses semantic
v2.2.0, binding profile 2.0.0, and normalizer 2.0.0. The semantic v2.2
schema is a deterministic derivation of v2.1 (only title and envelope
constants differ). Export the portable JSON schema with
`python3 -c 'import json; from nihonmetrics.semantic import MULTISOURCE_SCHEMA; print(json.dumps(MULTISOURCE_SCHEMA,ensure_ascii=False,indent=2))'`.
V2.2 entries retain stable IDs, all four localized definitions, source columns,
units and denominator, population definition, geo/time and missingness.
Direct legacy bindings are disallowed; the new registry pins semantic entries
by exact version/hash. Legacy normalize, release resolve and comparisons
will not accept these new envelopes. No transparent migration, official
join, publication, latest-version alias or website integration.

For a dataset with dissimilar historical boundaries, do not silently combine
them under one meaning. A distinct incompatible definition requires a new
dataset/indicator identity; record methodology and reference breaks even when
the canonical definition is unchanged. Same series may include an irregular
reference date inside a declared annual period, but that is not an October 1
measurement. No interpolation, source substitution or extrapolation.
Comparability for v2 remains default-deny until separately admitted.

## Bundle structure

The protected core registry has exact keys `contract`, `semantic`,
`releases`. Each independently located release record has dataset_id,
integer-string version, base_uri, manifest_sha256, previous_sha256,
semantic_version and semantic_sha256. One immutable location per version;
records are ordered by version per dataset. When comparing to a previously
trusted registry use `check_registry(registry, previous)`; prior pins may not
be erased/replaced. A location move does not alter content pins. Each
predecessor manifest is checked during replay for coverage retention and
source edition monotonicity. A breaking geographic/semantic identity or
changed historical period needs an explicit migration, not a silent rewrite.

The manifest is canonical JSON (UTF-8, sorted keys, compact separators,
no duplicates), with the same identity, domain/classification, previous
digest, exact dependency versions, revision_note and publication_enabled
**false**, plus:
 
- `coverage`: sorted period objects (id/start/end/reference), typed series
  objects containing the exact geography and dimension fields, and explicit
  period/series gaps with reason. Every expected indicator cell must exist
  precisely once after resolution. Geography-wide gaps must agree with the
  semantic entry. Every calendar period is enumerated; don't claim coverage
  from endpoints alone. For irregular historical intervals explicitly record
  each available interval. Define unknown/suppressed cells as missingness
  states, not gaps or zero.
- `rights`: complete #3 request with one contribution ID per exact source
  edition, including table ID, publisher, original URL, release/retrieval,
  source and terms SHA-256, route/credit, terms version/URL, citation,
  adaptation/transformation, coverage and gaps. The canonical coverage
  string additionally binds the exact mapping's profile digest, meaning,
  source methodology and precise unit interpretation.
- `raw`: same exact contribution-ID set; each has snapshot, terms and
  mapping {path,bytes,sha256} descriptors. Original source bytes (not a
  rewritten CSV), terms snapshot and canonical mapping are immutable.
  Original rows retain source locator (sheet/cell or equivalent), raw JSON,
  raw hash, exact raw value and typed normalized value, source/vintage,
  rights and semantic hashes. The raw snapshot SHA is independent of
  the mapping. Only two identical snapshots or terms descriptors may
  share an asset path; outputs/mappings cannot alias.
- `overlaps`: key is SHA-256 of the canonical [period ID, canonical series
  JSON string, indicator ID]. A decision lists all contribution IDs in
  sorted order, selected ID, kind (`identical` or `revision`), reason,
  evidence URL. Identical cells must have matching typed values/status and
  semantics. Revision selection must be observed, strictly newer published
  vintage with a different source revision; no automatic latest-wins or
  missing-to-value substitution. All losing source originals remain in the
  immutable snapshots; no extra or missing decisions permitted.
- `artifacts`: exact `csv.gz` and `parquet` entries with path, size, SHA-256,
  row count, format/compression and staging schema version. Ordered rows are
  deterministically generated by replay, not trusted merely because a digest
  matches. CSV.gz is UTF-8, LF, gzip mtime=0, level 9; Parquet is pinned
  PyArrow 25.0.1, Zstandard level 3 and fixed row group/encoding options.
  Exact values, original precision/strings and missingness survive both
  round trips. The verified staging object returns the manifest digest
  separately (embedding it in artifact bytes would create a hash cycle).

Each source mapping has contract/adapter, local coverage (earliest/latest,
geo gaps, breaks), explicit per-period/series gaps (including geography-wide gaps), interpretation (exact canonical meaning and digest,
original Japanese scope/geography/methodology and documentary evidence),
units, and a #8-shaped profile. Profile contains pinned semantic/source
versions/hashes, original column, period, geography/dimension codes, measures,
status and missing token mappings. `scoped_coverage` omits only the semantic
hash from the profile digest to prevent a circular rights/semantic hash.
Exact integer scaling from published thousands of persons to persons is
permitted only as explicitly reviewed, with original precision/value retained;
fractional person results, unsupported unit or denominator changes fail.
No rounding, inferred values, guessed source IDs or code mapping.

## Trust, review and publication boundary

A manifest cannot grant rights or review itself. Before reading any raw
source bytes the validator checks the exact source inventory with #3
`rights.REVIEWS`, then a separate core-owned `PLAN_REVIEWS` keyed by
(dataset, version). Plan evidence must bind the exact manifest and semantic
hash, reviewer, review date, expiry, rationale and evidence URL.
Protected-core human review, not the owner-only software PR exception,
must populate these inventories with exact-scope evidence. The manifest,
terms, mapping and original hashes must all match. Changed terms, file,
mapping, interpretation, revision or version require a new scoped review.
Fictional reviews only live in test mocks; fixture IDs/URLs/classes cannot
be promoted by renaming. Translation review remains the existing separate
trusted human inventory; draft translations do not imply verification.

Five exact source-specific candidate decoders are registered by the
[private totals adapter](POPULATION-TOTALS-STAGING.md); code registration
is not review or admission. Actual official candidates still need exact
source rights and human plan evidence before validation; unresolved
archive comparison and held editions remain blocked. There is no acquisition or network code in this contract.
The [specific 2021–2024 owner-attested rights and plan decisions](POPULATION-TOTALS-REVIEW-V1.md)
are recorded for one exact four-source candidate. The wider five-source draft
and other official candidates remain unapproved. Even successful reviewed real candidate replay
would return `publication=False`; the public registry, domain release assets,
chart/download consumers and official joins remain disabled. Separate
release/quality approval and publication integration (#12/#13) are required.
The core keeps metadata, code and review decisions; large source/derived
assets live in independent domain staging/release storage only once cleared.
Do not commit uncleared source bytes to public Git. The future site must
consume a single pinned released manifest for both chart and download bytes.

## Local/CI entry points

```sh
python3 -m unittest tests.test_multisource
python3 -m tests.multisource_fixture
python3 -m nihonmetrics.validate --multisource /path/to/bundle dataset.id 1
```

An offline bundle contains registry.json and
releases/<dataset ID>/<version>/manifest.json plus its relative assets.
There is no review flag or CLI override. Without actual core review records
the last command denies the bundle. For a fully runnable **fictional** example,
see [fixture generator](../tests/multisource_fixture.py): 1942–1947 invented
total/subset rows (not Japanese data), explicit gaps and two date convention
breaks, zero vs suppression/unknown, two source mappings and two decisions
(equal overlap vs newer revision). The harness temporarily injects mock
approvals and runs the actual validator over two local bundles; each has
8 selected observations and both encodings. `test_multisource` exercises the
actual CLI as well as denial before raw reads, historical inventory, scope
and bytes tampering, incompatible encoding, and legacy boundaries.

Limits: maximum observation inventory uses the existing staging row limit;
this contract uses a single compressed pair, not a demonstrated full
national age-series production release or partitioner. The scoped next
step is file-level human review and controlled local inspection, approved
exact adapters/coverage/parity, then release-specific QA and rights review.
