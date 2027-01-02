"""Exact transcribed owner A/B staging decision; no public quality/language approval."""
import hashlib
import json
from pathlib import Path

KEY = ("demographics.estimates.precensus1872", "1")
SOURCE = "bureau-yearbook76-table2-1a"
REVIEWER = "AmirHosseinAlikhahMishamandani"
# Authenticated owner selection: 2027-01-02T02:46:51.068255Z.
REVIEWED = "2027-01-02"
EXPIRES = "2027-03-31"  # conservative administrative validity, not owner-requested
EVIDENCE_URL = "https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8300890818"
ZIP_SHA = "5549d5158b0dace10c6d832d3f7c84b4c23a6d08d257fc166007b18e92cc1ae4"
STAGE_SHA = "71833e392392b3021d2129c091b74b74166342854e2c40fd9b37b4e56daf8d55"
SEMANTIC_SHA = "86dd6bbef53397ca040ec2d77a16c3c79a25c6abc9241a4ac1ae6671a949720a"
MAPPING_SHA = "fb41cec97b53bba1d2421c64e51bafc363a9f6066208def52579b3b0c1d2b637"
SCOPE_SHA = "3397efd9efc7bfc5971ee9ee017a396138ae82fe0202eb8ab98fb6a2dfa1b5a4"
REGISTRY_SHA = "b7200b6fcf0e730146b7d03c0d540d941429b640491702ac0b3fef229a9bbc88"

_scope_bytes = Path(__file__).with_name("population_precensus_rights_scope.json").read_bytes()
if hashlib.sha256(_scope_bytes).hexdigest() != SCOPE_SHA:
    raise ValueError("Changed trusted pre-census rights scope")
RIGHTS_SCOPE = json.loads(_scope_bytes)

RIGHTS_REVIEWS = {KEY: {SOURCE: dict(
    status="approved", reviewer=REVIEWER, reviewed=REVIEWED, expires=EXPIRES,
    exceptions="cleared", evidence_url=EVIDENCE_URL, redistribution=True,
    adaptation=True, compatible=True, scope=RIGHTS_SCOPE)}}
PLAN_REVIEWS = {KEY: dict(
    contract="2.0.0", classification="official_candidate", manifest_sha256=STAGE_SHA,
    semantic_sha256=SEMANTIC_SHA, status="approved", reviewer=REVIEWER,
    evidence_url=EVIDENCE_URL, reviewed=REVIEWED, expires=EXPIRES,
    rationale=("Owner selected Reviewed and approve A and B for the exact private pre-census "
               "original-workbook candidate: attributed reuse of 48 factual numeric total cells "
               "y0201a00!C13:C37 and C54:C76 only, original thousand-person precision, Japanese "
               "nationals in historical Japan proper, original era/year, lunar 1872 reference, "
               "calendar reform and 1899 reconstruction boundary; 1920 January 1 QA only. "
               "Private staging only; no C quality, D language, other cells, joins or comparisons."))}
