"""Synthetic-only, exact observation-pair policy. No arithmetic or publication.

Core-controlled registries, mappings, reader and review inventory are trust
inputs; a consumer request is not. Never accept pre-normalized client rows.
"""
from dataclasses import dataclass
from datetime import date, datetime
from urllib.parse import urlsplit

from . import federation as f, observations as o, semantic as s
from .rights import fields, nonblank, require

VERSION = "1.0.0"
# No production or real human reviews. Only test harnesses inject mock evidence.
COMPARISON_REVIEWS = {}
PINS = (
    "dataset_id", "indicator_id", "semantic_schema_version", "semantic_version",
    "semantic_sha256", "data_version", "manifest_sha256", "source_id",
    "source_revision", "snapshot_sha256", "rights_scope_sha256", "mapping_sha256",
    "observation_id", "vintage_id",
)
GEO = ("geography_system", "geography_version", "geography_level", "geography_code")
TIME = ("calendar", "grain", "frequency", "period_basis")
PERIOD = ("period_id", "period_start", "period_end", "reference_date")
SHA_PINS = {k for k in PINS if k.endswith("_sha256")} | {"observation_id", "vintage_id", "batch_sha256"}


@dataclass(frozen=True)
class BatchInput:
    """Trusted source mapping and (only for unbound synthetic staging) raw bytes."""
    profile: dict
    raw: bytes | None = None


def pick(record, keys):
    return tuple(record[k] for k in keys)


def endpoint(records, observation_id):
    """Build an exact selector from previously normalized records, not approval."""
    matches = [r for r in records if r["observation_id"] == observation_id]
    require(len(matches) == 1, "Observation selector absent or ambiguous")
    return {k: matches[0][k] for k in PINS} | {"batch_sha256": s.digest(records)}


def replay(selector, batch, semantic_registry, release_registry, reader, scope):
    fields(selector, set(PINS) | {"batch_sha256"})
    require(type(batch) is BatchInput and type(batch.profile) is dict, "Missing trusted batch input")
    bound = scope == "synthetic_bound"
    require((selector["data_version"] is not None) == bound
            and (selector["manifest_sha256"] is not None) == bound,
            "Mixed or missing immutable release pin")
    for k, value in selector.items():
        if not bound and k in {"data_version", "manifest_sha256"}:
            continue
        require(nonblank(value), "Missing selector identity")
        if k in SHA_PINS:
            f.sha(value)
    if bound:
        require(batch.raw is None and release_registry is not None and callable(reader),
                "Bound requests must resolve immutable assets, not supplied raw rows")
        records = o.normalize_bound_release(release_registry, semantic_registry,
                    selector["dataset_id"], selector["data_version"], reader, batch.profile)
    else:
        require(type(batch.raw) is bytes and release_registry is None and reader is None,
                "Unbound synthetic staging needs raw bytes only")
        require(not any(b["dataset_id"] == selector["dataset_id"]
                        for b in semantic_registry["bindings"]),
                "Cannot downgrade a bound dataset to unbound staging")
        records = o.normalize(semantic_registry, batch.profile, batch.raw)
    require(endpoint(records, selector["observation_id"]) == selector,
            "Exact observation, vintage, mapping or batch pin mismatch")
    row = next(r for r in records if r["observation_id"] == selector["observation_id"])
    require(row["classification"] == "synthetic_staging" and row["state"] == "observed",
            "Only observed synthetic values may be compared")
    return row, records


def reference_anchor(row):
    """Only exact calendar boundary or stable within-period reference convention."""
    if row["period_basis"] == "interval":
        return ("interval",)
    ref, first, last = [date.fromisoformat(row[k]) for k in
                       ("reference_date", "period_start", "period_end")]
    if ref == last:
        return ("end",)
    if ref == first:
        return ("start",)
    if row["grain"] == "annual":
        return ("month-day", ref.month, ref.day)
    # Monthly/quarterly reference must have the same month offset and day.
    return ("offset-day", (ref.year-first.year)*12+ref.month-first.month, ref.day)


def temporal(left, right, records, entry, request):
    # Exact same batch, not merely the same source revision label.
    require(all(request["left"][k] == request["right"][k] for k in
                (set(PINS) | {"batch_sha256"}) - {"observation_id", "vintage_id"}),
            "Temporal comparison requires same series, mapping and release vintage")
    require(pick(left, GEO+TIME) == pick(right, GEO+TIME)
            and left["dimensions_json"] == right["dimensions_json"],
            "Temporal series geography, dimensions or time mismatch")
    time = entry["time"]
    require(time["grain"] != "irregular" and time["grain"] == time["frequency"],
            "Irregular cadence or frequency conversion unsupported")
    start, stop = [s.period_index(r["period_id"], time) for r in (left,right)]
    require(start < stop and left["period_end"] < right["period_start"],
            "Temporal endpoints must increase without overlap")
    require(not any(start < s.period_index(b["period"],time) <= stop
                    for b in entry["coverage"]["breaks"]), "Methodology break in interval")
    require(not any(g["geography"] == left["geography_code"]
                    and start <= s.period_index(g["period"],time) <= stop
                    for g in entry["coverage"]["gaps"]), "Coverage gap in interval")
    window = [r for r in records if r["indicator_id"] == left["indicator_id"]
              and pick(r,GEO) == pick(left,GEO) and r["dimensions_json"] == left["dimensions_json"]
              and start <= s.period_index(r["period_id"],time) <= stop]
    require([s.period_index(r["period_id"],time) for r in window] == list(range(start,stop+1)),
            "Incomplete temporal series")
    require(all(r["state"] == "observed" for r in window), "Non-observed value in temporal interval")
    require(all(reference_anchor(r) == reference_anchor(left) for r in window),
            "Incompatible point reference convention")


def cross_series(left, right, a, ai, b, bi):
    # v1 binding profile has no extra dimensional key. Do not infer equivalence
    # of arbitrary dimension codes even if their translated labels coincide.
    require(left["dataset_id"] != right["dataset_id"], "Distinct bound datasets required for join")
    s.require_compatible_join(a, ai, b, bi)
    require(a["definition_ja"] == b["definition_ja"] and a["missingness"] == b["missingness"],
            "Incompatible dataset scope or missingness semantics")
    require(pick(left, GEO+TIME+PERIOD) == pick(right, GEO+TIME+PERIOD),
            "Join requires exact geography and period/reference alignment")
    require(left["dimensions_json"] == right["dimensions_json"] == "{}",
            "Cross-series dimension mapping unsupported")
    require(left["released"] == right["released"], "Incompatible source release vintage")


def review(request, left, right):
    key = s.digest(request)
    evidence = COMPARISON_REVIEWS.get(key)
    require(type(evidence) is dict, "No trusted exact observation-pair review")
    fields(evidence, {"contract", "request_sha256", "classification", "status", "reviewer",
                      "evidence_url", "reviewed", "expires", "rationale"})
    require(evidence["contract"] == VERSION and evidence["request_sha256"] == key
            and evidence["classification"] == "synthetic_fixture" and evidence["status"] == "approved"
            and all(nonblank(evidence[k]) for k in ("reviewer","evidence_url","reviewed","expires","rationale")),
            "Incomplete or incompatible comparison review")
    s.https(evidence["evidence_url"])
    require(urlsplit(evidence["evidence_url"]).hostname.endswith(".example.invalid"),
            "Only fictional review evidence supported")
    for k in ("reviewed","expires"):
        o.day(evidence[k])
    reviewed, expires = [date.fromisoformat(evidence[k]) for k in ("reviewed","expires")]
    retrieved = max(datetime.strptime(r["retrieved"],s.UTC_RETRIEVAL).date() for r in (left,right))
    require(retrieved <= reviewed <= s.date_today() < expires and (expires-reviewed).days <= 365,
            "Stale or inconsistent comparison review")
    return s.digest(evidence)


def evaluate(request, semantic_registry, left_input, right_input, *, release_registry=None, reader=None):
    """Return an exact synthetic pair after replay, compatibility and review.

    Raises on any failure, with no partial result. Neither metadata-only
    check_join nor a client-provided approval is sufficient. No real joins,
    arithmetic, publication, interpolation, conversion, or new release.
    """
    fields(request, {"contract","scope","operation","alignment","left","right"})
    require(request["contract"] == VERSION and request["alignment"] == "exact"
            and request["scope"] in ("synthetic_bound","synthetic_staging")
            and request["operation"] in ("temporal","join"), "Unsupported comparison request")
    require(request["operation"] != "join" or request["scope"] == "synthetic_bound",
            "Cross-series join requires immutable bound releases")
    entries, _ = s.validate_registry(semantic_registry)
    left, records = replay(request["left"], left_input, semantic_registry, release_registry, reader, request["scope"])
    right, _ = replay(request["right"], right_input, semantic_registry, release_registry, reader, request["scope"])
    a, b = [entries[(r["dataset_id"],r["semantic_version"])] for r in (left,right)]
    if request["operation"] == "temporal":
        temporal(left,right,records,a,request)
    else:
        ai, bi = [next(i for i in e["indicators"] if i["id"] == r["indicator_id"])
                  for e,r in ((a,left),(b,right))]
        cross_series(left,right,a,ai,b,bi)
    evidence_sha = review(request,left,right)
    return dict(contract=VERSION, scope=request["scope"], operation=request["operation"],
                request_sha256=s.digest(request), review_sha256=evidence_sha,
                publication=False, left=left, right=right)
