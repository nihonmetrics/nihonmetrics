# Public aggregate release admission — initial small profile (#13 / #16)

**Decision:** add a separate, default-deny public profile `public-aggregate-1.0.0`.
Do not promote the multi-source staging contract 2.0.0 or reinterpret its
existing owner rights/plan reviews as public quality or translation reviews.
The public profile is additive, not a new semantic version or migration of
previous staging manifests. The first supported release is version 1 of a
single integer, national, annual point-in-time person-count series. It has
one geography, no denominator, no internal methodology breaks, no gaps or
overlaps, no joins, no non-observed values, and precise integer values safe
for a JavaScript consumer. Zero remains an observation. Other profiles,
incremental versions and historical cohorts require explicit extensions,
independent evidence and review (see #16). In particular, the historical
inventory is not implied by the first narrow release. The separate,
explicit [historical admission profile](POPULATION-HISTORICAL-PUBLIC.md)
does not dispatch through or alter this original profile.

## Prepare privately

From the pinned core revision with the pinned dependencies:

```bash
python -m nihonmetrics.publication prepare PRIVATE_STAGE DATASET_ID 1 \
  https://domain.example.test/releases/version-1/ PRIVATE_NEW_DIRECTORY
python -m nihonmetrics.publication verify PRIVATE_NEW_DIRECTORY DATASET_ID 1
```

The first command calls the existing exact multi-source staging validator:
source rights and plan before source bytes; original snapshot, terms,
mapping and exact replay; overlap, coverage, semantics, staging compressed
round trips. The directory must not exist. The second command rejects the
candidate until trusted reviews are recorded. Neither command uploads,
publishes, or claims human review. Never commit the private source bundle,
private candidate, private review packet, or official values prior to
admission.

The single portable registry record binds dataset/version to an explicit
HTTPS base URI and exact manifest SHA-256, not a mutable "latest" URL. The
manifest includes the unchanged semantic entry (all four languages and
original labels, definitions, units, geography, missingness, edition and
source provenance), plus exact staging manifest, staging-plan and rights
review digests. `private_staging_evidence` is **metadata only**, including
the original staging manifest to independently check its digest against
the trusted plan; its nested raw/staging paths are opaque historical
descriptors, not public download URLs. No raw/terms bytes, raw row JSON,
unselected cells or other private artifacts are copied. Source citations,
terms revisions, original selected locator, processing disclosure and
source precision are retained. Canonical facts contain source, mapping,
rights, snapshot, observation and vintage identifiers. The source unit
and exact scale come from each audited source interpretation; multiplying
thousand-person source values by 1,000 does not improve measurement
precision. No new rounding, imputed years, revision substitution or
interpolation. Stage revision notes remain evidence of the private stage,
not descriptions of a live release.

The only distributable assets after admission are `manifest.json`,
`facts.json` (chart **and** accessible table), `facts.csv.gz` (UTF-8, LF,
mtime=0), `facts.parquet` (Zstandard, fixed non-null schema, pinned
PyArrow). Every data descriptor has format, compression, bytes, rows,
schema and SHA-256. All three encodings derive from one ordered exact row
sequence; the validator re-encodes the JSON rows and compares both
download byte streams and descriptors. No chart-only transformed series.
The quality-reviewed manifest binds every asset and its source attribution.
Preserve hashes, not just row counts. The initial profile has a strict
10 MiB **exclusive** per-file application limit, not a claim about
GitHub's limits. Local admission rejects extra files, aliases, unsupported
paths and oversized assets. Larger releases need a separate partitioned
profile; do not put raw or large assets in core or Pages Git history.

## Separate trusted decisions

1. The protected core must contain current exact per-source rights and
   staging-plan decisions, tied to the unchanged semantic and stage
   manifest. They are revalidated at admission. Synthetic staging cannot
   qualify. No caller reviews, no default approvals.
2. `publication.QUALITY_REVIEWS[(dataset, version)]` must contain an actual
   human public release quality approval (exact candidate manifest SHA,
   semantic SHA, staging manifest SHA, reviewer, date, expiry, evidence URL,
   rationale). The review is **after** staging/rights review, before
   expiration, and cannot outlive either. It must cover curated contents,
   original cell/edition parity, public precision, metadata, attribution,
   compressed downloads, and publication exclusions. An owner publication
   request or staging A/B attestation alone is insufficient.
3. The canonical `semantic.TRANSLATION_REVIEWS` inventory must contain
   real human language decisions for every displayed dataset, field and
   indicator EN/JA label and definition. The protected semantic validator
   verifies actual evidence, source-definition digest, date, exact language
   payload digest and authoritative Japanese equality. The initial public
   profile uses separate verified display projections of the **unchanged**
   staging entry; the candidate manifest contains only prospective review
   payload hashes (not approvals). The review target preserves original
   wording and provenance; a reviewer must explicitly resolve every draft
   concern before authorizing the exact same wording with cleared flags.
   No automatic status promotion. If any wording or provenance changes,
   redo affected semantic/staging/public pins and reviews. ZH/KO remain in
   the canonical entry with their actual draft state; never expose them as
   reviewed, fall back to them, or enable their dataset display yet. The
   stage entry continues to carry its historical honest draft states.
   `VerifiedPublic.display` contains only checked state/evidence for the
   approved languages, and `quality_review` contains the actual trusted
   decision; the publisher must consume those validated results rather
   than treat manifest targets as reviews. #10 remains a real human review
   workflow dependency.

The quality and language gates run **before** reading the curated data
artifacts in public admission. Production inventories default to no decision for unlisted targets; the
[exact confirmed C/EN/JA receipt](POPULATION-PUBLIC-REVIEW-V1.md) covers
only the first four-row candidate. This is not a hosting workflow.
Test-only official-shaped stand-ins use invented data, mock reviews and
mock adapters inside tests; none authorize real publication.

## Domain and publisher integration boundary

This ADR and offline tool are not a hosting workflow. After genuine
quality/language review is recorded and merged, the domain must pin the
exact protected core commit and validate the candidate offline with
`verify` before any allowed publication. Use a protected domain feature
PR/required current-head CI, an independently versioned release/tag and
immutable/checksummed assets; fail on conflict, missing review, hash drift,
unsupported asset or changed rights. Do not replace assets or tag in place.
Small versioned metadata can be in Git; compressed artifacts can use free
GitHub release assets. Verify actual hosted bytes against the reviewed
manifest and CI before central registration. No raw books on GitHub.
The central registry must resolve exactly the admitted record, never
substitute another release; the site build should fetch/hydrate only
admitted bytes with a pinned core validator, copy the exact verified facts
and downloads to a versioned local path (if needed for CORS), require
same-hash parity, carry human-reviewed display and source citations, and
fail closed on stale or missing approval, version or artifacts. Charts and
tables must show the same facts and precision as downloads, with the
coverage, edition, methodology limits, independent/non-government
disclosure and attribution next to them. Browser/site checks and actual
domain release integration are subsequent protected steps under #13/#12;
website empty/pending state is intentionally unchanged here.

No release or public official observation is included in this PR.
