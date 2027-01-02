"""Exact transcribed owner A/B staging decision; no public quality/language approval."""
import hashlib
import json
from pathlib import Path

KEY = ("demographics.estimates.archive1920", "1")
SOURCE = "000000090261"
REVIEWER = "AmirHosseinAlikhahMishamandani"
# Authenticated owner selection: 2027-01-02T00:37:58.826690Z.
REVIEWED = "2027-01-02"
EXPIRES = "2027-03-31"  # conservative administrative validity, not owner-requested
EVIDENCE_URL = "https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8295378847"
ZIP_SHA = "8e40871f2b25ec21b9ca89e7c32f8496d19ca77aeff4e3fe08726b41e8aeff56"
STAGE_SHA = "fadc0faae6280eaa7d9bc2b61273fc69faab19d4a02264f5baf288cfbf400376"
SEMANTIC_SHA = "ad048693dabc69a6118fd6a11e2a350f202cbac1388d0e455e1fdc7155dcc46d"
MAPPING_SHA = "a1d58ae4b913972aaa8308b262d18cb8ea7ead1cb24af7a90aa281823f539401"
SCOPE_SHA = "9a54edf5cb775216c5e8cda5be38fc2045f61acc01c9df9dc31400855ce18839"

# Canonical metadata only, no population values. Exact signed-off scope,
# not a regenerated approximation or caller-provided review.
_scope_bytes = Path(__file__).with_name("population_archive1920_rights_scope.json").read_bytes()
if hashlib.sha256(_scope_bytes).hexdigest() != SCOPE_SHA:
    raise ValueError("Changed trusted early archive rights scope")
RIGHTS_SCOPE = json.loads(_scope_bytes)

RIGHTS_REVIEWS = {KEY: {SOURCE: dict(
    status="approved", reviewer=REVIEWER, reviewed=REVIEWED, expires=EXPIRES,
    exceptions="cleared", evidence_url=EVIDENCE_URL, redistribution=True,
    adaptation=True, compatible=True, scope=RIGHTS_SCOPE)}}

PLAN_REVIEWS = {KEY: dict(
    contract="2.0.0", classification="official_candidate", manifest_sha256=STAGE_SHA,
    semantic_sha256=SEMANTIC_SHA, status="approved", reviewer=REVIEWER,
    evidence_url=EVIDENCE_URL, reviewed=REVIEWED, expires=EXPIRES,
    rationale=("Owner selected Reviewed and approve A and B for the exact private 1920–1971 "
               "archive: attributed reuse of 52 numeric facts in 第1表!D11:D62 only, original "
               "precision, exact original mapping and reference dates including 1945 November 1, "
               "five source-specific geographic partitions, historical corrections, six documented "
               "Yearbook scope differences and missing sex attributes. Private staging only; "
               "no C quality, D language, additional years, joins or comparisons."))}
