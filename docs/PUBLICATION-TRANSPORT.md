# ADR 030-B — Local metadata transport and durable watch, v1

Refs [#30](https://github.com/nihonmetrics/nihonmetrics/issues/30) and
[ADR 030](PUBLICATION-CALENDAR.md). This is a **synthetic transport pilot**,
not an enabled official watcher. No acquisition, data/rights review, release,
website update, external notification or recurring workflow.

## Access decision (2027-01-02 JST)

The official rendered [Statistics Bureau terms](https://www.stat.go.jp/info/riyou.html)
(PDL 1.0, adoption stated 2025-03-07), [e-Stat terms](https://www.e-stat.go.jp/en/terms-of-use)
(GJSTU 2.0, 2016-01-29) and [results index](https://www.stat.go.jp/data/jinsui/2.html)
were rechecked via the supported web reading surface. Source attribution,
processing disclosure, third-party exceptions and separate rules still matter;
API/GIS access is excluded. These checks were not origin requests made by
the local runner, nor a new data-rights approval.

Both exact [Bureau robots policy](https://www.stat.go.jp/robots.txt) and
[e-Stat robots policy](https://www.e-stat.go.jp/robots.txt) returned
"URL ... is not accessible via this tool" in that surface. This is **not**
an origin HTTP status, permission, or proof of robots rules. Neither
official hostname is available on the approved local execution network.
No alternate route, proxy, credential or download was attempted.
PR51 hashes refer to rendered sections, not origin bytes. A reviewed
origin-specific parser and permitted robots/origin access are missing.
`--live` therefore exits 2 before creating state or making a request.
No code path activates official transport in this version.

Exact future route allowlist (all HTTPS; no fragments for GET):
- `https://www.stat.go.jp/robots.txt`
- `https://www.e-stat.go.jp/robots.txt`
- `https://www.stat.go.jp/info/riyou.html`
- `https://www.e-stat.go.jp/en/terms-of-use`
- `https://www.stat.go.jp/data/jinsui/2.html`

Do not dereference URLs in metadata, PDFs, workbook or API links. Exact
annual catalog metadata or new bulletin/notice routes would require
separate verified expansion. For real admission, verify actual robots
policies, TLS, complete original index sections and identity/terms
fingerprints in a new versioned profile. The fixture grammar must **not**
be used as a parser of the real official HTML; in particular real catalog
IDs, publication times, and Census bases may require distinct primary
metadata. Unknown or missing evidence blocks rather than extrapolates.

## Executable contract

`publication_watch` composes the existing five independent
`publication_calendar` states without modifying their release bindings.
The top-level state also pins all four existing immutable releases and the
calendar/profile digests. No source values are read or written.

```text
python -m nihonmetrics.publication_watch --state-dir /tmp/nihonmetrics-local-watch \
  --at 2027-01-02T22:00:00+09:00
python -m unittest tests.test_publication_watch -v
```

Default dry-run reads validated local state (or initial pins) and emits
due products; no creation, GET or change. Only explicit
`--execute-fixture PORT` runs real GETs, exclusively to fixed IPv4
127.0.0.1 and the five named synthetic paths. The test starts a
`ThreadingHTTPServer` with invented fixture terms and canonical test
stand-ins for the five source metadata records. The subprocess test uses
the actual CLI. The port is bound to the state directory: use a separate
private directory for a different fixture endpoint. State/output carry
`synthetic-transport-fixture-1.0.0`; their terms or section evidence and
alerts are never evidence of official observation or human approval.

Batch flow:

1. Validate pins and timestamps, calculate due products, acquire a
   nonblocking POSIX exclusive lock and durably reserve the due batch.
   No due products = no GET. No more than one transition per due product.
2. Read each synthetic robots document unconditionally. Require an
   explicit supported group and literal prefixes; deny unsupported or
   ambiguous constructs. Use the stricter delay. Synthetic delay is at
   least 50 ms; delays above five seconds are denied in this bounded
   fixture rather than shortened. Future origin delay must be reviewed
   against actual policy and must never be abbreviated.
3. Read and validate both exact synthetic terms documents unconditionally,
   even before a potential index 304. The stand-ins exercise the existing
   terms transition but are not origin terms receipts.
4. Retrieve the index **once** for the due batch. Never follow redirects;
   exact path, honest identified agent, GET only, no cookies/credentials,
   no proxies. Require recognized media type, identity encoding,
   bounded Content-Length (1 MB), bounded connect and five-second total
   request budget (loopback timer shuts down an overlong socket),
   reject truncated/ambiguous framing. No automatic retry.
5. Accept only a complete strict fixture XHTML document containing all
   three sections in order (monthly provisional/final; annual ordinary/
   Census-base; separate intercensal). Each section must contain exactly
   its canonical metadata entries; reject duplicate/extra/missing nodes,
   malformed/duplicate JSON keys, invalid source scope, date or identity.
   Hash the full canonical **fixture section**, not origin HTML bytes.
   Preflight all due transitions before committing.
6. Conditional cache: strong matched ETag, exact fixture instance/route,
   profile, terms and calendar pins, body hash, per-product last seen
   record and section fingerprints, original 200 receipt no older than
   14 days. A 304 without the exact sent/matched ETag is denied; it does
   not extend the original 200 cache lifetime. If due product caches
   differ or expire, perform an unconditional GET. On a 200, a reused
   ETag with changed bytes is rejected. Fresh terms are always mandatory.
7. Stop the entire due batch at the first denial/error; persist blocked
   state and clear unsafe validators. Calendar exponential backoff
   continues per product. HTTP 429/503 respect delta/date Retry-After
   globally (missing: 24h; ambiguous/invalid: manual hold); 401/403
   require manual review. A 60-second logical-time transport guard also
   separates fixture batches. No retry within a blocked invocation.
8. Atomic write: private directory (0700), state file (0600), same-directory
   temporary file, flush/fsync, replace and fsync directory. Lock
   contention denies overlapping execution. An interrupted reservation
   is recovered conservatively as an unknown attempt with no network
   or replay in recovery; the exact prior number of requests is null
   (unknown), not asserted zero. At least one hour of recovery backoff.
   If commit completed but output was lost, the next read retains events
   and completed state. Abandoned temp files contain synthetic metadata;
   do not treat them as committed state.

A notification outbox stores stable calendar alert IDs, associated
product, reason, identity, JST creation and optional acknowledgment time;
historical IDs and outbox entries must agree. Acknowledgment via
`--ack EVENT_ID` with explicit `--at` is a **local receipt** only;
idempotent and never claims external delivery. No new event for
unchanged/duplicate checks. Retain history rather than silently evict;
bounded state exhaustion requires reviewed rollover. No raw response
bodies, source content, secrets, or private state are committed. Local
state assumes a trusted filesystem and operator; the pins and structural
checks are not a cryptographic signature against a privileged local
writer. Do not use a shared, untrusted or ephemeral state directory,
delete checkpoints, or reuse fixture state for an official runner.

## Future scheduling (design only)

After origin access and parsing are separately verified, propose one
daily free read-only runner at 00:00 UTC (09:00 JST); actual execution
may be delayed, and calendar due decisions, not cron, determine whether
to contact a source. Weekly fallback for unknown/irregular, daily within
the verified window. No automatic acquisition or release. Use
`permissions: contents: read`, no secrets, `concurrency` with
`cancel-in-progress: false`, bounded job runtime, audit only redacted
status/digests and deterministic notification IDs. No write permissions
to core/domain/site, no workflow dispatch to ingest, no raw data in
logs or artifacts. GitHub-hosted ephemeral runners **cannot** by
themselves provide a durable locking state store between jobs: evaluate
a permitted free durable state/notification channel and no-secret
delivery semantics (including recovery/ack, access rules and retention)
before proposing a scheduled workflow. No workflow created or enabled.

The five actual product calendars, April 2027 ordinary annual window,
separate late-March monthly release, and unknown-date 2020–2025
intercensal correction remain exactly as in ADR 030. No release pins
are altered. User-visible numeric updates remain gated by separate
rights, semantic, quality, comparability and protected release review.

Remaining #30: actual origin transport/access policy and exact metadata
adapter including catalog-level identity; reviewed durable scheduling
and notification delivery; expanded sources; separately authorized
source-byte ingestion and scientific/legal review; immutable release and
atomic website pointer/rollback tests. The manual rendered pilot and
this fixture pilot are complementary, not proof of live automation.
