# Decision 003 · Review the exact release and every source

[Issue #3](https://github.com/nihonmetrics/nihonmetrics/issues/3) · 2026-12-29

**Zero datasets approved for public release.** All [12 discovery candidates](SOURCES.md)
remain subject to dataset-specific gates. One [exact four-source private staging
rights decision](POPULATION-TOTALS-REVIEW-V1.md) is recorded; it is not a release grant.
The Apache-2.0 text in LICENSE applies to original software only. README,
CONTRIBUTING and [NOTICE](../NOTICE) exclude data, branding and third-party
content. Retain upstream notices, mark modified files and distribute the
license with software. Do not reuse logos as evidence of endorsement.

## Official terms checked 2026-12-29

These Japanese primary pages establish starting conditions. Dates below are
stated adoption dates where available. For undated pages use a dated snapshot
and digest at review, never substitute the access date for a revision.

| Authority and version | Review and display requirements |
| --- | --- |
| [Digital Agency PDL 1.0](https://www.digital.go.jp/resources/open_data/public_data_license_v1.0), 2024-07-05, §§1.1–1.7 | Where adopted, reuse and adaptation are permitted subject to conditions. Cite the source, follow site examples, identify edits and editor separately. Check third-party rights, statutes and separate rules. Preserve earlier terms where applicable. |
| [Statistics Bureau](https://www.stat.go.jp/info/riyou.html), PDL 1.0, 2025-03-07 | Cite survey, bureau, URL and access date. Label processing. Check the appendix, including third-party material requiring prior inquiry. |
| [MHLW](https://www.mhlw.go.jp/chosakuken/index.html), PDL 1.0 default, local date unconfirmed | Cite ministry, survey and URL, record use date. Disclose edits separately. Check individual rights notices, symbols and linked exceptions appendix. |
| [MOF](https://www.mof.go.jp/about_mof/notice/index.html), PDL 1.0 default, local date unconfirmed | Credit ministry and exact page, identify modifications. Check specific notices and Survey Act restrictions on GSI maps, which may require permission. |
| [e-Stat portal](https://www.e-stat.go.jp/terms-of-use), Government Standard Terms 2.0 basis, 2016-01-29 | Cite e-Stat and underlying survey/provider, distinguish processing and check appendix and third parties. Its treatment of numbers and simple tables does not clear accompanying text, images or APIs. |
| [e-Stat API](https://www.e-stat.go.jp/api/terms-of-use), art. 7, revision date unconfirmed | Recheck registration and service rules. Display the [prescribed credit](https://www.e-stat.go.jp/api/api-info/credit/) visibly, including API use and lack of government guarantee. Capture its exact text. |
| [Statistics Dashboard](https://dashboard.e-stat.go.jp/static/terms), PDL 1.0 default, local date unconfirmed | Credit the Dashboard and URL. Name the processor and changes. Its own §1.1(3) API notice differs from the portal notice. Preserve it verbatim when applicable. |

## Review procedure

1. Before acquisition, verify public official aggregates, permitted access and
   terms for the exact table, edition, fields and historical periods. Exclude
   private, employer, identifiable and microdata. Stop on uncertainty.
2. Preserve immutable source and terms manifests, original Japanese fields,
   table/series ID, release date, UTC retrieval, source revision, hashes,
   terms version, local exceptions and required permissions. Keep evidence
   for every applicable layer including API credit. Hash the complete terms
   evidence bundle. Do not redistribute raw copies without rights.
3. Record full citation (publisher, title, ID, revision, URL, use date, terms
   and link), exact credits and separate transformation disclosure naming
   NihonMetrics. Check display on charts, citations and downloads. Never
   imply government authorship of adaptations or endorsement.
4. A human reviewer must document evidence, exception resolution, permission
   to adapt and redistribute, and compatibility of the **combined** release.
   Reject conflicting conditions. Require a protected core PR for decisions.
   Recheck live terms before release. Revoke on change or doubt, retain
   history in Git, and stop serving affected releases pending review.

## Executable boundary

See [mock records](../tests/test_rights.py) and [field sets](../nihonmetrics/rights.py).
Pass a UTF-8 JSON object with `dataset_id`, immutable `version` and nonempty
`sources` keyed by stable contribution ID. Use one entry per input revision
and rights regime. Each has exactly the SCOPE fields. Use ISO dates, UTC
retrieval YYYY-MM-DDThh:mm:ssZ, lowercase SHA-256, explicit coverage and gaps
(use “none” only after checking), and either download with null api_credit
or api with the exact visible credit. Supported policy identifiers are
PDL-1.0 and e-Stat-GJSTU-2.0. Other regimes require separate review and code.

The core REVIEWS mapping contains only protected, explicitly reviewed scopes;
the first four-source private decision is documented above. Only tests inject
mock decisions. Each (dataset ID, version) must match the complete reviewed set
and each scope exactly. Approval expires at the start of the expiry date UTC,
at most 365 days after review (project policy). A changed citation, period,
snapshot, route or terms bundle needs a new decision. No caller approval
flags. Offline equality cannot authenticate a reviewer, discover policy
changes or verify external bytes. Rights success alone never authorizes
ingestion or publication. CI runs the tests and pinned synthetic demo only.
Changes to demo bytes require review and updated pins.

## Handoff to #7

Derive the inventory from the actual domain release. Cover every available
historical year at original grain, with earliest/latest periods, explicit
gaps, suppression, breaks and revisions. Never silently truncate an archive
to avoid unresolved rights. Preserve immutable raw manifests and reproducible
transform versions. Bind stable dataset, indicator and field IDs to versioned
EN/JA/ZH/KO definitions and translation reviews. Partition when useful and
checksum each compressed Parquet and CSV.gz artifact. Verify bytes, quality,
coverage and semantics independently before release. The unified site must
pin the same portable manifest version for charts and downloads. Manifest
schema, relocation tests and domain planning remain with #7.
