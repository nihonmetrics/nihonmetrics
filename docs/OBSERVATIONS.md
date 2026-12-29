# ADR 008 · Aggregate observation normalization (accepted implementation, synthetic only)

[Issue #8](https://github.com/nihonmetrics/nihonmetrics/issues/8) · Profile 1.0.0

**No official observations, source mappings, rights clearances, reviewed
translations, or domain infrastructure.** Inputs to the callable core are
trusted, reviewed-in-Git *synthetic* registry/mapping documents and raw bytes.
A synthetic flag by itself is not evidence that an arbitrary file is safe.
Only the checked-in fixture suite exercises this profile; future domain
maintainers must pin actual reviewed mappings and rights in a protected PR.
This profile has no network or publication operation.

## Boundary

1. Core validates the full [semantic registry](SEMANTIC-REGISTRY.md), including
   immutable version/predecessor semantics, source revision/snapshot pins and
   localization states. The profile pins the exact semantic entry SHA-256,
   source ID, revision and snapshot hash. One source per staging batch.
2. Verify the exact bytes against that source snapshot. Verify the raw
   envelope's fictional classification, source table/revision and original
   unit/denominator labels against the pinned mapping; no inferred conversion.
3. Match original column names to semantic source-column references, exact
   geography/version codes, typed dimension codes, explicit original period
   codes and reference dates, and original status/marker pairs.
4. Check the full declared period/series grid (max 100,000 cells for this
   synthetic reference). Gaps omit an entire geography-period; a missing
   cell inside the inventory must instead have an explicit state. A series
   enumerates only supported combinations. All mapped geography/dimension
   codes must occur in the inventory. No accidental dimension cross product.
5. Validate types, values, unique row grain, semantic unit/denominator,
   coverage and revision, then output canonically ordered long records.
   Any error rejects the **whole batch** without emitting partial results.
   Caller retains the original bytes and failure evidence in quarantine; no
   automatic correction, filtering, imputation, aggregation or joining.
6. Encode the staging records in deterministic CSV.gz (UTF-8, fixed field
   order, gzip mtime 0, level 9) and Parquet (PyArrow 25.0.1, ZSTD level 3,
   fixed schema, row group 10,000, no dictionary). Same exact typed rows
   round-trip; use SHA-256 on each encoded byte stream. Decode checks canonical
   encoding, not approval or source truth. Replay raw + trusted metadata
   through normalization to validate provenance.

## Contract and identities

| Part | Representation |
| --- | --- |
| Dataset, indicator, value/status fields | Canonical stable IDs from registry, no field name guessing |
| Geography | Code system, version, level, canonical code; lookup keyed by exact original strings (leading zeros retained); version ≠ boundary harmonization permission |
| Period | Canonical label, calendar, frequency/grain, inclusive start/end, explicit reference date for point measurements (null for intervals) |
| Dimensions | JSON object keyed by stable field IDs with exact typed values; separately enumerated supported series |
| Measure | Datatype, canonical unit and full measure and denominator JSON, including population scope and methodology ID; raw unit/denominator tokens in pinned profile/header |
| Value | Signed int64 for integer; decimal **string** using exact plain notation (no float, exponent, separators or silent rounding); disjoint nullable physical columns |
| State | observed, missing, unknown, suppressed, not_available, not_applicable; observed zero remains a value; otherwise value must be null after explicit raw marker mapping |
| Source | Dataset-scoped source ID, publisher, original table ID/JA label, URL, revision, release/retrieval dates, raw bytes SHA-256 and exact rights scope digest |
| Lineage | Exact original field/token JSON (including original codes and status), SHA-256 of canonical raw row JSON, exact raw snapshot/semantic/profile hashes; snapshot is the original byte-level authority |
| Release | Exact release version + manifest SHA-256 only when verified through #7; otherwise both null |
| Classification | Always synthetic_staging, never official or approved |

`observation_id` is SHA-256 of canonical JSON of dataset, indicator,
geography scheme/version, canonical series, time semantics, period and
reference date; revision and value are excluded. The dataset and geography
version must change appropriately for incompatible meaning/boundary changes
under #9; changing a point's actual date identifies another observation.
`vintage_id` additionally hashes semantic entry digest, source ID/revision,
raw snapshot, mapping SHA-256 and release version/manifest pin (or null).
An amended source must use an explicit new revision and a correctly linked
semantic entry; the old observation ID remains stable if meaning and
reference date do not change. The registry rejects same-revision changed
bytes. The trusted Git profile is itself pinned by its exact content hash;
changes to mappings require a new reviewed profile and replay, not mutation
of existing staged artifacts. A staging artifact is never an overwrite of a
manifest asset. No cross-domain comparisons are authorized by key equality.

## Calendar / coverage

Annual, quarterly, monthly, daily Gregorian (and annual/quarterly Japanese
fiscal, e.g. FY2019 Q4 = 2020-01-01–2020-03-31) have exact inclusive
calendar bounds. Point references must explicitly be inside those bounds.
All regular period labels between declared endpoints must occur exactly once
in the mapping, including gaps. Dates use strict ISO (no era, month/day
guessing, timezone coercion or interpolation). A period must not be after
the source release vintage.

The #4 metadata shows some historical surveys are not annual observations,
and historical complete life tables can cover multi-year intervals. V2.0.0
registry and binding profile 1 remain unchanged for supported releases.
**Separate v2.1.0 synthetic staging schema** introduces `irregular` grain
and frequency, using ISO date for a point, or `YYYY-MM-DD/YYYY-MM-DD` for
an inclusive interval. Each label and its original code must occur in
an explicit non-overlapping schedule, with exact earliest/latest labels,
gaps and methodology breaks. No regular-year completeness is fabricated
between scheduled surveys. The schedule is a reviewed input, not a claim
that the actual archive has been inventoried. V2.1 has no release bindings
and is synthetic-only; version transitions through append-only registry
comparison explicitly fail rather than silently reinterpret history.
Release support requires an intentionally versioned future manifest
migration and actual per-source evidence. The current v2 units and
denominator restrictions remain unchanged (life-expectancy years and
source-specific scaled counts, e.g. thousands of people, require a reviewed
semantic/transform extension under #16 rather than guessing conversion).

## Readable invented example

The committed [annual mapping](../fixtures/observations/annual-mapping.json)
and [raw snapshot](../fixtures/observations/annual-raw.json) use entirely
invented labels, not e-Stat class codes. For one row:

| Original | Canonical |
| --- | --- |
| 架空期0 | 1942; reference 1942-12-31 |
| 架空甲 | MOCK-A in mock.geo v1 |
| 架空部分 | subset |
| 架空値 = "0", 架空状態 = 有効 | integer 0, observed |

Another status 秘匿 with X maps to suppressed/null, never zero. An invented
archive gap for MOCK-B in 1943 means no row is allowed for that cell.
The survey fixture has irregular fictional points in 1922, 1971 and 2024;
the economy interval fixture has exact pre/post-war and recent invented
intervals with high-precision decimal values and denominator metadata.
No actual population, age groups, prefectures or agency fields are modeled.

Run locally from the core repo (Python 3.12 and pinned requirements):

```sh
python3 -m nihonmetrics.validate --observations fixtures/observations/annual-registry.json fixtures/observations/annual-mapping.json fixtures/observations/annual-raw.json
python3 -m tests.observations_fixture
python3 -m unittest discover -s tests
```

For domain code (trusted mapping and registry supplied by maintainer):
```python
from nihonmetrics import observations, semantic, federation
from pathlib import Path

root = Path("fixtures/observations")
records = observations.normalize(
    semantic.load_json(root / "annual-registry.json"),
    semantic.load_json(root / "annual-mapping.json"),
    (root / "annual-raw.json").read_bytes(),
)
for fmt in ("csv.gz", "parquet"):
    blob = observations.encode(records, fmt)
    assert observations.decode(blob, fmt) == records
    print(fmt, len(records), len(blob), federation.digest(blob))
```

## #7 and #3 integration

`normalize_bound_release` first calls `federation.resolve_semantic` with
the trusted core registry, semantic registry, selected dataset/version
and reader. That gate enforces #3 source rights (including freshness,
attribution, exact terms and raw snapshot) and exact #7 manifest and both
compressed formats, then #9 exact source, semantics and coverage pins.
Only after success, replay the pinned raw snapshot using the explicit
legacy synthetic identity-column map; compare all canonical wide rows
with the verified release rows. Include the exact source release version
and manifest hash in every staging record. Legacy v1 physical rows have
no original unit/denominator columns; the adapter checks the legacy
count profile and verified metadata (point reference dates are supplied
by the trusted synthetic profile, not inferred from raw bytes).
The resulting records are **not** replacement download/website assets,
even with a bound hash; charts/downloads still resolve the original
manifest's exact checksummed files. No review is added to the rights or
translation inventories, and no v2.1 staging registry can bind a release.

## Deferred and smallest route to the first real demographics dataset

* #4 is discovery only: source rights, exact downloaded metadata,
  coverage inventory, true original units/codes, population scope,
  revision snapshots and comparability remain pending. No live claims.
* #16: separately authorize the first domain repository and exact source
  retrieval, select a national annual count slice such as Population
  Estimates with a single defined population scope, verify all available
  historical years and gaps with exact rights, preserve original revisions
  and approve precise mappings (including any scaling or unit changes).
  Implement and validate appropriate real-release profile, schema migration,
  partitioned compressed artifacts and quality gates before publication.
* #10: actual human localization evidence; #11: detailed comparability
  and join permissions (default-deny, no joins needed for single series).
* #12–13: charts, downloads and automated integrity checks using same
  approved pinned manifest. Neither changes here nor fixture existence
  makes any official dataset live.
