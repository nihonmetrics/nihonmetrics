# ADR 022 — Population metric availability pack 1.0.0

[Issue #22](https://github.com/nihonmetrics/nihonmetrics/issues/22) —
bounded first implementation, **private availability inspection only**.
[#21's synthetic calculation engine](DERIVED-METRICS.md) and [#11's
comparison policy](COMPARABILITY.md) remain unchanged. A successful
upstream public fact admission does not admit a derived metric.

## Decision

Use an independent, versioned, declarative availability catalog, not a
second calculator. It documents potential metrics, symbolic formulas,
input relationships, units, prerequisites and draft language payloads.
The Python API is normative. The catalog is not a #21 executable registry:
it lacks the required exact comparison and metric review evidence. No
arbitrary expressions are evaluated. A real operator/profile, exact
semantic and comparison evidence, quality and language review, and public
metric artifact admission are separate future work. Adding a new edition,
changing a definition, prerequisite, rounding or binding requires a new
explicit version and exact review; never repoint existing bindings.

The pack pins four immutable **independent** population editions
by registry-byte SHA-256, manifest-byte SHA-256, semantic digest,
dataset ID and data version, using their actual production validators.
It neither discovers nor accepts other editions (including held
historical cohorts). Each verifier replays the existing A/B/C/D gates
and checks all three exact fact formats, checksums, canonical encodings
and provenance. An expired/unapproved or damaged input aborts the
whole inspection, even for a metadata-only request. No review overrides
or external execution/evaluation API. Do not merge or compare editions
with overlapping dates, different source vintages, scopes or dates.

| Exact edition (v1) | Coverage within that edition | Policy |
|---|---|---|
| [population-totals-v1](https://github.com/nihonmetrics/demographics/releases/tag/population-totals-v1) | 2021–2024 annual editions | No explicit affirmative comparison policy; default deny |
| [population-history-ja-corrected-v1](https://github.com/nihonmetrics/demographics/releases/tag/population-history-ja-corrected-v1) | 2000–2024, April 2025 historical edition | Explicit comparison denial; census benchmarks and estimate transitions |
| [population-censusbase-2025-v1](https://github.com/nihonmetrics/demographics/releases/tag/population-censusbase-2025-v1) | 2025 singleton | New final Census base, points only; no 2024→2025 change |
| [population-precensus-1872-v1](https://github.com/nihonmetrics/demographics/releases/tag/population-precensus-1872-v1) | 1872–1919 Yearbook edition | Historical Japanese nationals in Japan proper, distinct dates, methodology and territory; points only, not modern total |

Each result has `publication: false`, `classification: private_availability_plan`
and a catalog digest. Even if a future manifest has a permissive
comparison policy, this profile still cannot emit any derived result.
Literal and metadata statuses are distinct from metric calculation.

## API / local CLI

```bash
python -m nihonmetrics.population_metrics catalog
# BUNDLE is a local copy of the existing immutable public registry and
# release, not a private source or staging package.
python -m nihonmetrics.population_metrics inspect population-totals-v1 BUNDLE
python -m nihonmetrics.population_metrics inspect population-totals-v1 BUNDLE --period 2022
python -m unittest tests.test_population_metrics
```

Python: `catalog()`, `inspect_edition(tag, bundle, *, period=None)`.
The bundle must have exactly `registry.json` and `release/` containing
`manifest.json`, `facts.json`, `facts.csv.gz`, `facts.parquet`.
Use the domain repo's exact versioned registry, not a newly constructed
registry. No network fetching in the API; it verifies the supplied
local bytes against its immutable pins. Keep output private.

By default `period=None` selects the exact latest reference period
declared by that edition, not the largest population value, not a
latest edition selector, and not today's estimate. An explicit period
must be a four-digit ID. If missing or not observed, emit null with a
reason, never zero, nearest-neighbor substitution or interpolation.
The selected original observation is returned unchanged, including
literal unit, source precision, reference date, vintage, locator and
edition-specific annotations. Its population scope and time definition,
exact source citation, terms, processing, manifest and asset checksums,
and upstream review digest references are retained. The coverage count
counts admitted observation **rows** within one edition, not persons or
guaranteed contiguous coverage; never sum overlapping editions. Coverage
bounds, recorded gaps and breaks are carried as source metadata, not
inferred historical completeness. The scope partitions and revision
notice are preserved where available.

Each availability entry includes a stable metric ID/version, exact
definition digest (canonical semantic digest convention), kind, unit,
status, value and machine-readable reason codes. Catalog and output
bytes use the shared canonical JSON with terminal LF. Draft labels and
definitions in EN/JA/ZH/KO are assistant-authored, not reviewed
translations. Existing reviewed source language payloads are not
transferred to these metric definitions. For future website use, keep
source labels exact and do not display draft metric translations as
approved.

## Calculation conventions and prerequisites

The catalog describes signed difference, year-on-year growth, baseline
change, index, peak, rolling mean, annualized growth, revision
difference, 65+ and 15–64 shares, old-age dependency, and median age.
All are unavailable in this real profile.

- #21 operators are arithmetic hints (not real authorization). They
  demonstrate exact rational arithmetic, one final half-even rounding,
  no intermediate float and strict positive denominators on mock
  evidence. Source precision remains distinct from display precision.
  Baseline change, peak, annualized/revision change and median methods
  are not implemented operators in #21. Old-age dependency requires
  an additional explicit ×100-per-person semantics and a reviewed
  relationship: the existing ratio operator alone is not sufficient.
- Temporal changes need a reviewed exact comparison interval, same
  concept, scope, unit, reference date convention, grain, geography and
  vintage, no missing/suppressed endpoints or intermediate periods,
  and no unapproved boundary. Even an index at the base, or a peak
  within observed coverage, is unavailable here.
- A revision difference needs the same observation identity plus
  explicitly matched comparable vintages and an approved cross-vintage
  relationship, which is not implied by overlapping years.
- Age metrics require actual age-specific aggregate observations and
  matched denominator(s), treatment of age unknown, identical geography,
  sex/all-person scope, grain, date and vintage, positive denominator
  and an approved semantic relationship and join. The historical
  diagnostic sex breakdown is not an admitted measure. Median age must
  come from an official measure or a separate reviewed distribution
  method. Births, deaths, rates and life expectancy need distinct
  source-specific verification; no life-table or vital-statistics
  source is admitted by these population-total bundles.
- All real derived outputs need their own metric review and publication
  contract; no new artifacts, charts, forecasts or research claims.

Reason codes in this version: `PERIOD_NOT_ADMITTED`,
`OBSERVATION_NOT_PRESENT`, `REAL_METRIC_PROFILE_NOT_ADMITTED`,
`METRIC_REVIEW_NOT_RECORDED`, `NO_EXPLICIT_COMPARISON_POLICY`,
`RELEASE_COMPARISON_DENIED`, `INSUFFICIENT_OBSERVATIONS`,
`METHODOLOGY_BOUNDARIES_PRESENT`, `COVERAGE_GAPS_PRESENT`,
`NEW_CENSUS_BASE`, `NO_APPROVED_REVISION_ALIGNMENT`,
`AGE_DETAIL_NOT_ADMITTED`,
`NO_APPROVED_SEMANTIC_RELATIONSHIP_OR_JOIN`. A reason is an
availability blocker, not automatic permission if removed. An empty
reason list signifies only the literal or coverage metadata inspection.

## Tests and remaining scope

Invented tests use the original #21 fictional review doubles only in
the fixture harness, demonstrating signed changes, growth, share,
index, exact rounding, zero denominator, gap, incompatible evidence
and absence of comparison review. Additional mock availability tests
ensure even a positive-looking policy cannot authorize a real metric;
singleton rebase, duplicate/missing/suppressed rows, invalid periods,
registry pin and unexpected assets fail closed. The complete existing
engine/comparability and production review suites remain mandatory.

#22 remains open for independently approved real calculations,
age-specific inputs, source-vintage precision/revision semantics,
metric-quality/language evidence and publication. #23 website work is
not part of this change. No new official numeric artifact is committed
or published.
