"""Exact transcribed 2025 owner A/B staging decision; not public or language review."""
import hashlib
import json
from pathlib import Path

KEY = ("demographics.estimates.censusbase2025", "1")
SOURCE = "000040526742"
REVIEWER = "AmirHosseinAlikhahMishamandani"
# Authenticated owner selection: 2027-01-02T01:01:34.977897Z.
REVIEWED = "2027-01-02"
EXPIRES = "2027-03-31"  # conservative administrative validity, not owner-requested
EVIDENCE_URL = "https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8295840600"
ZIP_SHA = "67b4a8aabdcf3b3fc83374eea86fb7384f7f2c6f78e8f1cf37514cf808780932"
STAGE_SHA = "652e62535bc6c0a0d1f9deaa2070d68d78d410e671e663ee2218410e4ffc8d94"
SEMANTIC_SHA = "23ac96e5919429fb5daaa3f750b996c8c0bcc0df8263383b03df7fb57839eb14"
MAPPING_SHA = "e9bb485610c919085801ad9b413bed2bbd31e42a5e196d33a26b524d246a8f9f"
SCOPE_SHA = "7555456493aa019cbb0fe032e0a7d4b2b6eb08ead95edb12cd8cc166c157b78d"
_scope_bytes = Path(__file__).with_name("population_censusbase2025_rights_scope.json").read_bytes()
if hashlib.sha256(_scope_bytes).hexdigest() != SCOPE_SHA:
    raise ValueError("Changed trusted 2025 Census-base rights scope")
RIGHTS_SCOPE = json.loads(_scope_bytes)

RIGHTS_REVIEWS = {KEY: {SOURCE: dict(
    status="approved", reviewer=REVIEWER, reviewed=REVIEWED, expires=EXPIRES,
    exceptions="cleared", evidence_url=EVIDENCE_URL, redistribution=True,
    adaptation=True, compatible=True, scope=RIGHTS_SCOPE)}}
PLAN_REVIEWS = {KEY: dict(
    contract="2.0.0", classification="official_candidate", manifest_sha256=STAGE_SHA,
    semantic_sha256=SEMANTIC_SHA, status="approved", reviewer=REVIEWER,
    evidence_url=EVIDENCE_URL, reviewed=REVIEWED, expires=EXPIRES,
    rationale=("Owner selected Reviewed and approve A and B for exactly the private annual 2025 "
               "Census-base candidate: attributed reuse of J19 only, original scope/date, new final "
               "Census base with further apportionment, thousand-person rounding, no provisional or "
               "monthly substitution, no exact enumeration substitution or cross-edition comparison. "
               "Private staging only; no C quality, D language, joins, or additional years."))}
