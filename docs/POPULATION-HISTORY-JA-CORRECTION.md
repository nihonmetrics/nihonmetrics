# #16 — historical geography localization correction (private draft)

**Original draft decision (PR #36):** defer public admission of the old 2000–2024 candidate. Its
authoritative Japanese geography definition incorrectly includes the Chinese
term 原字段. Correct only that wording:

- Before: 公表表の全国範囲。JPは変換で付与する候補コードで、PDFの原字段ではない。
- Draft correction: 公表された表の対象範囲は全国。JPは変換時に付与した候補コードであり、PDFの原表にある項目ではない。

This retains the national tabulation scope, the **candidate** status of
the harmonized JP identifier, and the fact that JP is assigned during
transformation, not a field in the PDF. No other localized text is
changed; the four geography translations' provenance definition hashes
are updated, with Japanese wording attributed to the draft correction.
No translation is deemed verified. The other five JA targets were
inspected for clear errors; no further changes were selected.

## Identity and gate decision

The [semantic registry](SEMANTIC-REGISTRY.md) binds authoritative JA
definitions in its meaning projection and expressly rejects a changed
meaning projection under a same-ID successor. The source mapping's
canonical meaning and profile are also part of exact rights scope.
There is no independent reviewed display projection that can replace
the authoritative definition under the existing public profile.
Do not relax those rules, change v1 in place or copy review records.

Use the explicit migration draft `demographics.estimates.historical.jacorrected`
semantic version 1 / staging version 1 (second **candidate**, new
identity beginning at 1 under the current v2.0.0 release contract).
This is unavoidable with the unchanged strict contract and is not an
additional statistical series or newly acquired source. Its revision
notes identify the original reviewed stage and semantic hashes. The
predecessor remains immutable under its original ID for audit; no
same-ID data chronology, automatic cross-series joins or comparability
are implied. New field/indicator IDs follow from the new dataset ID.
The old historical candidate was never public; the separate narrow
2021–2024 public release and publisher are unchanged.

A new adapter delegates to the exact same pinned source decoder,
changing only the measure identity in the normalized input envelope.
It does not confer rights or approval. The private builder validates
the exact old A/B bundle, uses the old source PDF and terms pins,
constructs a new draft registry and mapping, then replays and checks
every normalized field. Only the identity-dependent row fields
(dataset/indicator/value/state IDs, observation and vintage IDs,
semantic, mapping and rights scope digests) may differ. The source
edition, publication and retrieval dates, original bytes and locators,
units, original/scaled counts and all other data/provenance remain
identical; 25 Oct 1 observations, five census benchmarks and ten
methodology boundary annotations. The two compressed staging
formats are regenerated and round-tripped. The append-only combination
of both independent registry identities must validate.

## Use the actual private entry point

```sh
python -m nihonmetrics.population_history_localization \
  /private/original-reviewed-stage /private/new-ja-correction-draft
python -m nihonmetrics.validate --multisource /private/new-ja-correction-draft \
  demographics.estimates.historical.jacorrected 1
```

The first command never changes its input or admits the new draft; it
writes a new private directory, qa.json and twelve prospective EN/JA
review targets. The second command **must deny** absent a new exact A/B
review. The old historical public profile also rejects the corrected
identity; it cannot be used to convert the new unapproved stage.
No new public manifest or domain release is generated here.

## Remaining work and review boundaries

Rose should verify the correction and changed digests before any request
for human review. Only then obtain fresh exact new-identity A (rights
scope, same source but changed mapping and semantic scope) and B
(mapping, stage manifest and meaning) decisions. Neither old A/B nor
the earlier narrow public reviews transfer. After actual admitted
staging, a separate explicit historical-public-profile extension and
private release candidate with exact new hashes is required; only then
may a new C (public quality) and D (six EN, six JA exact targets tied to
new semantic identity) decision be requested. ZH/KO remain draft.
No source facts, raw bytes or real approval records in this change.
#16 remains open.


## Follow-up — corrected staging admitted, publication still denied

The [exact new A/B receipt and corrected-profile checkpoint](POPULATION-HISTORY-JA-CORRECTION-REVIEW.md)
record the actual new staging-only decision. Do not rerun the private
pre-review builder on the approved state; it deliberately stops when
new review records exist. The unchanged corrected bundle now passes
the production staging validator. The new historical binding prepares
a private candidate, and public verification still requires new exact
C/D decisions. The old candidate remains explicitly on review hold.
