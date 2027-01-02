# #16/#33 — Separate pre-census 1872–1919 profile

**A/B staging and exact C/EN/JA D owner decision recorded. Public release remains a separate protected domain step.**

[Assistant-transcribed C/D receipt](https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8301418903):
2027-01-02T07:03:13.481527Z, selected “Reviewed and approve C, EN and JA” for the
exact immutable candidate. Not independent expert, translator, or peer review.
No new scope, ZH/KO approval or automatic comparability. C manifest
`4e3eedbe572e79a36562380f56df69922ef11034a5e09a2a2f75fe0ae5fe6d30`,
C target `77cd631e36ea1c2bdbb298d3f25fdafc331c79d1ff52d42affe04395324209c1`,
D target inventory `62d1ac58540c5250bc01a0ab207f8233903c8c67e05d6e6926b4e82853ac7279`.
Each of the twelve EN/JA digests binds a distinct object/language in core.
The original candidate and A/B records are unchanged; the original
semantic drafts remain immutable and verified display is a separate projection.
Expiry policy no later than A/B (2027-03-31 UTC).

## Actual A/B scope

[Assistant-transcribed authenticated owner receipt](https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8300890818):
2027-01-02T02:46:51.068255Z, selected “Reviewed and approve A and B”.
This records attributed reuse only of 48 literal total cells
`y0201a00!C13:C37,C54:C76` and exact staging mapping, not separate
quality/language/peer or expert review. Review expiry March 31 UTC is an
administrative policy cutoff, not a date specified by the owner. Prior
checkpoint, 1920–1971, 1972–1999, and other releases/reviews are unchanged.
Existing core gates admit only the original byte-pinned version; the
rendered preview has no release manifest and cannot inherit the decision.

Exact original stage pins (SHA-256):

- ZIP: `5549d5158b0dace10c6d832d3f7c84b4c23a6d08d257fc166007b18e92cc1ae4`
- registry: `b7200b6fcf0e730146b7d03c0d540d941429b640491702ac0b3fef229a9bbc88`
- manifest: `71833e392392b3021d2129c091b74b74166342854e2c40fd9b37b4e56daf8d55`
- semantic: `86dd6bbef53397ca040ec2d77a16c3c79a25c6abc9241a4ac1ae6671a949720a`
- mapping: `fb41cec97b53bba1d2421c64e51bafc363a9f6066208def52579b3b0c1d2b637`
- rights scope: `3397efd9efc7bfc5971ee9ee017a396138ae82fe0202eb8ab98fb6a2dfa1b5a4`

## Scientific profile

`public-precensus1872-aggregate-1.0.0` only accepts
`demographics.estimates.precensus1872` v1. Proposed immutable release
location is `population-precensus-1872-v1` in demographics (published only
by the separate protected domain workflow, not this core PR). This is *Japanese nationals in historical Japan proper*,
all ages, both sexes, annual point references, not current national
all-person totals. Historical source-only geography
`JP-PROPER-PRECENSUS` has no verified row-specific territorial crosswalk.
Do not infer consistent geography merely because the assigned scope code
is constant. 1872 lunar January end corresponds to Gregorian March 8
per agency overview; 1873 onward January 1 solar. Distinct source
reconstruction methods (forward for 1872–1898 and backward for 1899
onward, original agency linkage included); retain boundaries 1872, 1873,
1899 and retain native era token type in canonical JSON. Three segments
are annotations only; even within-segment automatic comparisons are
denied. No cross-series or cross-edition comparisons, joins, trend,
growth, interpolation, or splicing. Prospective display is points only.

Source: [official 76th Yearbook workbook](https://www.stat.go.jp/data/nenkan/76nenkan/zuhyou/y760201a00.xlsx),
[chapter overview and table](https://www.stat.go.jp/data/nenkan/76nenkan/pdf/02.pdf),
[release announcement 2026-11-20](https://www.stat.go.jp/info/mail/pdf/20261120_no1918.pdf#page=1),
[Bureau terms](https://www.stat.go.jp/info/riyou.html). Original 26,187-byte
XLSX and scoped terms/receipt pins are in [staging evidence](POPULATION-PRECENSUS-1872-STAGING.md).
All 49 source rows match the retained independently rendered official
table; adjacent sex counts sum to the total at published precision.
Neither constitutes independent population surveys. Sex counts and 1920
January 1 C77 are QA-only, not release facts. 1920 October 1 Table B
is not the same observation. Preserve original source precision 1,000
persons, select only 48 observed totals; no padding, fabricated missingness,
zero filling, or added precision. Cite source and processed-by disclosure;
data is not Apache-2.0.

## Offline entry points (private only)

Restore the exact raw XLSX in the existing private stage directory at
the manifest snapshot path; never commit it. With pinned dependencies:

```sh
python -m nihonmetrics.validate --multisource /private/stage demographics.estimates.precensus1872 1
python -m nihonmetrics.precensus1872_publication prepare /private/stage demographics.estimates.precensus1872 1 https://github.com/nihonmetrics/demographics/releases/download/population-precensus-1872-v1/ /private/candidate
python -m nihonmetrics.precensus1872_publication inspect-private /private/candidate demographics.estimates.precensus1872 1
python -m nihonmetrics.precensus1872_publication verify /private/candidate demographics.estimates.precensus1872 1
```

Preparation performs the real original-byte staging replay, then projects
the exact facts, checking row identifiers, source locator, reference,
precision, scope, method/segment and both compressed staging encodings.
The small prospective bundle is restricted to canonical manifest,
JSON, deterministic gzip CSV and Zstd Parquet; no original/terms/other
private files. The manifest binds the exact stage, rights/plan records,
semantic meaning, source mapping, derived annotations, selection,
comparison/language policy and three descriptors. The public validator
reconstructs both exact staging encodings from the facts without needing
private source bytes. It rejects changed payloads even when outer hashes
are repinned. No permissive fallback for unsupported profiles.

C must attest the exact candidate manifest, scientific meaning, 48 facts
and checksums against source and unchanged A/B. D requires six precise
English and six Japanese language payloads from the *same* metadata,
separate from C. EN/JA original draft bytes remain unchanged; exact owner-reviewed projection
is admitted by the separate trusted D inventory. ZH/KO remain draft
with explicit English fallback. The real
verify command must fail before reading fact assets when C/D is absent,
expired or mismatched. No domain publication until actual review inventories, production
replay/verification and protected domain CI satisfy all gates. No automatic translation approval or comparison
permission. This PR supplies code and synthetic tests only.
