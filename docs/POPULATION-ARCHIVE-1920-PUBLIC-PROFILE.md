# Early Table 1 archive: exact A/B and separate public candidate

Refs #16 and #33. This is **not publication approval or a release**.
The actual A/B owner decision is an [assistant-transcribed scoped receipt](https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8295378847)
(2027-01-02 00:37:58.826690 UTC). It approves private staging only:
selected factual cells D11:D62 and attribution, exact mapping/precision/dates,
five geography partitions, historical corrections, six Yearbook scope
differences and missing sex attributes. It does not certify legal credentials,
independent peer review, release quality, language review or comparisons.
Administrative expiry is 2027-03-31 UTC (exclusive, as enforced by current gates).

## Immutable identity and evidence

- Dataset `demographics.estimates.archive1920`, version `1`.
- [Official e-Stat file 000000090261](https://www.e-stat.go.jp/en/stat-search/files?stat_infid=000000090261),
  historic Table 1 (catalog edition 2007-12-18); [e-Stat terms](https://www.e-stat.go.jp/en/terms-of-use)
  and [Bureau terms](https://www.stat.go.jp/info/riyou.html).
  See [staging record](POPULATION-ARCHIVE-1920-STAGING.md) for pinned
  source bytes, terms evidence, source footnotes and corroboration.
- Exact approved private source ZIP `8e40871f2b25ec21b9ca89e7c32f8496d19ca77aeff4e3fe08726b41e8aeff56`.
  Staging manifest `fadc0faae6280eaa7d9bc2b61273fc69faab19d4a02264f5baf288cfbf400376`;
  semantic `ad048693dabc69a6118fd6a11e2a350f202cbac1388d0e455e1fdc7155dcc46d`;
  mapping `a1d58ae4b913972aaa8308b262d18cb8ea7ead1cb24af7a90aa281823f539401`;
  scope `9a54edf5cb775216c5e8cda5be38fc2045f61acc01c9df9dc31400855ce18839`.
  No staging bytes were revised or admission rules relaxed.
- New contract `public-archive1920-aggregate-1.0.0`; proposed tag
  `population-archive-1920-v1` in the existing demographics repo.
  Not currently published. An exact immutable asset base URI is part of this
  narrowly scoped profile. The ordinary national and corrected 2000–2024
  historical profiles remain separate and unmodified.
- Preserve the 52 totals at published precision of 1,000 persons. No
  interpolation, exact-person claim, modern JP harmonization, sex breakouts,
  2000 overlap or Yearbook rows added. All 52 periods observed; the 208
  nonapplicable scope/period combinations are not missing observations.
  See the source-specific methodology and limitations in the staging record.

## Profile and artifact contract

The selected-fact projection adds seven typed text fields to the existing
18-field selected-fact schema:

| Field | Meaning |
|---|---|
| original_era_label | Exact source A-cell label, including whitespace/width; year ID comes from source B. |
| source_marker | Source C-cell marker 1), 2), 3), 4), or none (marker absent). |
| observation_type | Census benchmark (9), corrected census benchmark (1940), corrected survey (1945), extraordinary census (1947), estimate (40). |
| methodology_boundary | Boundary at each of the 28 explicitly documented breaks; none otherwise. |
| segment_id | Display partition split at the preceding declared boundary, not comparability evidence. |
| sex_detail_status | not_estimated in 1941–46, otherwise not_contributed (neither is zero). |
| corroboration_status | same_published_thousand (46), different_geographic_scope (6; 1950/55/60/65/70/71). The Yearbook is corroboration only. |

Reference date is October 1 except 1945 November 1; identifiers are
source-region partitions, not geospatial polygons. All five partitions and
all 28 boundary records remain in the manifest. Explicit default-deny
comparison policy forbids automatic, cross-boundary, cross-series and
cross-edition comparisons and joins. Even within a display segment no
metric/comparability permission is granted by this profile. Charting later
must use points or visually separate segments and disclose the boundary/date
changes, not join across them. No site changes are included here.

`prepare` uses the existing real v2 local staging verifier to replay the pinned
workbook, terms, mapping and compressed staging assets under current A/B.
The exact stage, semantic, rights and mapping pins must all match. Its
selected-fact verifier reconstructs every normalized staging record (including
source locator, original era/year, scope, exact value, vintage identity and
provenance) and reproduces both exact staging artifact byte hashes before
creating canonical JSON, deterministic CSV.gz and Zstd Parquet. The release
manifest binds the original source/terms hashes and attribution, staging review
digests, display targets, partitions, boundary metadata, policies, format,
size, number of rows, and SHA-256 of each fact artifact. The verifier checks
all three representations against the same source facts and exact stage.
Public readers need not retrieve the raw workbook or terms snapshots.
No raw source material, Yearbook facts, or official observation values are
committed to core.

## Actual entry points

The original draft builder in the staging record intentionally expects
pre-approval denials; do not replace the reviewed package or try to regenerate
its pre-approval audit after A/B. Use the retained exact local bundle:

```sh
umask 077
python -m nihonmetrics.validate --multisource /private/staging demographics.estimates.archive1920 1
python -m nihonmetrics.archive1920_publication prepare /private/staging \
  demographics.estimates.archive1920 1 \
  https://github.com/nihonmetrics/demographics/releases/download/population-archive-1920-v1/ \
  /private/new-candidate-directory
python -m nihonmetrics.archive1920_publication inspect-private /private/new-candidate-directory demographics.estimates.archive1920 1
python -m nihonmetrics.archive1920_publication verify /private/new-candidate-directory demographics.estimates.archive1920 1
python -m unittest tests.test_archive1920_publication
```

Prepare/inspect are explicitly private operations, not admission.
Verify must fail before reading fact artifacts until separate exact C and
all twelve D records exist in trusted core inventories. C must be bound to
the exact new manifest/semantic/staging pins (and hence artifact hashes),
after A/B, with expiry within A/B. Language targets are six EN and six JA
exact payloads, not verified labels until the genuine matching D reviews
are recorded and validated. The language policy requires honest English
fallback with notice for ZH/KO; their draft translations remain untouched.
No reviewed language is inferred from staging or another edition.

The proposed release directory must contain exactly manifest + three fact
assets. No raw sources, private dossier, or terms snapshots. A later,
separately scoped protected domain PR and immutable release/readback CI is
required, then separate website integration. Until actual public admission,
do not publish or substitute these facts. Existing public editions are
unchanged. 1972–1999, 2025 and other historical years remain independent
review scopes; #16 and #33 remain open.
