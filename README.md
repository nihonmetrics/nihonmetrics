# NihonMetrics — Japan, in data.

Independent, concept-stage public statistics workspace. Goal: make official Japanese aggregate data discoverable, reproducible, understandable in English, Japanese, Chinese and Korean. No government affiliation. Current demo uses **synthetic invented values only**; no official dataset is publicly released or claimed available. A separate private four-row staging plan is reviewed; see below.

## Start locally
Install the pinned test dependency with `python3 -m pip install -r requirements.txt` on Python 3.12. Run `python3 -m unittest discover -s tests`, `python3 -m nihonmetrics.validate`, then `python3 -m http.server 8000 --directory web` and open http://localhost:8000. The original demo uses the standard library; the federation tests use pinned PyArrow; no paid service, API token or network access required.

Read [roadmap](docs/ROADMAP.md), [source and license register](docs/SOURCES.md), [semantic layer](docs/SEMANTICS.md), [data ethics](docs/ETHICS.md) and [contribution guide](CONTRIBUTING.md). The published site is separate: https://github.com/nihonmetrics/nihonmetrics.github.io.

Original project software is licensed under [Apache License 2.0](LICENSE). Data, third-party content and branding are excluded from this blanket software grant; each official dataset's terms and attribution must be reviewed and recorded separately.

## Source rights

See [NOTICE](NOTICE) and the [review checklist and official terms](docs/RIGHTS.md).
Run `python3 -m nihonmetrics.validate --rights request.json` for a rights preflight.
Only the exact reviewed four-source scope can pass rights preflight; all other
real scopes fail closed. The default command validates only the
pinned demo. Neither command publishes data.

## Federated releases

[ADR 007 and manifest contract](docs/FEDERATION.md) describes the synthetic-only registry. Run `python3 -m tests.federation_fixture` to verify three pinned releases, including the compressed artifact encodings. No network acquisition or publication.

## Shared semantic registry

[ADR 009](docs/SEMANTIC-REGISTRY.md) defines v2 metadata and exact bindings
to existing immutable releases. Run `python3 -m nihonmetrics.validate --semantic fixtures/semantic/registry-v2.json`
for metadata validation and `python3 -m tests.semantic_fixture` for the
synthetic end-to-end bound release verifier. Official publication is disabled.

Population/aging metadata: [four source candidates and research gate](docs/POPULATION-SOURCES.md) (discovery records, not release approvals).

## Observation normalization

[ADR 008](docs/OBSERVATIONS.md) defines synthetic-only deterministic staging,
exact typed values, original identifiers, explicit period/series inventory,
lineage, revision and compressed round trips. Run
`python3 -m tests.observations_fixture` for three independent staging
batches and three exact #7 release bindings. No acquisition or publication.

## Comparability

[ADR 011](docs/COMPARABILITY.md) defines the default-deny, synthetic-only
exact observation-pair API. Run `python3 -m tests.comparability_fixture`
for verified temporal and cross-domain mock pairs, including a true zero.
No official joins, computed statistics or publication are authorized.

## Multi-source release staging (#16)

[ADR 016-A](docs/MULTISOURCE.md) adds a separate versioned, exact-reviewed
offline multi-source staging contract. Run `python3 -m tests.multisource_fixture`
for fictional replay and compressed round trips. The [Population Estimates
rights dossier](docs/POPULATION-ESTIMATES-RIGHTS-DOSSIER.md) is separately
reviewable catalog/terms evidence, not blanket approval. The [exact four-source
2021–2024 owner review](docs/POPULATION-TOTALS-REVIEW-V1.md) authorizes only
its facts-only private staging plan. The [separate C/EN/JA receipt](docs/POPULATION-PUBLIC-REVIEW-V1.md)
records the exact reviewed display and public quality scope; actual release
publication is a separate protected demographics step.

- [Public aggregate release admission (initial small profile)](docs/PUBLIC-AGGREGATE.md) — independent quality/language review and exact chart/table/download parity; no publication by preparation.

## Derived metrics

[ADR 021](docs/DERIVED-METRICS.md) defines versioned declarative derived metrics
with exact immutable bound sources, rational arithmetic, and unchanged #11
review requirements. Run `python -m nihonmetrics.metrics validate fixtures/metrics/registry.json`
and `python -m tests.metrics_fixture` for the synthetic-only reference. No
official derived comparisons or publication are enabled.

## Publication watch (#30)

[ADR 030](docs/PUBLICATION-CALENDAR.md) describes the read-only calendar;
[ADR 030-B](docs/PUBLICATION-TRANSPORT.md) adds local atomic watch state,
a notification outbox and real synthetic loopback HTTP tests. Default
dry-run; official origin transport and scheduling remain disabled.
