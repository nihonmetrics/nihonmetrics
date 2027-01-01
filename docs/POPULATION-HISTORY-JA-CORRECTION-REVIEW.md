# #16 — Corrected historical staging review and private public candidate

**Corrected stage admitted; exact C and EN/JA D now recorded.**
The following A/B section documents the earlier staging-only decision.
No new source acquisition or site change. Publication itself requires
separate protected domain verification; the original four-year release remains immutable.

## Actual exact A/B decision

[Assistant-transcribed owner receipt on #16](https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8275039144).
The repository owner selected “Reviewed and approve updated A and B”
at 2027-01-01 13:33:55 JST (2027-01-01T04:33:55Z), after receiving the
exact corrected private packet and answering Rose's specific question
on A (attributed reuse of the same exact 25 factual cells under the
corrected identifier) and B (corrected Japanese meaning, revised mapping
and identical factual values), **staging only**. This records the actual
response, not independent expert/peer or GitHub review, not a claim that
the owner personally computed hashes, and not C or D. Rose checked the
packet and original/corrected artifacts against the official Table 2.
No new source-rights assertion or fresh terms snapshot is inferred.
The review records identify the public repository owner handle and
actual UTC review date. Administrative expiry is 2027-03-31 00:00 UTC,
no later than the original A/B, not specified by the owner.

A is restricted to the [same Bureau terms](https://www.stat.go.jp/info/riyou.html)
and [April 14, 2025 edition, Table 2 printed p.2](https://www.stat.go.jp/data/jinsui/2024np/pdf/2024gaiyou.pdf#page=2),
the national all-age both-sex October 1 totals for 2000–2024 only,
with original integer thousand-person precision preserved (exact ×1000),
source attribution and explicit NihonMetrics transformation. No raw PDF,
terms snapshots, third-party columns, extra series/years, inferred values,
joins or interpolation. The literal source-rights scope is in
[the separate corrected review inventory](../nihonmetrics/population_history_correction_reviews.py);
all non-coverage fields exactly equal the original rights scope.
B is separate and binds the new corrected identity and exact staged
manifest and semantic entry, including authoritative JA geography:
公表された表の対象範囲は全国。JPは変換時に付与した候補コードであり、PDFの原表にある項目ではない。
All 25 normalized rows are unchanged except nine identity-dependent
fields. Five census benchmarks and ten explicit methodology boundaries
remain. This is the same source cohort, not a new statistical vintage.

| Exact reviewed object | SHA-256 |
|---|---|
| Staging manifest | `1b040844be73ae1b1262bda86bb5bc3726d7d3c8afad1d50ab4eb02c06b0428a` |
| Semantic entry | `9843a15aaf7a81d12e3a74cbf82f50812692566125239a0a3c2b00d9ce788456` |
| Mapping | `bcc3aa685b9715fa16d8f18a95fc5b345b52a6f99a12357f409ae244a6098045` |
| Rights scope | `4ab62852c33006dc20ad099063daeb65f47c8710130be16e25716d9101c3469f` |
| Registry bytes | `a6cef21c0f9af1166619cf5c07d00670b18ae0445c6e50a7ca05b8343ca9c784` |
| Private correction ZIP | `0b05f0277f479d8e8541b4904aeb787cbff7268f0c6d75d66d2a6d5972cde962` |
| Pinned PDF | `3031cd2d5347371865f2b816ecc1794244a699a90f8007bfe552c689b9014b5d` |
| Pinned rendered terms evidence | `603a2e0e74acfffd0e0b7587f8179069be15e384af19386fb7e4d4b4c3fee83b` |
| Private staging CSV.gz | `296e72b518d9b8414621850efade6493332d617b9c5d37418d3134f3388071c5` |
| Private staging Parquet | `fb280d62dd1b135cb9fcdcf6233aa45a064f355d11474c7bbc210adc890af059` |

## Historical-public profile extension and hold

No changed facts schema, semantic contract, original narrow public
profile, original A/B records or stored source bytes. Extend the
existing `public-historical-aggregate-1.0.0` profile with a separate
explicit exact dataset/version/indicator/adapter/stage/semantic/mapping
binding for `demographics.estimates.historical.jacorrected`, v1. No
dynamic binding based on caller-provided hashes. Unknown identities,
crossed old/new pins, missing proof of scope, stale reviews, wrong
values, precision, markers and unsupported joins still fail closed.
All original historical candidate bytes remain private and inspectable
for forensic QA. Public admission explicitly denies the obsolete
semantic definition and exact old candidate manifest
`321eec90f188e3aef3294a29100b02228861a16f6ad115cb3cdf58a456ffd22a`,
even with other evidence; no C/D on the obsolete candidate.

Replay the already retained reviewed input, never regenerate or repin
it by running the pre-review builder again:

```sh
python -m nihonmetrics.validate --multisource /private/reviewed-correction \
  demographics.estimates.historical.jacorrected 1
python -m nihonmetrics.historical_publication prepare /private/reviewed-correction \
  demographics.estimates.historical.jacorrected 1 \
  https://github.com/nihonmetrics/demographics/releases/download/population-history-ja-corrected-v1/ \
  /private/new-candidate
python -m nihonmetrics.historical_publication inspect-private /private/new-candidate \
  demographics.estimates.historical.jacorrected 1
python -m nihonmetrics.historical_publication verify /private/new-candidate \
  demographics.estimates.historical.jacorrected 1
```

The commands use the exact proposed immutable domain release location.
The first command admits exactly 25 private staged observations, with
publication disabled. Preparation replays the actual pinned PDF and
current exact A/B, reconstructs the staged byte hashes, produces a
separate private manifest, JSON, deterministic CSV.gz and Parquet.
Inspection is QA **not admission**; verify requires actual C on
the candidate and all twelve exact D language targets to be recorded and
valid. The old identity's actual review hold is independently enforced.
All comparison policies remain default-deny.

## Candidate review and roadmap

The corrected private candidate manifest SHA-256 is
`e4574a805903e5a25989a135787528cf68d3a0c5abd1b3ff7cf246cd02d888fc`.
The dossier and private artifacts are retained separately, not in Git.
A separate actual human C review must affirm the exact manifest,
25-source-cell parity, precision, methodology and artifact bytes.
D requires competent human review of the six English and six Japanese
exact target payloads and provenance under the new identity.

### Actual C and D decision

[Transcribed scoped owner attestation](https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8275856089):
following delivery of the corrected candidate and exact dossier, the
repository owner selected “Reviewed and approve C, EN and JA” at
2027-01-01T07:21:37Z (16:21:37 JST), answering the question requiring
personal review against official Table 2 and competent independent
verification of all six Japanese payloads. This is the actual owner
attestation, not a peer or GitHub review, credentials claim, or claim
of personally computing hashes. Rose separately checked all three
encodings, all 25 observations and all twelve targets against approved
staging and previously verified source evidence.

The [separate inventory](../nihonmetrics/population_history_public_reviews.py)
records C and twelve D records, using the repository owner handle,
actual UTC date and evidence URL. C expires on 2027-03-31 00:00 UTC,
no later than A/B; D is bound to the exact object/language payload
and the dated C/A/B gates are mandatory for admission. The exact
reviewed manifest, registry, target wrapper and assets are unchanged.
Chinese and Korean remain draft, no other years, joins or comparisons.
No source facts or raw data committed to core; no synthetic approvals
are real reviews. Protected immutable domain release and website
integration follow independent verification and actual gate admission.

#16 stays open. Scope 2000–2024 is not the complete historical
population series. Future 1920–1999 and 2025 onward require separate
official edition inventory, rights and source review, explicit date,
geography (including Okinawa), definitions, gaps, vintage and census
base/revision verification. Do not interpolate or silently unify
incompatible editions or compare across them. #22/#23 remain separate.
