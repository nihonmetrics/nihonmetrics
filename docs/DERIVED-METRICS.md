# ADR 021 — Versioned derived metrics, synthetic-bound profile 1.0.0

[Issue #21](https://github.com/nihonmetrics/nihonmetrics/issues/21).
**Implementation status:** offline, synthetic-bound calculation engine.
No official derived metric, real comparison clearance or publication.

## Decision and trust boundary

Use a separate versioned, declarative registry; do not change existing
release, rights, semantic, observation, public release or comparison
contracts. Use exact #3 / #7 / #8 / #9 replay and the unchanged #11
pair policy. Do not authorize calculations based on a label, common
year, source availability, caller assertion, pre-normalized rows or
a public release alone. A trusted registry is metadata, not rights or
pair review. Only mock.* bound releases and fictional review evidence
are supported here. In particular, no real source or historical
candidate is admitted by this engine. No arbitrary executable formula,
new review inventory, network acquisition, interpolation, forecast,
causal inference or publishing operation.

Trusted core inputs: append-only metric registry; semantic and release
registries; pinned source mapping profiles; exact immutable asset reader;
existing rights and comparison inventories. A caller may select only an
exact metric ID/version/definition digest and target period. JSON Schema
checks shape; the Python API is normative for relational validation.

- Metric ID/version, explicit predecessor digest and revision note.
  validate_registry(new, previous=old) rejects removing or rewriting
  previous definitions. New definition, rounding or binding means a new
  version, not a mutable alias or latest. Definitions and results have
  separate fixed contract 1.0.0.
- Classification: synthetic; origin: nihonmetrics_calculated; title
  (localized label), authoritative JA definition, EN/JA/ZH/KO labels and
  definitions pinned to its source-definition digest, synthetic method,
  provenance, draft status, no human review; purpose and limitations.
  This is separate from a publisher-supplied official indicator.
- Each role pins a #11 exact anchor selector (dataset and indicator IDs,
  data version/manifest hash, semantic schema/version/hash, source ID,
  revision, snapshot and rights-scope hashes, mapping hash, observation
  and vintage IDs and **complete** normalized batch digest). Also binds
  geography system/version/level/code, exact dimension JSON, time
  calendar/grain/frequency/basis, unit and full exact source rights scope
  (citation, transformations, edition, terms, credit). The anchor fixes
  the single series and its reference-date convention, not the target.
  All admitted roles must replay unchanged; no dynamic dataset discovery.
- Profile 1 supports the existing immutable #7 synthetic single-geography,
  non-dimensional integer-count releases with regular Gregorian annual
  or monthly periods. The reference fixture uses fictional geography MOCK,
  not real national data. No unbound staging, irregular grain,
  cross-geography aggregation, dimension crosswalk, heterogeneous measure
  conversion, implicit weighting or mixed vintage. Any future extension
  requires a new explicit profile and evidence.

## Declarative operators and conventions

Let x_t mean the primary series at exact reference period t, and
d_t the explicitly declared denominator series. A formula is an
enumerated operator with only its specified window/base parameters and
denominator relationship, never an expression string. All operands
must be observed, and any denominator must be **strictly positive**.
Missing altogether, gap, suppression, unknown, unsupported period,
insufficient window, zero/negative denominator, invalid or stale
evidence reject the entire calculation; no partial number, imputation,
interpolated gaps or substituting zero. A true observed numerator zero
is valid where mathematically defined.

| Operator | Exact arithmetic | Output unit and boundary |
|---|---|---|
| difference | x_t − x_(t−1) | Input unit; one preceding period, not nearest available |
| yoy_growth | 100 × (x_t − x_(t−k)) / x_(t−k) | percent; k=1 annual, 12 monthly; all periods in between must be observed |
| ratio | x_t / d_t | dimensionless, same-unit distinct datasets and exact matching period |
| share | 100 × x_t / d_t | percent; declared part-of-whole relationship, 0 ≤ numerator ≤ denominator |
| per_capita | x_t / d_t | dimensionless in this narrow person/person fixture; denominator is a person count |
| rolling_average | sum(x_i for i=t−w+1…t) / w | same input unit; trailing equally weighted w=2…60 regular periods, complete window only |
| rebase | 100 × x_t / x_b | index, explicit baseline b, b ≤ t, positive base and complete comparable interval |

The per_capita operator implements arithmetic, but this profile **does
not authorize** cross-unit expenditure/person, beds/1,000 population,
age-group shares, dependency ratios or different population-scope
joins. #11 currently requires identical authoritative measure/definition,
unit, denominator, source publication date, coverage and alignment for
cross-series pairs. A future real denominator relationship must have its
own reviewed compatibility semantics and exact evidence, not merely a
human-readable note in a metric. The synthetic registry's relationship
notes document invented fixture intent; they are not review records.
This limitation intentionally prevents misleading real dashboard
calculations. No change to #11 here.

For a temporal operator, resolve every period in the requested interval,
verify all states and one reference anchor convention, and obtain the
exact #11 temporal endpoint decision (full batch digest and contiguous
window covered). For a two-input operator, require the exact ordered #11
join review at the selected period. Rebase at its own base uses the
single positive observed row (no comparison of different observations).
Even with evidence present, the numeric denominator and part-of-whole
checks remain mandatory. No inferred comparisons from other approved
pairs. Boundary and method gaps are enforced by the existing gate.
An explicit interval over 600 periods is rejected rather than trimmed;
rolling windows are bounded separately at 60.

Use Python exact reduced rational arithmetic (Fraction) throughout.
Input int64 count values retain their exact values; the arithmetic
helper also accepts canonical decimal strings for future supported
profiles, without granting decimal-release admission. JSON results
carry numerator and positive denominator as strings (no binary float,
scientific notation, overflow into JavaScript numbers, or rounding at an
intermediate step). One final half-even rounding to a registry-fixed
0–9 decimal places gives a fixed-point display string; negative rounded
zero is represented without minus sign. Display precision does not
improve input source resolution or justify significance. Preserve source
units and lineage; future source-specific precision needs explicit
validation rather than inferred measurement error.

## API, local CLI and exact result

- [Portable JSON Schema](../schema/derived-metric-registry-v1.schema.json)
  includes registry, $defs/request and $defs/result.
- [Pinned invented metric registry](../fixtures/metrics/registry.json)
  and [reference request](../fixtures/metrics/request.json) contain
  **no Japanese statistics**. They demonstrate seven operations and
  a monthly YoY definition. All fixtures and pair/rights doubles are
  constructed only by the test harness.
- Python API: nihonmetrics.metrics.calculate(metric_registry, request,
  semantic_registry, inputs, release_registry=..., reader=...) takes
  trusted comparability.BatchInput profiles by input role. There is no
  parameter for review overrides, external formulas or client rows.
- Result is one canonical JSON object with publication: false,
  classification: synthetic_derived, origin: nihonmetrics_calculated,
  metric and request SHA-256, exact formula/unit, selected reference
  bounds/date/coordinates, exact rational and rounded display string,
  all operands **including continuity-only rows** with exact #11 selectors,
  role/usage, original unit/measure/denominator, source rights scope and
  trusted rights-review digest, and exact comparison request and review
  hashes. f.digest(f.json_bytes(result)) hashes the canonical result
  bytes; s.digest is the existing canonical metadata/request hash
  convention (no trailing LF). A changed review changes its evidence pin.
  No independent human localization, metric quality or publication review
  is asserted by a successful synthetic calculation.

The real local API/CLI selects immutable assets from an offline bundle:

~~~text
bundle/
  semantic.json
  release-registry.json
  profiles.json               (map primary and, when needed, denominator to #8 profiles)
  releases/<dataset-id>/<data-version>/manifest.json
  releases/<dataset-id>/<data-version>/... exact manifest paths
~~~

~~~bash
python -m nihonmetrics.metrics validate fixtures/metrics/registry.json
python -m nihonmetrics.metrics compute METRIC_REGISTRY REQUEST BUNDLE
# Reproducible invented CLI example, with explicit fixture-only review doubles:
python -m tests.metrics_fixture
python -m unittest tests.test_metrics
~~~

The normal compute CLI fails absent trusted current review records, even
for fabricated data; the test module runs the actual CLI with fictional
doubles and a temporary local bundle, and tests denial without them. It
does not install any review records or supply a production bypass.

## Hand-computable examples (invented only)

A fictional annual primary sequence 100, 120, 90, 0, 30 has respectively
+20% then −25% YoY, then −100%; the next growth is unavailable because
its denominator is zero. Difference 120→90 is −30 persons. First
three-period trailing mean is exact 310/3, display 103.33. Index of 90
against 100 is 90.00 (base itself is 100). With a declared fictional
whole of 180, a 90-part gives share 50.00%, ratio 0.50; no actual
population composition claim. Monthly growth from 100 to 160 after 12
equal reference periods is 60.00% only when all 13 observations and
review are valid. A missing intermediate month disables it. Exact
half-even rounding maps 1/8 to 0.12, 3/8 to 0.38.

## Dashboard integration boundary (#22/#23, later)

Select official observations, labels, downloads and source metadata from
a single already-admitted immutable public release; never copy these
mock outputs into Pages. The existing four-year original-edition
population series spans separately published sources/vintages; this
synthetic-only #11 profile cannot approve its temporal differences,
growth, rolling or rebasing. The historical cohort and localization
correction are separate #16 work and not inputs. A supported real
comparison profile with exact reviewed semantic/methodology/geography/
vintage and source-rights evidence, the domain metric pack and actual
publication-quality/language decisions are required **before** serving
numbers. No chart or download from this change. The future site must
use a derived result artifact/version with the exact metric definition,
source release hashes, ordered operands and comparison evidence, one
canonical result for cards/charts/tables/downloads with accessible
formula, unit, precision, edition and limitations. Ineligible metrics
should show a specific unavailable state/reason, never fabricated or
zero-filled values. No public metrics are authorized here.
