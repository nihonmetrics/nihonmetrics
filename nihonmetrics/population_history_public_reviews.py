"""Exact C and twelve D owner attestations for corrected historical v1.

Rose-transcribed authenticated response, not peer review or new source approval.
Only exact selected factual cells and reviewed EN/JA display targets.
The shared public quality/rights gate supplies the administrative expiry
for admission; the translation schema records date, evidence and payload hash.
"""
from .population_history_correction_reviews import REVIEWER, STAGE_SHA, SEMANTIC_SHA

DATASET = "demographics.estimates.historical.jacorrected"
VERSION = "1"
KEY = (DATASET, VERSION)
REVIEWED_AT = "2027-01-01T07:21:37Z"
REVIEWED = "2027-01-01"
EXPIRES = "2027-03-31"
EVIDENCE = "https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8275856089"
MANIFEST_SHA = "e4574a805903e5a25989a135787528cf68d3a0c5abd1b3ff7cf246cd02d888fc"
REGISTRY_SHA = "603c392d35fd9800e4df6d12821cc4bd6f355de31b1cff1280d656fef6b4fbd4"
TARGETS_SHA = "f2692584c22e56a563440aa8e3adae7244f691d6abd2ed18eff22a444fe3bc89"

QUALITY_REVIEWS = {KEY: {
    "contract": "public-historical-aggregate-1.0.0",
    "status": "approved",
    "manifest_sha256": MANIFEST_SHA,
    "semantic_sha256": SEMANTIC_SHA,
    "staging_manifest_sha256": STAGE_SHA,
    "reviewer": REVIEWER,
    "evidence_url": EVIDENCE,
    "reviewed": REVIEWED,
    "expires": EXPIRES,
    "rationale": (
        "Rose-transcribed authenticated owner response Reviewed and approve C, EN and JA "
        "at 2027-01-01T07:21:37Z to the explicit personal review question after receipt "
        "of exact corrected dossier and candidate. C confirms exact 25 Table 2 national "
        "October 1 totals, original precision, April 2025 vintage, provenance, five census "
        "benchmarks, ten boundaries and matching artifact encodings. D covers twelve "
        "separate EN/JA payloads only, including the question's competent verification "
        "of Japanese. No claim of credentials, peer review, personally computing hashes, "
        "other years, ZH/KO, additional joins or comparisons. Administrative expiry "
        "no later than A/B."
    ),
}}

# Each object/language is a distinct record, even when text is identical.
DISPLAY_DIGESTS = {('', 'en'): 'debe043df97801053cb39b408b74e0de5bd19bd79652e5b70733df9796a48a7f',
 ('', 'ja'): 'a768110deb97a950cc1ce863d56211217ebee6f047667518e2d2e2248f8d328f',
 ('.period', 'en'): '96f28ff367c49586a1995c931f8d7125f55fc7b1f18f8eb80c6870e31cc0dbf2',
 ('.period', 'ja'): '25b8b81ce921cfe751b63fe8930a9d1400410292d181f0e9847ae598ff2fa397',
 ('.geography', 'en'): 'a9dc5a47bb9a7100e21f12e2befe316deb5c50397a08fed86998bfaac92d30c8',
 ('.geography', 'ja'): '604c1dda6722d74fcd50dfd9b620036fe53534710db2a3723cf0bda594741a50',
 ('.value', 'en'): 'debe043df97801053cb39b408b74e0de5bd19bd79652e5b70733df9796a48a7f',
 ('.value', 'ja'): 'a768110deb97a950cc1ce863d56211217ebee6f047667518e2d2e2248f8d328f',
 ('.state', 'en'): 'bdeb670d7beb74bd7e441d6b5490a5d4a367c74569a78f7ef0ffed2ebf090abb',
 ('.state', 'ja'): '09cd675fedcdf77effe08f9fbbf2c5478e78d2285fc3303a0d7cdacdcacf7738',
 ('.count', 'en'): 'debe043df97801053cb39b408b74e0de5bd19bd79652e5b70733df9796a48a7f',
 ('.count', 'ja'): 'a768110deb97a950cc1ce863d56211217ebee6f047667518e2d2e2248f8d328f'}
TRANSLATION_REVIEWS = {
    (DATASET, VERSION, DATASET + suffix, language): {
        "reviewer": REVIEWER,
        "reviewed_at": REVIEWED,
        "evidence_url": EVIDENCE,
        "translation_sha256": sha,
    }
    for (suffix, language), sha in DISPLAY_DIGESTS.items()
}
