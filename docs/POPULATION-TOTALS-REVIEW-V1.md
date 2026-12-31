# #16 — 2021–2024 national total: exact staging decisions

**Owner-attested rights and staging plan only. Not a public release,
publication authorization under the validator, or translation verification.**

The [assistant-transcribed review receipt on #16](https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8267865131)
records Amir Hossein Alikhah Mishamandani (repository owner)'s actual response
“Reviewed and approve A and B” on 2027-01-01 08:16:24 JST
(2026-12-31T23:16:24Z). The specific question required actual personal review
of (A) the four named facts' attributed reuse/adaptation under the applicable
terms and exception evidence, and (B) the exact four-observation mapping,
meaning, precision, source vintage and quality evidence. This is one named
human, two distinct decisions on the automated preparation, not a claim of
two independent reviewers, legal credentials, translation review, or a
GitHub PR approval. The public receipt was transcribed by the assistant
on the owner's behalf; no private conversation identifiers are here.

The contract date is the actual UTC review date 2026-12-31. Both decisions
expire at 2027-03-31 00:00 UTC (90-day conservative administrative validity;
the owner did not specify an expiration). Recheck current terms before
release; revoke on change or uncertainty. The exact reviewed metadata is
retained privately. Public records include metadata pins and scope only,
not source workbooks or population values.

## A. Source rights and compatibility

[Portal terms, §1](https://www.e-stat.go.jp/en/terms-of-use), GJSTU v2.0
(2016-01-29), and [Statistics Bureau policy](https://www.stat.go.jp/info/riyou.html),
PDL 1.0 (2025-03-07), distinguish factual numeric data and simple tables
from protected content. For the restricted numeric facts, observed
source-specific inspection found no applicable third-party notice or
protected material in the selected cells. No general clearance of source
workbooks or other content. Terms also require appropriate attribution and
processing disclosure, with other protected content, third-party rights,
and specific exclusions (logos/API/GIS) checked separately. No API route
or API credit here. No Apache-2.0 data relicensing.

The actual owner decision covers redistribution/adaptation of those
factual cells and compatibility of their combination; source attribution
and NihonMetrics processing disclosure are mandatory. Scope is exactly
ordinary Excel fileKind=0, Table 1, 第１表!K10 (national, all-age,
both-sex total population at October 1, published integral thousand
persons), scaled by exactly 1000 with original resolution retained.
File-specific scope strings, full citations and terms hashes are
in the [protected record module](../nihonmetrics/population_total_reviews.py).
Nothing else is cleared: no raw redistribution, footnotes, logos,
protected expressions, sex/age/nationality subgroups, API/GIS, microdata,
historical or 2025 sources, or external source approvals.

| Exact catalogue file | Edition date | Rights scope SHA-256 |
|---|---|---|
| [000032191042](https://www.e-stat.go.jp/stat-search/files?stat_infid=000032191042) | 2022-04-15 | `a19c5f2893d0938059bf924ac42d46dbc8ca5c1b79b110ccfbcd4cedbd3f5136` |
| [000040045487](https://www.e-stat.go.jp/stat-search/files?stat_infid=000040045487) | 2023-04-12 | `69e10ec6e9a38260d2b0aaf658be6b061e8f3fbcd8da90a41fc0f545a8b38967` |
| [000040166025](https://www.e-stat.go.jp/stat-search/files?stat_infid=000040166025) | 2024-04-12 | `c53f85fa10c584e857f3591433402264788143c7beb0b2d935deac6c525a228a` |
| [000040268910](https://www.e-stat.go.jp/stat-search/files?stat_infid=000040268910) | 2025-04-14 | `c2ed90426eeb99b316b45d29cbddff10c948a363b0e0b537648bfd5fddf96a23` |

Original access timestamps, snapshot byte hashes, source/edition IDs, coverage,
citation, mapping interpretation and exact term evidence are part of each
complete scope. Terms snapshots are hashed browser text observations, not
raw page HTML; e-Stat SHA-256
`1c2398fe2ca621e1354ea374fefd7120ffaa312ccf804f0d5d245023f430e337`,
Bureau SHA-256
`603a2e0e74acfffd0e0b7587f8179069be15e384af19386fb7e4d4b4c3fee83b`.
Current terms and catalogue pages rechecked on Jan 1 JST, no contradictory
clause observed; not a new HTML-byte hash. Rose independently reviewed the
dossier, those primary terms/catalogues, and the Bureau PDF, but did not
independently reopen original workbooks. Automated local replay rehashed
each retained source/terms/adapter pin and verified both outputs. No new
acquisition or uploads.

## B. Exact meaning and quality staging decision

Dataset `demographics.estimates.total`, data and semantic version 1.
Annual point-in-time count, not an annual sum/mean, denominator absent;
canonical candidate national code JP is not an invented workbook-source
code. Only four years 2021–2024, four distinct source editions, no
within-cohort gaps, duplicates, overlaps or joins. Preserve original
reference and revision; no 2021 provisional estimate, 2025 census rebase
or archive selection, and no extrapolation. Each official total matched
the separate [Bureau 2024 PDF, Table 2 printed page 2](https://www.stat.go.jp/data/jinsui/2024np/pdf/2024gaiyou.pdf#page=2)
exactly; the independent PDF text/visual check is not a claim of a new PDF
byte hash. The agency total, not a sum of sex subgroups, is preserved.
Published rounding precision is still thousand persons.

| Object | Exact SHA-256 |
|---|---|
| Private reviewed dossier | `dcfb59552d3dba5cb88591e9a7ab70bfccb32531cc2e6928c295d66658996a13` |
| Metadata checkpoint | `ef6460bf34a3ce4b479a4e059ee844dc7f4f84771c3aeca27eb936dc05553095` |
| v2.0.0 candidate manifest | `c6e2374e564288373e572028bbdc1a4bd443805802640f6396d376be05eba8fe` |
| v2.2.0 semantic entry | `3cf9146e88c3b0dec66ad3de7462ecf7056b9b37595ee8dac7b43c9915ce0c5e` |
| CSV.gz private staging (4 rows, 2373 bytes) | `4c7985a88c1f00e0679e8cb5245a122f080e9c8d600e6cedf660a72f1f1e8389` |
| Parquet ZSTD private staging (4 rows, 18784 bytes) | `52b990fd48981e7e34b5b64d0f67f9de606d9fee8ee8752199937a8786eeda52` |

Both actual decisions bind the exact immutable scopes and plan through
the existing `rights.REVIEWS` and `multisource.PLAN_REVIEWS` inventories.
No validation condition is relaxed; a different source, coverage, mapping,
vintage, terms, release or semantic hash remains denied. The earlier
33-row draft is **not** this reviewed version: the five-source rights
inventory and different plan cannot pass.

## Replay and boundary

From the reviewed core, use pinned requirements (Python 3.12):

```sh
python -m unittest tests.test_population_total_reviews
# Private authorized bundle only; no source bytes in public Git or CI:
python -m nihonmetrics.validate --multisource /private/exact-bundle demographics.estimates.total 1
```

The latter command must validate the exact plan, source/mapping/term hashes,
normalized records and both artifacts. It must report **Publication
disabled**. There is no reviewer override or date bypass for real validation.
CI uses public metadata-only tests for these actual decisions, plus the
existing fictional replay tests. The actual private bundle is replayed
locally against verified merged main. Metadata-only historical staging
CLI continues to reject the wider plan, even after this specific decision;
it does not create new review records.

EN/JA/ZH/KO semantic definitions and labels remain machine draft
`needs_review`, including Japanese canonical wording. Neither A nor B
asserts any translation reviewer, chart approval, separate public
release-quality decision or authorized joins. Even successful private v2
validation returns `publication=False`; release integrity, public manifest
and chart/download consumption are separate future gates (#13/#12).
The 2021–2024 standalone cohort is deliberately smaller than #16's
full historical acceptance; keep issue #16 open and later inventory the
held scopes separately. No public release, raw or derived population
data, new repository, paid service, or site change in this PR.
