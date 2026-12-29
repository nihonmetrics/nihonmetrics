# NihonMetrics — Japan, in data.

Independent, concept-stage public statistics workspace. Goal: make official Japanese aggregate data discoverable, reproducible, understandable in English, Japanese, Chinese and Korean. No government affiliation. Current demo uses **synthetic invented values only**; no official dataset is ingested or claimed.

## Start locally
Run `python3 -m unittest discover -s tests`, `python3 -m nihonmetrics.validate`, then `python3 -m http.server 8000 --directory web` and open http://localhost:8000. Python standard library only; no paid service, API token or network access required.

Read [roadmap](docs/ROADMAP.md), [source and license register](docs/SOURCES.md), [semantic layer](docs/SEMANTICS.md), [data ethics](docs/ETHICS.md) and [contribution guide](CONTRIBUTING.md). The published site is separate: https://github.com/nihonmetrics/nihonmetrics.github.io.

Original-code licensing decision pending confirmation; no blanket grant for datasets, branding, or third-party content. Any later code license is separate from each dataset's verified terms.
