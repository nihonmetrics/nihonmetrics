"""Exact C and twelve D owner attestations for annual 2025 Census-base v1.

Assistant-transcribed authenticated response; no peer or expert review claimed.
Only the reviewed single-point publication and EN/JA payload hashes.
"""
from .population_censusbase2025_reviews import KEY, REVIEWER, STAGE_SHA, SEMANTIC_SHA

DATASET, VERSION = KEY
REVIEWED_AT = "2027-01-02T02:44:42.974140Z"
REVIEWED = "2027-01-02"
EXPIRES = "2027-03-31"  # administrative limit, not a new owner-specified date
EVIDENCE = "https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8297161293"
MANIFEST_SHA = "09fbcc2b910d956f4b6a86561017453dbdb510aad2ab9f401a8308181e1ac055"
REGISTRY_SHA = "f12d1e912d5574bb55fe157089e0209ee636f2045747f0921df761285ab6c46b"
TARGETS_SHA = "f2f876afa1b1e621a96ffdf74ccb569f2e9644077e76aea109ac831581091235"

QUALITY_REVIEWS = {KEY: dict(
    contract="public-censusbase2025-aggregate-1.0.0", status="approved",
    manifest_sha256=MANIFEST_SHA, semantic_sha256=SEMANTIC_SHA,
    staging_manifest_sha256=STAGE_SHA, reviewer=REVIEWER,
    evidence_url=EVIDENCE, reviewed=REVIEWED, expires=EXPIRES,
    rationale=("Assistant-transcribed authenticated owner selection Reviewed and approve C, EN and JA "
               "at 2027-01-02T02:44:42.974140Z in response to the scoped candidate question. "
               "C confirms the exact annual October 1 2025 rounded national all-age total, "
               "original thousand-person precision, provenance and exclusions, future monthly "
               "correction notice only, and no cross-base comparison. D covers exactly twelve "
               "EN/JA payloads. No independent expert, peer or translator credentials claimed; "
               "no authorization of ZH/KO, other cohorts or comparisons. Expiry no later than A/B."))}

# Each object/language is distinctly bound, even when wording is identical.
DISPLAY_DIGESTS = {('', 'en'): 'b111ce59f4c5a532749d356d3a2c5093ecf92b1393c923c8687a8f095fadc864',
 ('', 'ja'): '6c8c1d8e624f6e45b32bb43c964b8df1ff56186057dba30910143b9d80ee8edb',
 ('.period', 'en'): 'cfd0734d6391f0a75e3dea3f57e35253b6447ca3191f4f60b8c5470342d884e4',
 ('.period', 'ja'): '49c4b043b835300b3f53e59fef1df60c68f9a8598a02e5c785729a62e96a9c34',
 ('.geography', 'en'): '5a45c9d248f5bada5bcfc6b813ebbf32695484618e6804406aeb982590102a6e',
 ('.geography', 'ja'): '5bdd27388e68d9b2f3c35cf5ea9a839d9d6a6ab9dc639797fd2f133d8319f171',
 ('.value', 'en'): 'b111ce59f4c5a532749d356d3a2c5093ecf92b1393c923c8687a8f095fadc864',
 ('.value', 'ja'): '6c8c1d8e624f6e45b32bb43c964b8df1ff56186057dba30910143b9d80ee8edb',
 ('.state', 'en'): 'f8376ade35bc17fd37a713b56eadb3866b48cbdb34f5f3bbb8ca826458547fd9',
 ('.state', 'ja'): '6f157985008da3529f5f500ab89b831dc0747c94d4f71929dc175eef10796887',
 ('.count', 'en'): 'b111ce59f4c5a532749d356d3a2c5093ecf92b1393c923c8687a8f095fadc864',
 ('.count', 'ja'): '6c8c1d8e624f6e45b32bb43c964b8df1ff56186057dba30910143b9d80ee8edb'}
TRANSLATION_REVIEWS = {
    (DATASET, VERSION, DATASET + suffix, language): dict(
        reviewer=REVIEWER, reviewed_at=REVIEWED, evidence_url=EVIDENCE,
        translation_sha256=sha)
    for (suffix, language), sha in DISPLAY_DIGESTS.items()
}
