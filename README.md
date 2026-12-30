# NihonMetrics — Japan, in data.

Independent, concept-stage public statistics workspace. Goal: make official Japanese aggregate data discoverable, reproducible, understandable in English, Japanese, Chinese and Korean. No government affiliation. Current demo uses **synthetic invented values only**; no official dataset is ingested or claimed.

## Start locally
Install the pinned test dependency with `python3 -m pip install -r requirements.txt` on Python 3.12. Run `python3 -m unittest discover -s tests`, `python3 -m nihonmetrics.validate`, then `python3 -m http.server 8000 --directory web` and open http://localhost:8000. The original demo uses the standard library; the federation tests use pinned PyArrow; no paid service, API token or network access required.

Read [roadmap](docs/ROADMAP.md), [source and license register](docs/SOURCES.md), [semantic layer](docs/SEMANTICS.md), [data ethics](docs/ETHICS.md) and [contribution guide](CONTRIBUTING.md). The published site is separate: https://github.com/nihonmetrics/nihonmetrics.github.io.

Original project software is licensed under [Apache License 2.0](LICENSE). Data, third-party content and branding are excluded from this blanket software grant; each official dataset's terms and attribution must be reviewed and recorded separately.

## Source rights

See [NOTICE](NOTICE) and the [review checklist and official terms](docs/RIGHTS.md).
Run `python3 -m nihonmetrics.validate --rights request.json` for a rights preflight.
All real requests currently fail closed. The default command validates only the
pinned demo. Neither command publishes data.

## Federated releases

[ADR 007 and manifest contract](docs/FEDERATION.md) describes the synthetic-only registry. Run `python3 -m tests.federation_fixture` to verify three pinned releases, including the compressed artifact encodings. No network acquisition or publication.

## Shared semantic registry

[ADR 009](docs/SEMANTIC-REGISTRY.md) defines v2 metadata and exact bindings
to existing immutable releases. Run `python3 -m nihonmetrics.validate --semantic fixtures/semantic/registry-v2.json`
for metadata validation and `python3 -m tests.semantic_fixture` for the
synthetic end-to-end bound release verifier. Official publication is disabled.

Population/aging metadata: [four source candidates and research gate](docs/POPULATION-SOURCES.md) (no official data acquired or approved).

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
reviewable catalog/terms evidence, not an approval. No official adapter,
rights approval, acquisition, or publication is enabled.
