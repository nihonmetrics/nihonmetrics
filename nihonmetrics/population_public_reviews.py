"""Exact C and EN/JA human confirmation for the reviewed 2021–2024 release.

Rose-transcribed authenticated owner response, not an independent peer review.
No observation values, source bytes, private chat identifiers, or ZH/KO approval.
"""
from .population_total_reviews import REVIEWER

DATASET = "demographics.estimates.total"
VERSION = "1"
REVIEWED_AT = "2027-01-01T00:20:04Z"
REVIEWED = "2027-01-01"
EXPIRES = "2027-03-31"
EVIDENCE = "https://github.com/nihonmetrics/nihonmetrics/issues/13#issuecomment-8268956351"

QUALITY_REVIEWS = {(DATASET, VERSION): {
    "contract": "public-aggregate-1.0.0",
    "status": "approved",
    "manifest_sha256": "89a4ba80bd3db5cbb3780109971a1a16b2de1e7f3fcd5317390d5b62b79646a4",
    "semantic_sha256": "3cf9146e88c3b0dec66ad3de7462ecf7056b9b37595ee8dac7b43c9915ce0c5e",
    "staging_manifest_sha256": "c6e2374e564288373e572028bbdc1a4bd443805802640f6396d376be05eba8fe",
    "reviewer": REVIEWER,
    "evidence_url": EVIDENCE,
    "reviewed": REVIEWED,
    "expires": EXPIRES,
    "rationale": (
        "Rose-transcribed authenticated owner confirmation 'Ok confirm' at "
        "2027-01-01T00:20:04Z, directly answering the explicit personal review "
        "question for C, English and Japanese after delivery of the exact private "
        "review packet. Scope: final curated four annual national totals and "
        "the exact manifest, source attribution, precision, and matching three "
        "artifact encodings. No assertion of independently computing hashes or "
        "opening individual files; no broader rights, peer review or language "
        "credentials. Administrative expiry no later than the existing A/B decisions."
    ),
}}

# Exact prospective payload digests copied from the confirmed private packet.
# Repeated wording intentionally binds separate canonical object IDs.
_TOTAL_EN = "98abeb2708446e6e29afde5c89d1088cd2e9ea2fe9dc490a358f054071fc2e4b"
_TOTAL_JA = "64653d933ae3b705281933e0bf0f8cf79cc088b3715b416bc77641f4d2d3f983"
DISPLAY_DIGESTS = {
    "": (_TOTAL_EN, _TOTAL_JA),
    ".period": (
        "6b7648305a3c692a31a61a7f5f65ed48f6fc4e3c54edc7a51724630b7c06eaf4",
        "6a43d768bbba753e21222405328a5d4960154067208811ce893299f018b6ba69",
    ),
    ".geography": (
        "26ff95c3623c0dbe50b59665164e22d52f8cf863932d53a6535e440130fe546e",
        "1742f5a5ba9c222acaf49d5959cb633c8cb63cdfd07408213f3f7a0ea5b25077",
    ),
    ".value": (_TOTAL_EN, _TOTAL_JA),
    ".state": (
        "58020a26311230d41dcf18c28b256d1e1f83180e88ab6d76a6f1be08e87753b1",
        "0cec09f9dd8ef46b03d44fd6739c4c7d472ab07b9437c876af186ac342e708b1",
    ),
    ".count": (_TOTAL_EN, _TOTAL_JA),
}
TRANSLATION_REVIEWS = {
    (DATASET, VERSION, DATASET + suffix, language): {
        "reviewer": REVIEWER,
        "reviewed_at": REVIEWED,
        "evidence_url": EVIDENCE,
        "translation_sha256": sha,
    }
    for suffix, digests in DISPLAY_DIGESTS.items()
    for language, sha in zip(("en", "ja"), digests)
}
