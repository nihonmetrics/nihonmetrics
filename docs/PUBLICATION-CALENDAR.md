# ADR 030 — Read-only population publication calendar, v1.0.0

[Issue #30](https://github.com/nihonmetrics/nihonmetrics/issues/30):
first metadata-only increment. No automated source acquisition, numeric
refresh, new rights/semantic review, release, website edit or scheduled
job is enabled. Existing immutable releases and all admission gates
remain unchanged.

## Official evidence and product identity

Primary sources checked 2027-01-02 JST:

- [Statistics Bureau methodology §6](https://www.stat.go.jp/data/jinsui/1.html#6):
  ordinary annual October 1 results are normally published the next
  April. Monthly population estimates have a separate publication
  cadence; their initial estimates ordinarily become final five months
  later. Intercensal corrections follow the final census benchmarks.
- [Results index §I (monthly)](https://www.stat.go.jp/data/jinsui/2.html#1),
  [§II (annual)](https://www.stat.go.jp/data/jinsui/2.html#2) and
  [§III (intercensal)](https://www.stat.go.jp/data/jinsui/2.html#3):
  the products have different definitions and separate listings.
- [December 2026 bulletin p. 5](https://www.stat.go.jp/data/jinsui/pdf/202612.pdf#page=5):
  the late-March 2027 monthly release concerns the final monthly
  October 2026 estimate and provisional monthly March 2027 estimate.
  It is **not** an annual October 1, 2026 release. The same schedule
  gives late-January and late-February monthly windows.
- [December bulletin p. 2](https://www.stat.go.jp/data/jinsui/pdf/202612.pdf#page=2):
  a national monthly intercensal correction covering November 2020
  through September 2025 is announced, using the 2020 and 2025 census
  benchmarks, without a verified date. The [November 2026 monthly
  supplement](https://www.stat.go.jp/data/jinsui/pdf/202510-202605.pdf)
  concerns October 2025–May 2026 and is not that correction.
- [Prior intercensal methodology](https://www.stat.go.jp/data/jinsui/2-6.html)
  specifies national monthly November 2015–September 2020. The index
  lists publication on 2022-02-03. This is a precedent, not a predictor
  of the new correction's timing.

| Stable monitor ID | Frequency and expected check window | Last observed source metadata on Jan 2 (not a data download) |
| --- | --- | --- |
| `national-annual-oct1` | Annual; **April 2027**, normal month only, exact day unknown, for 2026-10-01 | [2024 ordinary annual](https://www.stat.go.jp/data/jinsui/2024np/index.html), 2025-04-14; [national Table 1 ID 000040268910](https://www.e-stat.go.jp/en/stat-search/files?stat_infid=000040268910), 14:00 JST |
| `national-census-base` | Irregular; no known next date | [2025 Census-base index](https://www.e-stat.go.jp/stat-search/files?layout=datalist&lid=000001495006&page=1), 2026-11-20; [national Table 1 ID 000040526742](https://www.e-stat.go.jp/en/stat-search/files?stat_infid=000040526742), 14:00 JST. Rounded Census benchmark, not ordinary annual estimate |
| `national-monthly-provisional` | Monthly, specified late-month windows Jan–Mar 2027 | December 2026 provisional, 2026-12-21 |
| `national-monthly-final` | Monthly, specified late-month windows Jan–Mar 2027 | July 2026 final, 2026-12-21 |
| `national-intercensal-monthly` | Irregular; announced Nov 2020–Sep 2025, exact date unknown | Prior 2015–2020 Census correction, 2022-02-03 |

Calendar planning uses days 21 through month end as a **local polling
convention** for the stated late-month windows, not an official date or
a deadline promise. All expected windows carry null confirmed date.
The state never infers observed editions from an expected window. A
check after the window with no exact observed target produces an overdue
*unconfirmed* notice. After the named windows are exhausted, fall back
to weekly checking; revise the versioned calendar from official evidence
before predicting more windows. The unknown revision stays separate and
pending; even a later new monthly publication is not proof of correction.
A calendar cannot validate a population change or any cross-base metric.

The registry pins the four current public releases to their existing
dataset/version, registry and manifest SHA-256, immutable URL and actual
GitHub publication timestamp (JST). The ordinary annual monitor binds
`population-totals-v1`, the Census-base monitor binds
`population-censusbase-2025-v1`. Historical April-2025 and pre-Census
releases remain archived immutable editions in the registry, with no
assumed periodic refresh. Monthly and intercensal monitors have **no**
admitted NihonMetrics release. A metadata observation never changes
any of these pins or authorizes joining editions.

## Rights and evidence boundary

Read ordinary public catalog metadata only. The
[Statistics Bureau's terms](https://www.stat.go.jp/info/riyou.html)
follow PDL 1.0 (site adoption 2025-03-07); [e-Stat's portal terms](https://www.e-stat.go.jp/en/terms-of-use)
follow Government Standard Terms 2.0 (2016-01-29). Both distinguish
numeric/simple data from protected content, require appropriate citation
and processing disclosure, and exclude third-party and separately
regulated material. API/GIS have separate rules; do not register an
API key, use the API, or follow a data download link in this pilot.
The December bulletin supplies its own source citation guidance (p. 6).
Source: Statistics Bureau of Japan, Population Estimates, exact URLs
above, checked Jan 2, 2027 JST; metadata normalized by NihonMetrics.
No government affiliation or endorsement.

Version 1 pins a factual terms projection **and** SHA-256 values of
the rendered terms sections checked via the supported web retrieval
surface. Fingerprint profile:
`rendered-section-whitespace-normalized-v1`. Select only the relevant
rendered section (not page navigation); remove renderer line prefixes
before passing text to the API; strip renderer link ordinal markers
but retain visible link text; collapse whitespace to a single space,
trim and SHA-256 the UTF-8 string. The source index uses the same profile
for its entire separate §I, §II and §III listings; the official entry
URL, exact Table 1 catalog ID where relevant, reference date/range,
explicit census base, publication date/time if stated and normalized
listing metadata form a separate canonical JSON fingerprint. Unknown
base/identity and missing table catalog ID fail closed; date alone is
insufficient. A plain metadata record and a rendered section digest
are different evidence. Current terms/section fingerprints are in
`calendar()`, not made-up hashes of original HTTP bytes.

For reproducibility the rendered retrieval on Jan 2 included Bureau
terms beginning at "利用規約" through the separate-rules appendix
(rendered lines 87–156), e-Stat from "Terms of Use" through the GIS
notes (282–330), and three index sections (I: 102–123, II: 124–170,
III: 171–178). These are inspection locators, not permanent line
numbers; use heading boundaries on future reads. Do not add copied
terms, table values, PDFs or workbook bytes to the repository. Use
`fingerprint SECTION.txt` on a separately obtained plaintext section.
This deliberately detects changed rendered clauses, not every possible
change in hidden links, source bytes or third-party notices. An
unavailable/changed terms projection or digest blocks the check.
Even matching evidence is **not** a rights decision or proof of
unchanged legal conditions. The exact rights and table-specific
checks in [RIGHTS.md](RIGHTS.md), mapping/semantic, A/B/C/D, comparison,
quality and publication gates remain mandatory. Neither a successful
metadata check nor any caller input can grant permission.

## Offline CLI and state contract

The normative Python API is `nihonmetrics.publication_calendar`.
Canonical JSON bytes with a final LF use the existing federation
serializer. The calendar digest pins a state to this exact version.
A new calendar version, targets, policy or source adapter require
an explicit state migration and review (not an implicit latest alias).

```bash
python -m nihonmetrics.publication_calendar calendar
python -m nihonmetrics.publication_calendar fingerprint SECTION.txt
python -m nihonmetrics.publication_calendar init national-annual-oct1 > state.json
python -m nihonmetrics.publication_calendar plan state.json --at 2027-01-02T21:00:00+09:00
# check.json is a separately observed metadata envelope, not a download.
python -m nihonmetrics.publication_calendar apply state.json check.json > result.json
python -m unittest tests.test_publication_calendar
```

- `calendar()` returns immutable product policy pins, expected windows
  and existing release bindings. `initial(product)` uses inspected
  baseline metadata but leaves last checked/success timestamps null.
- `plan(state, at)` reports due/not due, windows, unknown notice,
  timestamps, the current unmodified release pins, last metadata/section
  fingerprints and an eligible cache validator. It performs no I/O.
- `envelope(product, at, record, outcome=..., terms=..., etag=...,
  section_sha256=...)` constructs a check. For `ok`, record is the exact
  observed metadata fields documented by `metadata()` (including
  Table 1 catalog ID for annual/Census products, date and time separately),
  with a freshly read terms projection and rendered section digest.
  Do not fabricate data, a revision, ETag, or last-modified time.
  Evidence must come from a separately permitted official read and
  verified section/product identity. Do not configure arbitrary URL
  fetching via this input. A transport can report `network_error`,
  `unavailable`, `removed`, `identity_unverified` or
  `terms_unavailable` with no record or section fingerprint.
- `apply(state, check)` returns a new private state and status, bounded
  alert list and explicit `acquisition: false`, `publication: false`.
  It never writes files or changes immutable release bindings. Caller
  persists only the returned `result.state` atomically after validation.
  A blocked status is a valid monitor result, not a successful source
  check; CLI syntax/contract errors return nonzero with no JSON.
  Timestamp is caller-observed JST seconds with explicit +09:00, never
  guessed from the publication schedule. Older/conflicting checks are
  rejected; an exact replay yields the same state and no duplicate alert.
- Identical metadata and section => unchanged. New reference => metadata
  candidate; same reference changes => revision or moved/renamed
  candidate; changed section with stable current listing => catalog
  change candidate. Known older/replayed section or product rows and
  regressed/removed latest entries block without rolling back last seen.
  Earlier entries within the section may change without a new dataset;
  no source-byte revision claim from metadata. Candidate events and
  overdue/blocker alerts use repeatable IDs; replay suppresses duplicates.
- Conditional cache design: `ok` may supply a real ETag from exactly
  the pinned catalog read. `not_modified` needs a prior successful
  matched ETag, no record/section body and freshly verified terms.
  Never accept an unsolicited 304. No HTTP validators are available
  from the current rendered pilot, so its ETag is null. No implied 304.
- The next poll is daily within a specified pending window, otherwise
  weekly, capped at the window's start. Blockers back off 1, 2, 4, 8,
  16, then 24 hours maximum, preserving successful evidence and clearing
  stale cache validators. Early checks are no-ops. Only alert on new
  candidate/blocker/overdue evidence. History and alert bounds fail
  closed rather than evict evidence. Source and release publication
  dates remain distinct from local check time.

## Live read-only pilot and remaining operations

On Jan 2, 2027 the official index, methodology, bulletin, both exact
catalogs and terms were read through the supported web metadata
surface. Independent normalized observations were fed through the
actual local CLI in a private directory. All five products matched
their pinned baseline with `unchanged`; the unknown correction still
pending; no annual October 2026 edition observed. Five repeated
invocations reproduced identical bytes and exact state replays produced
no alerts. The five rendered section digests also reproduced through
the Python fingerprint API. GitHub read-only release metadata confirmed
all four public releases immutable and manifest digests unchanged.
No source data files were acquired. This is a **manual live metadata
pilot**, not an origin HTTP/ETag or automatic scheduler test.

Synthetic tests use invented future catalog metadata, no population
values, gates or human approval doubles. They exercise frequency and
unknown schedules, exact JST, cache/backoff, no-op/replay, duplicates,
new/revised/renamed/regressed/removed listings, section and terms
changes, explicit scope and product, Table 1 identity, missing evidence
and the late-March monthly-versus-annual/census-rebase distinction.
Existing core validators and CI remain unchanged.

Follow-on design (not activated): a narrowly permissioned, no-secret
read-only runner may read only the pinned public HTML metadata/terms
using ordinary supported access, validate authority/HTTPS, limits
and redirect policy, extract complete named sections and exact table
catalog identity, and return these envelopes. Honor service terms,
robots/access restrictions, actual conditional headers, response size,
timeout and Retry-After; stop on rate limits/denials instead of evading.
Never request workbook assets, APIs, other hosts or gated data. Serialize
one check per product with a concurrency lock and atomic validated
state, retain versioned prior metadata and deduplication history.
Use the plan to avoid needless requests; no scheduled write/PR
permissions or unreviewed publication. A future reviewed no-cost CI
workflow can use only non-sensitive vetted metadata state, avoid
publishing raw scraped content, and notify maintainers for scoped review
rather than releasing. Test transport and cache against permitted actual
responses before enabling. Metadata detection does not detect a
silent workbook change if its catalog metadata is unchanged.

#30 stays open for reviewed live transport, scheduled persistence and
notification, expanded products, exact source acquisition/review,
deterministic revised release artifacts/parity, protected publication
and website refresh/rollback tests. Rollback is a later protected
pointer change to a prior verified immutable release, never tag
mutation. No other repository or task is changed in this increment.
