# ADR 011 — Exact observation comparability policy v1.0.0

Status: implemented synthetic-only policy; no approved official comparison,
real source acquisition, computed statistic, joined release or publication.
Issue [#11](https://github.com/nihonmetrics/nihonmetrics/issues/11).

## Decision

A matching label, numeric datatype, similarly named geography or year does not
make observations comparable. Use the exact #3 rights, #7 manifest, #9
semantic registry and #8 normalization contracts, with a separate policy
version. Keep the old `semantic.check_join` metadata-only checker and all
existing schemas, artifact bytes and registry pins compatible. It remains a
preliminary check, not permission to compare rows. The shared strict semantic
predicate is reused by the new gate.

The core owns registries, source mappings, readers, and the separate
`COMPARISON_REVIEWS` inventory. **It is empty in the implementation.**
Only offline tests inject fictional review evidence, not actual source,
human translation or comparability approvals. The request is untrusted:
neither it nor a normalized client row can grant permission. Consumers must
use trusted immutable core inventories and a trusted read-only artifact
reader; the function does not fetch URLs or install anything.

## Allowed operations (both default deny)

| Operation | v1 requirements |
| --- | --- |
| Temporal | Same dataset, indicator, semantic entry, exact source/rights snapshot, mapping and complete normalized batch, including same release version and manifest when bound. Exact same geographic system/version/level/code and dimension codes. Strictly increasing non-overlapping periods at one regular frequency/grain; same point-reference convention (start, end, or identical calendar-relative month/day) or interval basis throughout. Every intervening period must exist and be observed; a declared geography-specific gap or methodology break after the first endpoint through the last rejects comparison. No comparison across vintages, no interpolation, no irregular cadence. |
| Cross-series join | Distinct datasets, both exact immutable #7 release bindings. Authoritative Japanese indicator and dataset definitions, full measure (kind, unit, denominator, reference population, basis, methodology), value/state field types, units and definitions, missingness semantics, geography, time, row grain and coverage must agree; no declared methodology breaks. Same geography and exact period ID, bounds and point date, same source release date, separately pinned source revision labels/hashes. No dimension crosswalk in v1, no overlap-only join. Returns exactly one pair, not a merged table, trend, ratio, sum or other derived value. |

The unbound path supports **only** explicitly synthetic temporal staging
against immutable raw bytes, profile and semantic entry hashes; data and
manifest versions are null. Bound datasets cannot be downgraded. All
cross-series joins require bound releases. The bound resolver revalidates
current rights, terms and source checksums, semantic bindings, and both
compressed encodings before normalization. The gate verifies the entire
normalized batch, not just selected rows. A true observed zero is valid;
missing, suppressed, unknown, not available and not applicable are not.
Suppressed/missing intervening observations cannot be bypassed. Unknown
request keys, arbitrary conversions, aggregation, nearest periods, inferred
mapping and interpolation are not supported. No official data or
source-specific mappings are supplied.

## Request and evidence

Python API:
`nihonmetrics.comparability.evaluate(request, semantic_registry, left_input, right_input, *, release_registry=None, reader=None)`.
`BatchInput(profile, raw=None)` carries a trusted #8 mapping (plus raw
bytes only for unbound staging). For bound input provide the trusted #7
registry and reader. A request has exactly these fields:

- `contract: "1.0.0"`, `scope: "synthetic_bound"` or `"synthetic_staging"`,
  `operation: "temporal"` or `"join"`, `alignment: "exact"`.
- `left` and `right`: exact selectors built using
  `endpoint(normalized_records, observation_id)`. Each records dataset,
  indicator, semantic schema/version/SHA-256, data version/manifest SHA-256
  (both null only for staging), source ID/revision/snapshot and rights scope
  SHA-256, mapping SHA-256, observation ID, vintage ID and a SHA-256 of the
  complete canonical normalized batch. No selectors such as "latest".
- The trusted inventory is keyed by SHA-256 of the entire canonical ordered
  request, including operation, scope, alignment, both observation IDs,
  vintages and all immutable pins. Evidence requires matching contract and
  request digest, synthetic-fixture classification, approved status,
  nonempty reviewer and rationale, fictional HTTPS evidence URL, review
  date at/after both retrieval dates and not in the future, unexpired
  expiry (maximum 365 days from review). Reverse order, changed release,
  mapping, row, batch or request needs its own evidence. No caller-provided
  reviews; rights review is independently mandatory for bound data.
- Success returns original validated normalized rows (including exact
  integer or decimal value, unit, original tokens and full lineage), scope,
  operation, request and evidence hash, and `publication: false`.
  A failure raises; there is no partial pair or fallback. Authorization
  is deterministic for unchanged trusted inputs and review validity time.
  Draft multilingual metadata stays draft.

## Reproducible example

Install pinned requirements on Python 3.12. Run the actual entry point
against local mock release bytes and review doubles:

```sh
python3 -m tests.comparability_fixture
python3 -m unittest tests.test_comparability
python3 -m unittest discover -s tests
```

The executable example constructs exact selectors and calls the API. Its
invented release `mock.demographics.counts/1` includes 1998 count 1 and
1999 observed zero, a 2000 archive gap, and 2001 suppression. A temporal
1998→1999 request can pass the injected exact test evidence; 1998→2002
fails for the gap. An independent invented `mock.economy.residents/1`
has 1998 count 17 and a matching Japanese resident-count definition.
A cross-domain pair for 1998 only passes after both bound releases and
the exact ordered pair review pass. The 1942→1943 staging case uses
the existing historical normalization fixture, not Japanese statistics.
The tests exercise altered units, population/denominator, measure
definitions despite same labels, method, geography/version, calendar,
grain, row dimensions, reference date, revision, hashes, missingness,
rights, evidence lifetime and unsupported operations. The isolated
metadata predicate tests also cover denominator incompatibility, which
cannot be represented by the current count-only v1 bound profile.

## Boundaries and rollout

No new joins in release manifests: #7 still denies all joined releases.
This policy is an additive staging API, not website functionality or
official human review. No real comparison may be enabled until exact
approved source rights and quality, reviewable historical mappings and
an explicit new official policy/profile are available. Wider overlapping
coverage, exact supported unit conversions, definition crosswalks,
irregular periods, changing geography and methodology, revised-series
comparison, and many-to-many joins need explicit future contracts and
evidence; no automatic approval. #10 human localization review, #16
official domain acquisition/release, and #12–13 integration remain
separate. No change to the demographics repository.
