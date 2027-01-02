"""Exact C and twelve D owner attestations for 1872–1919 pre-census v1.

Assistant-transcribed authenticated response; no peer or expert review claimed.
Only the reviewed publication and EN/JA payload hashes.
"""
from .population_precensus_reviews import KEY, REVIEWER, STAGE_SHA, SEMANTIC_SHA

DATASET, VERSION = KEY
REVIEWED_AT = "2027-01-02T07:03:13.481527Z"
REVIEWED = "2027-01-02"
EXPIRES = "2027-03-31"  # administrative limit, not a new owner-specified date
EVIDENCE = "https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8301418903"
MANIFEST_SHA = "4e3eedbe572e79a36562380f56df69922ef11034a5e09a2a2f75fe0ae5fe6d30"
REGISTRY_SHA = "8085dec9c895d4a8e101cc07fb8090ca5723a56ee19ddcfa44a2a401a4d128cb"
QUALITY_TARGET_SHA = "77cd631e36ea1c2bdbb298d3f25fdafc331c79d1ff52d42affe04395324209c1"
TARGETS_SHA = "62d1ac58540c5250bc01a0ab207f8233903c8c67e05d6e6926b4e82853ac7279"
ZIP_SHA = "33a4faa92fe5e5db7adec6036b01d32588ef0eb64aebfc54bbe1a73723edaf74"

QUALITY_REVIEWS = {KEY: dict(
    contract="public-precensus1872-aggregate-1.0.0", status="approved",
    manifest_sha256=MANIFEST_SHA, semantic_sha256=SEMANTIC_SHA,
    staging_manifest_sha256=STAGE_SHA, reviewer=REVIEWER,
    evidence_url=EVIDENCE, reviewed=REVIEWED, expires=EXPIRES,
    rationale=("Assistant-transcribed authenticated owner selection Reviewed and approve C, EN and JA "
               "at 2027-01-02T07:03:13.481527Z in response to the scoped candidate question. "
               "C confirms exactly 48 selected original totals of Japanese nationals in historical "
               "Japan proper, original thousand-person precision, 1872 lunar reference, 1873 solar "
               "transition, 1899 reconstruction boundary, scope and territorial crosswalk limitations, "
               "attribution and provenance; 1920 and sex cells are diagnostic only; no cross-edition "
               "or automatic comparisons or joins. D covers exactly twelve EN/JA payloads. "
               "No independent expert, peer or translator credentials claimed; no authorization of "
               "ZH/KO, other cohorts or comparisons. Expiry no later than A/B."))}

# Each object/language is distinctly bound, even when wording is identical.
DISPLAY_DIGESTS = {('', 'en'): '29558247e3c200f16e7fc25b356ec340c4bc0e42e9420290f263e88d1fc47273',
 ('', 'ja'): 'e7ebd52e107f7118534d96f0074858ac15352616db4ab64948d00caf7a98c09c',
 ('.period', 'en'): 'fceb31d09585b70e58d0810e3b6b5b4dc3d022ae9c6ebf3bf856eb3cec53a751',
 ('.period', 'ja'): 'f23cbe23afffd165ba117c59495138a7e8624aa8fede376b0b0721d1057b3c56',
 ('.geography', 'en'): 'b6f1db5fe0c5491e3915e1e686d40ab2dc74a6056b50a16f2e97feb14e50c5ef',
 ('.geography', 'ja'): '81b5124004d4d16a0da11b233fbcd1c9a1be5fb0835dbcfc9a9d55a3a9d3d1fc',
 ('.value', 'en'): '29558247e3c200f16e7fc25b356ec340c4bc0e42e9420290f263e88d1fc47273',
 ('.value', 'ja'): 'e7ebd52e107f7118534d96f0074858ac15352616db4ab64948d00caf7a98c09c',
 ('.state', 'en'): '3c1a42967ec338681d8267531b3290203e7b87a8820542c199ba973c337faacc',
 ('.state', 'ja'): 'cd54c72abaed71996665aac815c34f0f4a1aadea090f7158fe8987eaef9d7217',
 ('.count', 'en'): '29558247e3c200f16e7fc25b356ec340c4bc0e42e9420290f263e88d1fc47273',
 ('.count', 'ja'): 'e7ebd52e107f7118534d96f0074858ac15352616db4ab64948d00caf7a98c09c'}
TRANSLATION_REVIEWS = {
    (DATASET, VERSION, DATASET + suffix, language): dict(
        reviewer=REVIEWER, reviewed_at=REVIEWED, evidence_url=EVIDENCE,
        translation_sha256=sha)
    for (suffix, language), sha in DISPLAY_DIGESTS.items()
}
