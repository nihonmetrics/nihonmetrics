# ADR 007 — Portable, immutable domain releases

Accepted engineering direction (synthetic-only contract v1.0.0), 2026-12-29.
[Issue #7](https://github.com/nihonmetrics/nihonmetrics/issues/7).
[Rights gate #3](RIGHTS.md) remains mandatory. Real acquisition and a first
authorized domain repository are deferred in
[#16](https://github.com/nihonmetrics/nihonmetrics/issues/16).
No official source is approved or published.

## Trust and ownership

The protected core registry is authoritative for dataset identity, canonical
definitions, exact immutable release pins and transport locations. Future
domain repos own raw evidence, transformations and release artifacts. Use
one core library, registry and site, with no per-domain semantic forks.
Only append releases through a reviewed core PR. Consumers must compare the
new registry with the previously trusted registry, then verify all selected
manifest and artifact bytes. A relocated base URI may change; content
hashes, semantic identity and predecessor pins must not change.

| Proposed domain | Initial scope | Status |
| --- | --- | --- |
| nihonmetrics/data-demographics | population/aging candidates | First candidate; gated by #4 and #9 |
| nihonmetrics/data-healthcare | public health/social aggregates | Future; gated by #5 and #9 |
| nihonmetrics/data-economy | prices, wages, expenditure, labour | Future; gated by #6 and #9 |
| nihonmetrics/data-education | aggregate education statistics | Future; no sources selected |

Names are proposals only. Provision just one needed domain after specific
owner permission, source audit and shared semantic readiness. Domain
maintainers propose releases with quality reports, raw and terms evidence,
source-specific approval and reproducibility tests. Core maintainer review,
PR-only merges and mandatory checks apply to both the chosen domain and
registry. No new repositories, real data or broader permissions in #7.

## Versioned contract

The executable specification is
[federation.py](../nihonmetrics/federation.py); committed reference instances
are in [fixtures/federation](../fixtures/federation).
JSON objects are closed to unknown keys at validated boundaries; the parser
rejects duplicate keys. Canonical manifest bytes use sorted keys,
UTF-8, compact separators and one trailing LF. Human-readable reference
JSON files are re-encoded canonically for hashes.

| Object | Required content |
| --- | --- |
| Registry | contract version, shared catalog, ordered releases |
| Catalog | schema version, dataset IDs, domain, indicator, grain, geography, fields |
| Field | stable ID, type, unit, definition, original Japanese label/field, en/ja/zh/ko label, description, translation provenance, human review flag |
| Release pin | dataset ID, positive sequential version string, HTTPS base URI, SHA-256 of canonical manifest, previous manifest SHA-256 (null for first) |
| Manifest | version, synthetic status, identity, domain, predecessor, catalog digest, dependencies, coverage, revision note, rights request, raw evidence and partitions |
| Coverage | calendar grain, earliest/latest period, explicit gap period → reason |
| Rights | exact #3 release request and per-source scope, matched to separate core reviews |
| Raw | per-source snapshot and terms evidence path, bytes and SHA-256 |
| Partition | inclusive start/end, paired CSV.gz and Parquet descriptors |
| Artifact | safe relative path, SHA-256, byte size, row count, format, compression, contract schema version |

Manifest identity excludes the hosting URI. A release is resolved by
(dataset_id, version), never an implicit latest alias; the registry location
can point at a release on another repository/CDN without changing the
manifest bytes or consumer logic. Check the digest of the selected dataset
catalog entry and catalog version; appending an unrelated domain does not
invalidate other entries. Existing definitions cannot change within v1
without migration; #9 owns semantic evolution and review for official data.
The strict v1 profile supports fictional geography MOCK, one aggregate
count indicator per dataset and single-source identity transform.
Dependency tuple pins the core contract, catalog schema, encoder and
transform. All dataset dependencies and joins are rejected until reviewed
multi-source mapping and comparability contracts (#8/#9/#11).
A future contract version must specify additional types, multi-geography
keys, original source fields and denominator/population semantics,
non-calendar frequencies, mixed revisions and comparability breaks.

## Historical coverage and integrity

For each approved real source eventually enumerate all available periods
at original grain, including older archives. Record released and retrieved
dates, exact edition, table, license, citations, changes, exceptions and
terms evidence. Distinguish a gap (period with no row and explicit reason)
from a suppressed/unavailable observation (row with null and status).
Zero is an observed value. V1 supports annual YYYY and monthly YYYY-MM;
every period between earliest and latest must appear once or be a declared
gap. Historical range cannot shrink across releases in this profile.
Never silently discard old vintages; retain previous releases and a
revision note. Raw snapshot and terms files are immutable by digest. The
mock identity transformation verifies transformed rows exactly against
the source, including revised historical values, gaps and suppression.
Real backfill completeness requires publisher inventory review.

Each partition has matching compressed CSV and Parquet rows. The reference
uses UTF-8 CSV, LF, fixed header/order, integer/null encoding, gzip level 9
with mtime zero and no original name. Parquet uses PyArrow 25.0.1, schema
v1, Zstandard level 3, version 2.6, dictionary encoding disabled and
row groups of at most 10,000. Both formats have SHA-256, size and count.
The validator decompresses/decodes both, checks schema, actual compression,
rows, regenerated encoding, artifact hashes, coverage and source agreement.
Only the locally built bytes are decoded. Future ingestion must stream and
bound sizes/decompression instead of loading large archives in memory.
Partition large archives by period when justified. Repeatability is
tested under pinned Python 3.12/PyArrow and current codec implementation;
if a toolchain update changes bytes, don't overwrite pins. Use a new
version and record the toolchain. This is not a cross-platform bitwise
guarantee for future codecs.

Use small reviewed registry/catalog/manifests and chart projections in Git
(project budget <10 MiB/file). Large approved compressed artifacts belong
in independently versioned domain release assets, with immutable version
and hashes; no Git LFS or paid services required. Use a Pages build budget
of 100 MiB, no archive mirroring. GitHub documents the 100 MiB ordinary
Git file cap, 1 GB Pages publication cap and 100 GB/month soft bandwidth
limit. Release assets must be under 2 GiB each and at most 1,000 per release. Use flat asset names for GitHub release URLs; partition large archives and verify current limits before publishing.
Official references checked 2026-12-29:
[large files](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github),
[release limits](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases),
[Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits).

## Site consumption and gates

One exact selection must resolve to a VerifiedRelease: immutable dataset ID,
version, manifest SHA-256, decoded rows, per-partition download URL/hash
and verified attribution. Generate chart/table payloads from those rows,
use the same release identity, and publish only the verified artifact
links/checksums alongside citation, gaps, transformation disclosure and
reviewed localized metadata. Do not independently copy or edit chart
values. No consumer path may fall back to a previous/latest release on
failure. #13 must implement registry fetching, trust/pinning of previous
registry, bounded downloads, hash verification, chart projection, site
artifact binding, revocations/freshness and deployment gate. #12 owns the
accessible user-facing experience. The site is still the existing synthetic
concept; this ticket adds boundary docs only.

## Verification and deferred work

Run on Python 3.12:

    python3 -m pip install -r requirements.txt
    python3 -m unittest discover -s tests
    python3 -m nihonmetrics.validate
    python3 -m tests.federation_fixture

The last command builds actual compressed bytes, checks committed registry
and manifest pins and verifies every release using only test-injected
fictional rights decisions. The reference terms/approvals are invented,
including a mock policy identifier for exercising #3, and cannot authorize
any real data. Production core reviews stay empty. Two domains, three
versions, two grains, preserved historical correction, multiple partitions,
gap/null/zero semantics, both encodings, relocation and rejection tests
are covered. Artifacts are generated in memory rather than committed to Git;
raw mock bytes and canonical release pins are committed for reproducibility.

Deferred #16 is blocked on a separate grant to create the first domain
repository and source-specific rights and quality approval. It will
implement actual acquisition, scalable immutable source storage and
reproducible official ETL after #9/#8 and applicable #4–6. No live access,
official release, real source completeness claim, localization clearance
or site automation is delivered by #7.

## Shared semantics (#9)

The [v2 semantic registry and binding profile](SEMANTIC-REGISTRY.md) extend
this synthetic contract without rewriting its pinned v1 manifests.
Use `resolve_semantic` for exact, source-rights-checked semantic binding.
The site must consume both the manifest and semantic-entry pins.
