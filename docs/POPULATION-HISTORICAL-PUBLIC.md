# Historical population public admission — separate profile (#16)

**Decision:** add `public-historical-aggregate-1.0.0` for the exact
`demographics.estimates.historical` version `1` staged under v2.0.0.
Do not dispatch from or change the original `public-aggregate-1.0.0`
profile. Existing readers must reject the new contract until explicitly
upgraded. This is not permission to publish or replace the immutable
2021–2024 original-edition release.

**Review hold:** the initial historical candidate has an authoritative JA
geography wording error; do not request C/D on it. See the separate
[private correction draft and exact review requirements](POPULATION-HISTORY-JA-CORRECTION.md).
The obsolete semantic definition and exact initial candidate are now
explicitly denied by public verification (private inspection remains
available). The [corrected staging review and private candidate](POPULATION-HISTORY-JA-CORRECTION-REVIEW.md)
extend this same facts schema by one explicit exact corrected-identity
binding. Neither identity inherits any C/D decision; only the corrected
candidate is eligible for future review.

## Source scope and scientific semantics

The [exact A/B review](POPULATION-HISTORY-REVIEW-V1.md) binds a single
April 14, 2025 vintage of the Bureau's [Table 2, printed p.2](https://www.stat.go.jp/data/jinsui/2024np/pdf/2024gaiyou.pdf#page=2):
25 national, all-age, both-sex October 1 totals spanning 2000–2024,
five census benchmarks and five following-estimate transitions.
One source, one indicator, no gaps within this selected interval,
no earlier/later years or other columns. Integral thousands of persons
are multiplied by 1000, retaining 1000-person source precision. These
are not the original annual editions and cannot silently replace them.
Rights, attribution, historical mapping, revision, and semantic entry
are pinned to the reviewed staging source. No PDF or terms bytes enter
the public asset set.

The original facts columns are preserved as an ordered prefix; this
profile adds three non-null strings:

| Field | Values and meaning |
| --- | --- |
| `observation_type` | `census_benchmark` or `estimate`, derived from the exact pinned table/marker metadata |
| `methodology_boundary` | `census_benchmark`, `estimate_transition`, or `none` |
| `segment_id` | `census-YYYY` (singleton) or `estimate-YYYY-YYYY` (four successive estimate observations) |

Manifest `boundaries` is a dated, ordered inventory of all ten break
annotations and source-semantic reasons, and `comparison_policy` denies
automatic comparisons, crossing boundaries, comparing series and all
joins. Segment IDs describe presentation groups, **not** comparability
authorization. Any future chart shall mark benchmarks, avoid connecting
segments, provide the exactly corresponding accessible table and
citation, and never enable changes/trends or comparisons without
separate #11 evidence. Machine tokens are not translated display
claims; future consumer wording needs its own appropriate review.

## Private preparation and exact admission

With the reviewed bundle and pinned dependencies:

```sh
python -m nihonmetrics.historical_publication prepare /private/staging \
  demographics.estimates.historical.jacorrected 1 \
  https://github.com/nihonmetrics/demographics/releases/download/population-history-ja-corrected-v1/ \
  /private/candidate
python -m nihonmetrics.historical_publication inspect-private /private/candidate \
  demographics.estimates.historical.jacorrected 1
python -m nihonmetrics.historical_publication verify /private/candidate \
  demographics.estimates.historical.jacorrected 1
```

The first command reruns the existing full source replay and current
rights/A/B admission; it creates a private registry plus manifest,
canonical JSON, deterministic CSV.gz and Parquet. The manifest embeds
the exact staging evidence and selected mapping metadata (no raw source
bytes). Each artifact is hashed and deterministically compared. The
private inspection command checks identity, rights/plan validity,
markers, provenance, exact fact parity and artifact encodings; it
explicitly reports publication false. In particular, the selected facts
are reconstructed as staging records, normalized using the shared
normalizer, and re-encoded to match both **reviewed** staging artifact
digests, so even a rehashed changed numeric value cannot pass.

The last command additionally requires a separate, trusted and current
C quality review on this exact new contract/manifest and all exact
D English/Japanese display-target reviews, tied to the semantic
version, and no earlier than A/B. This command is not an upload.
Until real review records exist it must reject. The prospective
review payloads are **not** actual reviews. Chinese and Korean
remain draft, not display-approved. Candidate files and values remain
private until admission and the separately protected immutable domain
publication; publisher integration is a later increment.

Synthetic tests exercise both admission and rejection, including changed
facts with regenerated hashes, incorrect date/precision/source/marker,
lost boundaries, unsupported joins, unknown profile/identity, stale
rights, missing/changed C/D, mismatched encodings and stray raw files.
The original v1 public profile retains its own schema, gate and tests.
#16 remains open for historical coverage outside this exact cohort.
