# ADR 009 — Canonical semantic registry v2.0.0

2026-12-29 · [Issue #9](https://github.com/nihonmetrics/nihonmetrics/issues/9)

**Status:** validated synthetic contract. Zero official sources approved,
no reviewed translations, no approved real joins. The schema is common
to future domain repositories and the website. It describes official
candidates without clearing them for acquisition or publication.

## Decision and trust boundary

Keep the existing foundation 0.1 demo and #7 v1.0.0 release bytes, IDs,
checksums and artifact encoding intact. Introduce a separately versioned
semantic registry schema 2.0.0 and semantic binding profile 1.0.0.
The trusted core owns the canonical registry, translation review records
and comparison reviews. Domains reference definitions and releases by
stable IDs, semantic version and content digest, independent of location.
The website must select the exact bound semantic and data versions.

Use [JSON Schema Draft 2020-12](../schema/semantic-registry-v2.schema.json)
for portable structure, and [semantic.py](../nihonmetrics/semantic.py)
for relational and evidence constraints. JSON Schema alone cannot verify
provenance, human review, compatibility or version history. The Python
validator is normative for those constraints. Unknown properties and
duplicate JSON keys are rejected. The CLI checks metadata only.

| Object | Required semantics |
| --- | --- |
| Registry | Schema version, binding profile, complete append-only entry and binding inventories |
| Dataset entry | Domain, classification, stable dataset ID, semantic revision, predecessor digest and revision note, authoritative Japanese definition, source inventory, row grain, missingness, geography/time/coverage, fields and indicators |
| Source entry | Stable contribution ID, publisher, exact table ID and original Japanese table label, URL, source revision, release/retrieval date, raw SHA-256 and digest of exact #3 rights scope |
| Geography | Code-system ID and version, level, explicit codes (strings preserve leading zeros) |
| Time | Gregorian or Japanese fiscal calendar, grain, frequency, point/interval basis. Fiscal year/quarter is labeled by its April starting year |
| Coverage | Inclusive earliest/latest periods, per-period/geography explicit gap reasons and methodology breaks |
| Field | Namespaced stable ID, physical column name, role, data type, unit, authoritative Japanese meaning, original source column and label per contributing source, four translations |
| Indicator | Stable ID, value/status field IDs, definition, measure kind, unit, reference population, denominator, index basis, method ID/definition and four translations |
| Translation | Label and definition, language-specific method/author/date, source definition digest, draft/needs-review/verified state, flags and nullable review evidence |
| Release binding | Dataset ID, exact data version and manifest digest, exact semantic version and semantic-entry digest |

The v2 schema supports multiple fields and indicators in an aggregate table.
Fields use integer (signed 64-bit), decimal (finite base-10 string to avoid
binary rounding in portable JSON), string or boolean. Observation values are
numeric. The shared unit vocabulary includes person, establishment,
transaction, count, JPY, JPY/person, JPY/establishment, JPY/transaction,
percent, per1000, index, code, period and dimensionless. Extending the
vocabulary, conversions, mixed grain, geography crosswalks and additional
calendar schemes requires an explicitly versioned contract change. Means
and rates require an explicit denominator and counts cannot have one.
Index definitions require a base. The code tests inconsistent units,
denominators, data types, time frequency and row-grain membership.
The contract models metadata; #8 still owns complete normalized-data QA.

### Illustrative synthetic data

The values in this table and all fixtures are invented, not Japanese
government statistics. Source and review examples use fictional hosts.

| Canonical ID | Meaning | Unit / denominator | Grain |
| --- | --- | --- | --- |
| mock.demographics.counts.count | Residents at year end | person / none | annual, point |
| mock.economy.counts.count | Retail transactions over the month | transaction / none | monthly, interval |
| mock.economy.wages.mean | Gross monthly wage bill divided by covered employees | JPY/person / covered employee count | monthly, interval |

The mock wage definition, shortened for readability below, illustrates one
measure. The complete record contains all required fields in the
[reference registry](../fixtures/semantic/registry-v2.json).
All four labels are drafts.

| Locale | Label |
| --- | --- |
| en | Average monthly wage |
| ja | 月平均賃金 |
| zh | 月平均工资 |
| ko | 월평균 임금 |

| Period | Value (decimal string) | State |
| --- | --- | --- |
| 2001-01 | 250000.00 | observed |
| 2001-02 | 0.00 | observed |
| 2001-03 | null | unknown |
| 2001-04 | null | suppressed |

A missing entire period is recorded as a gap, distinct from an observation
with a null value. Zero is observed only. Every missing, unknown,
suppressed, not_available or not_applicable value must be null. No
sentinels or NaN. Observation identity is the full declared row grain.
No duplicate rows or unknown geography/period; no observation can occupy
an explicit gap. Completeness across dimensions and original source
coverage inventory are #8 and #16, not inferable from metadata alone.

## Localization and review

Japanese original definitions are authoritative. Each language records a
SHA-256 of its source definition, provenance method and author, date,
draft or needs-review flags and optional review. For verified state,
review date must follow creation, flags must be cleared, evidence URI
must exist in the exact separately controlled core review record, and
review digest must bind the entire localized payload excluding the review
itself. Recheck when the source meaning/text or the translation changes.
Synthetic translations cannot claim verified state even with mock review
data. An official candidate can be structurally valid without reviewed
translations, but this fact never enables publication. Core trusted
review maps default to deny unlisted targets. The exact [C/EN/JA review
receipt](POPULATION-PUBLIC-REVIEW-V1.md) covers only the first population
release display projection. #10 owns actual multilingual reviewer
authorization, evidence retention, workflow, editorial QA and status UI.
No assertion of reviewer identity can be proven from metadata alone.

## Compatibility, revisions, migrations

Dataset IDs are globally unique, domain-prefixed and independent of
locations/languages. Synthetic IDs are separately namespaced under mock.
Field IDs use dataset_id.column_name; indicators use dataset_id.concept.
IDs cannot collide, even between field and indicator types. Source IDs
are scoped to their dataset. Each dataset has a sequential semantic
version chain from 1, with SHA-256 of the exact prior canonical entry.
Data release version and semantic version are independent. Both are
strings, exact pins, and have immutable histories.

Compatible revisions may add provenance, new source editions, updated
draft wording and historical coverage. Original Japanese meaning,
measure/denominator, method, time/grain, geography code-system version,
field shapes and missingness must remain identical. In this conservative
version, changing the geography code set also requires migration.
Historical range cannot shrink. Existing source revision identifiers
cannot acquire new bytes, even after intervening editions. Stable
source contributions cannot silently switch publisher or table.
The registry validator compares against the previous trusted registry
to reject removal or rewrites, including release binding changes.
An incompatible meaning must use a new canonical dataset/indicator/field
namespace and explicit migration documentation. No automatic relabeling
or silent conversion. New schema majors require explicit new validators
and migration tests, preserving prior pins. Source revisions and
methodology breaks must be disclosed; #11 owns reviewing cross-vintage
comparability.

### Manifest integration

Existing #7 v1.0.0 manifests reference the older physical encoding catalog.
Changing those bytes would invalidate releases. The new **semantic binding
profile 1.0.0** is an append-only sidecar in the trusted semantic registry.
It pins the exact existing immutable manifest digest to the canonical
semantic entry digest and semantic version. The semantic-bound resolver
in [federation.py](../nihonmetrics/federation.py) verifies the complete
binding inventory, then verifies manifest bytes, source rights via #3,
raw/terms/artifact checksums, original compressed rows and previous release
chain through the existing #7 resolver. It also matches the semantic
coverage, geography, grain, physical field/indicator IDs, source versions,
original columns and rights-scope digest. It validates decoded rows against
the new semantics and returns the exact verified release and semantic pin
with an explicit synthetic flag. Missing/mismatched bindings, unknown
versions, unresolved rights and official classifications fail closed.
Never fall back to an older/latest definition. Legacy v1 remains a pinned
synthetic-demo interface only; future consumers use the bound resolver.
The wage mean is a metadata/observation fixture without a v1 release
binding because v1 physical encoding supports only single integer counts.
Real, multisource/mean and multi-geography releases must extend #7 under
#16 before ingestion. #13 owns site fetch, previous trusted-registry
comparison, data/semantic pin verification and presentation gating.

## Comparison and join boundary

Matching columns or translated labels cannot establish comparability.
The preliminary checker rejects mismatched classification, authoritative
indicator definition, measure, unit, population, denominator, basis,
methodology, value/status types, geography system/version/codes, calendar,
frequency/grain, row key semantics, coverage and methodology breaks.
It also requires a separately controlled approved review for the exact
ordered pair of dataset/semantic versions and indicator IDs, with both
entry digests, reviewer, evidence URL and review date after latest
source retrieval. Unknown pairs or changed revisions fail. The exact
equal-coverage policy is deliberately conservative. [ADR 011](COMPARABILITY.md)
adds an observation-level gate with exact bound release and batch selectors,
review evidence, temporal continuity and suppression checks. Overlap-only
joins and conversions remain unsupported. This preliminary function does
not perform a join, approve source rights or certify data; #7 continues
rejecting all joined releases.
Only tests inject fictional compatible pair reviews.

## Verification

On Python 3.12 install the pinned dependencies and run:

    python3 -m pip install -r requirements.txt
    python3 -m unittest discover -s tests
    python3 -m nihonmetrics.validate
    python3 -m tests.federation_fixture
    python3 -m nihonmetrics.validate --semantic fixtures/semantic/registry-v2.json
    python3 -m tests.semantic_fixture

The reference contains four semantic entry versions (two historical
population revisions, monthly retail counts, and a synthetic wage mean)
and three exact immutable #7 release bindings. The last command exercises
the actual compressed v1 artifacts with the bound resolver and test-only
rights reviews. No real dataset, checked-in human approval, network
acquisition or publication. #10 human localization review remains separate; see ADR 011 for the
synthetic observation-pair policy.

## Staging extension (ADR 008)

The separate [v2.1.0 staging schema](../schema/semantic-registry-v2.1.schema.json)
supports explicit irregular point dates and inclusive intervals. Only
synthetic entries and zero release bindings are permitted; existing v2.0.0
pins remain unchanged. See [normalization and migration rationale](OBSERVATIONS.md).
