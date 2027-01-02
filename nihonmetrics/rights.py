"""Offline rights preflight. Only core maintainers can add audited decisions."""
import re
from datetime import date, datetime, timezone
from urllib.parse import urlsplit

# Keyed by (canonical dataset ID, immutable version). Exact scoped decisions only.
from .population_total_reviews import RIGHTS_REVIEWS as TOTAL_REVIEWS
from .population_history_reviews import RIGHTS_REVIEWS as HISTORY_REVIEWS
from .population_history_correction_reviews import RIGHTS_REVIEWS as CORRECTED_HISTORY_REVIEWS
from .population_archive1920_reviews import RIGHTS_REVIEWS as EARLY_ARCHIVE_RIGHTS_REVIEWS
from .population_censusbase2025_reviews import RIGHTS_REVIEWS as CENSUSBASE_2025_RIGHTS_REVIEWS
from .population_precensus_reviews import RIGHTS_REVIEWS as PRECENSUS_RIGHTS_REVIEWS

# Distinct dataset IDs; one reviewed cohort never inherits another's decision.
REVIEWS = TOTAL_REVIEWS | HISTORY_REVIEWS | CORRECTED_HISTORY_REVIEWS | EARLY_ARCHIVE_RIGHTS_REVIEWS | CENSUSBASE_2025_RIGHTS_REVIEWS | PRECENSUS_RIGHTS_REVIEWS
SCOPE = {
    "publisher", "table_id", "source_url", "revision", "released", "retrieved",
    "snapshot_sha256", "coverage", "gaps", "terms_url", "terms_revision",
    "terms_sha256", "license", "citation", "transformation", "route", "api_credit",
}
DECISION = {
    "status", "reviewer", "reviewed", "expires", "exceptions", "evidence_url",
    "redistribution", "adaptation", "compatible", "scope",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, expected):
    require(type(obj) is dict and obj.keys() == expected, "Missing or unexpected fields")


def nonblank(value):
    return isinstance(value, str) and value.strip() and value == value.strip()


def check_source(source, review, today):
    fields(source, SCOPE)
    fields(review, DECISION)
    require(review["status"] == "approved" and review["exceptions"] == "cleared"
            and all(review[k] is True for k in ("redistribution", "adaptation", "compatible")),
            "Unapproved rights, exception or combination")
    require(all(nonblank(review[k]) for k in ("reviewer", "reviewed", "expires", "evidence_url")),
            "Incomplete review evidence")
    require(all(nonblank(source[k]) for k in SCOPE - {"api_credit"}),
            "Incomplete rights or attribution")
    require(source == review["scope"], "Source differs from audited scope")
    require(source["license"] in {"PDL-1.0", "e-Stat-GJSTU-2.0"},
            "Unsupported data terms")
    require((source["route"] == "download" and source["api_credit"] is None)
            or (source["route"] == "api" and nonblank(source["api_credit"])),
            "Invalid access route or API credit")
    for url in (source["source_url"], source["terms_url"], review["evidence_url"]):
        parts = urlsplit(url)
        require(parts.scheme == "https" and parts.hostname and parts.username is None
                and not any(c.isspace() for c in url), "Invalid evidence URL")
    for key in ("snapshot_sha256", "terms_sha256"):
        require(re.fullmatch("[a-f0-9]{64}", source[key]), "Invalid SHA-256")
    retrieved = datetime.strptime(source["retrieved"], "%Y-%m-%dT%H:%M:%SZ").date()
    reviewed = date.fromisoformat(review["reviewed"])
    expires = date.fromisoformat(review["expires"])
    require(date.fromisoformat(source["released"]) <= retrieved <= reviewed <= today < expires
            and (expires - reviewed).days <= 365, "Stale or inconsistent review dates")


def check_rights(candidate):
    """Match every contribution against a separately controlled release review."""
    fields(candidate, {"dataset_id", "version", "sources"})
    key = candidate["dataset_id"], candidate["version"]
    require(all(nonblank(x) for x in key), "Missing release identity")
    reviews = REVIEWS.get(key)
    sources = candidate["sources"]
    require(type(sources) is dict and sources and type(reviews) is dict
            and sources.keys() == reviews.keys(), "No exact audited source inventory")
    today = datetime.now(timezone.utc).date()
    for name, source in sources.items():
        require(nonblank(name), "Empty source ID")
        check_source(source, reviews[name], today)
