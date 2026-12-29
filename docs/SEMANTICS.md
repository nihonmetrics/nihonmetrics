# Four-language semantic layer

Canonical stable dataset, indicator and field IDs identify definitions independent of localization. A change in meaning requires a new ID or explicit breaking schema version. Record source Japanese label/field/reference, publisher, access date, license status, datatype, unit, meaning/definition, geographic code system, time grain/calendar, row grain, missingness, source and dataset revision. Distinguish zero from missing; never coerce suppressed values to zero. Retain source revisions and immutable releases. Localized en/ja/zh/ko labels, descriptions and translation provenance each require a human-review flag; synthetic translations are draft only and never official translations. Explicitly record reviewed comparable joins and unsupported joins; no inference of comparability from translated wording or matching columns. Review population denominator, unit, price base, geographic boundaries, time, grain and revisions before permitting joins. See schema/indicator.schema.json and fixtures/metadata.json. Schema validation is a structural check, not semantic review.

## Current contract

The original 0.1 demo schema and the federation 1.0 catalog remain readable
for their pinned synthetic examples. The shared canonical vocabulary for
future domain metadata is [semantic registry v2.0.0](SEMANTIC-REGISTRY.md)
with [portable JSON Schema](../schema/semantic-registry-v2.schema.json).
Use the semantic-bound resolver before relying on v1 release data with
v2 definitions. This does not lift the synthetic-only publication boundary.
