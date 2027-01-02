# Roadmap

M0: establish public-data-only governance, schema, synthetic fixture, static demo and CI. M1: validate license terms, release/version, table IDs and exact definitions for first 12 candidate datasets in [SOURCES.md](SOURCES.md); document per-source review and prioritize three themes. M2: build repeatable official aggregate ETL with raw-to-normalized provenance, units, revisions, quality tests and immutable releases. M3: human-review English/Japanese/Chinese/Korean semantic mappings; preserve original Japanese fields; audit comparable/unsupported joins; localized chart/table evidence. M4: publish validated datasets and downloadable CSV/Parquet once official source and license approvals pass; only publish source-backed results. M5: explore evidence-backed question answering with source references, citations, refusal on unsupported joins or missing data, test against benchmark and manual review before enabling. No paid API/AI or commercial launch without explicit approval.

## Curated source of truth and publication

Core owns shared validation, [rights review](RIGHTS.md) and the semantic catalog.
Each future domain repository owns independently versioned aggregate releases.
[#7](FEDERATION.md) defines and tests the portable synthetic manifest and domain plan.
[#16](https://github.com/nihonmetrics/nihonmetrics/issues/16) tracks deferred real acquisition and scoped provisioning after source and semantic approval.
Use synthetic inputs until then. One site must resolve charts, citations and
downloads from the same exact release and verify its checksums.

The [shared semantic registry v2 and release binding profile](SEMANTIC-REGISTRY.md)
establish canonical metadata and evidence checks (#9). #10 owns human
localization review operations, #11 comparison/join review and execution,
and #16 real acquisition after source-specific rights and scope approval.

[#4](POPULATION-SOURCES.md) establishes four population/aging metadata-only
candidates; exact historical inventory, rights and domain acquisition remain
blocked under #16. No source is approved for release.

[#8](OBSERVATIONS.md) establishes a synthetic-only observation normalization
and historical inventory validation contract; explicit irregular periods use
separate staging-only semantic v2.1.0. Existing v1 release contracts are
unchanged. The first official release still requires #16 source-specific
rights, inventory, scoped domain provisioning and real release enablement,
plus #10 and approved real comparison evidence as applicable and #12–13
publication integrity.

[#11](COMPARABILITY.md) adds the default-deny exact-pair policy for
synthetic normalized observations. Temporal comparisons and cross-series
joins use separate rules; no real comparison is approved, no new
joined release is supported and #16 remains separate.

[#21](DERIVED-METRICS.md) defines the synthetic-bound versioned derived-metric
registry and calculation engine (seven declarative operators, exact source
replay and comparison evidence). #22 applies a domain pack only when a real
reviewed comparison profile permits the operation; #23 consumes the exact
verified result/source versions. No official derived facts approved here.


[#16 corrected historical stage](POPULATION-HISTORY-JA-CORRECTION-REVIEW.md):
25 October 1 national total rows (2000–2024, April 2025 historical
vintage), distinct from the original immutable 2021–2024 public release.
The explicit private candidate is ready for exact separate C/D review;
no new public release or updated chart. Earlier/later years remain
separate source/coverage/change-of-definition review work.

[#30](PUBLICATION-CALENDAR.md) adds the v1 read-only population publication
calendar and metadata-change pilot: separate product identities, pinned
source metadata/terms projections, immutable release bindings, JST
planning, cache/backoff and fail-closed review candidates. No scheduled
acquisition, refresh or publication yet; #30 remains open.
