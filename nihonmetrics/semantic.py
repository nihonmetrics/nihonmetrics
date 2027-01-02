"""Portable semantic registry v2. Structural evidence is not publication approval."""
from copy import deepcopy
import hashlib
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker

from .rights import require

VERSION = "2.0.0"
STAGING_VERSION = "2.1.0"
MULTISOURCE_VERSION = "2.2.0"
MULTISOURCE_BINDING = "2.0.0"
BINDING_PROFILE = "1.0.0"
SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schema/semantic-registry-v2.schema.json"
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())
STAGING_VALIDATOR = Draft202012Validator(
    json.loads(SCHEMA_PATH.with_name("semantic-registry-v2.1.schema.json").read_text(encoding="utf-8")),
    format_checker=FormatChecker())
# Same entry language as v2.1, separate envelope and binding profile.
# Release bindings live in the independently verified v2 release registry.
MULTISOURCE_SCHEMA = deepcopy(STAGING_VALIDATOR.schema)
MULTISOURCE_SCHEMA["title"] = "NihonMetrics semantic registry v2.2 (multi-source staging)"
MULTISOURCE_SCHEMA["properties"]["schema_version"]["const"] = MULTISOURCE_VERSION
MULTISOURCE_SCHEMA["properties"]["binding_profile"]["const"] = MULTISOURCE_BINDING
MULTISOURCE_VALIDATOR = Draft202012Validator(MULTISOURCE_SCHEMA, format_checker=FormatChecker())
STATES = ["observed", "missing", "unknown", "suppressed", "not_available", "not_applicable"]
# Core-controlled review inventories. Exact reviewed display targets only.
from .population_public_reviews import TRANSLATION_REVIEWS as ORIGINAL_TRANSLATION_REVIEWS
from .population_history_public_reviews import TRANSLATION_REVIEWS as HISTORICAL_TRANSLATION_REVIEWS
from .population_censusbase2025_public_reviews import TRANSLATION_REVIEWS as CENSUSBASE_TRANSLATION_REVIEWS
from .population_precensus_public_reviews import TRANSLATION_REVIEWS as PRECENSUS_TRANSLATION_REVIEWS
TRANSLATION_REVIEWS = {**ORIGINAL_TRANSLATION_REVIEWS, **HISTORICAL_TRANSLATION_REVIEWS, **CENSUSBASE_TRANSLATION_REVIEWS, **PRECENSUS_TRANSLATION_REVIEWS}
JOIN_REVIEWS = {}
COUNTS = {"count", "person", "establishment", "transaction"}
MEASURES = {
    "count": COUNTS, "amount": {"JPY"}, "mean": {"JPY/person", "JPY/establishment", "JPY/transaction"},
    "rate": {"percent", "per1000"}, "index": {"index"},
}
UNITS = set().union(*MEASURES.values()) | {"period", "code", "dimensionless"}
UTC_RETRIEVAL = "%Y-%m-%dT%H:%M:%SZ"


def digest(obj):
    data = (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def load_json(path):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "Duplicate JSON object key")
        return result
    def invalid_constant(value):
        raise ValueError("Invalid JSON constant: "+value)
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_constant=invalid_constant)


def https(url):
    parts = urlsplit(url)
    require(parts.scheme == "https" and parts.hostname and parts.username is None
            and not any(c.isspace() for c in url), "Invalid evidence/source URL")


def index_unique(items, key, what):
    result = {}
    for item in items:
        ident = item[key]
        require(ident not in result, "Duplicate " + what + " ID")
        result[ident] = item
    return result


def date_today():
    return datetime.now(timezone.utc).date()


def period_index(period, time):
    require(isinstance(period, str), "Invalid period type")
    grain = time["grain"]
    if grain == "irregular":
        pieces = period.split("/")
        require(len(pieces) == (1 if time["period_basis"] == "point" else 2)
                and all(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", p) for p in pieces),
                "Invalid explicit irregular period")
        dates = [date.fromisoformat(p).toordinal() for p in pieces]
        require(dates[0] <= dates[-1], "Reversed irregular interval")
        return dates[0], dates[-1]
    if grain == "annual":
        require(re.fullmatch(r"[0-9]{4}", period) and 1 <= int(period) <= 9999, "Invalid annual period")
        return int(period)
    if grain == "quarterly":
        require(re.fullmatch(r"[0-9]{4}-Q[1-4]", period) and int(period[:4]) > 0, "Invalid quarter")
        return int(period[:4])*4 + int(period[-1])-1
    if grain == "monthly":
        require(re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", period) and int(period[:4]) > 0,
                "Invalid monthly period")
        return int(period[:4])*12 + int(period[5:])-1
    require(grain == "daily" and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", period), "Invalid day")
    return date.fromisoformat(period).toordinal()


def validate_localized(entry, object_id, definition, localized):
    for language, translation in localized.items():
        provenance = translation["provenance"]
        require(provenance["source_definition_sha256"] == digest(definition),
                "Translation bound to different definition")
        created = date.fromisoformat(provenance["created_at"])
        require(created <= date_today(), "Future translation provenance")
        if language == "ja":
            require(translation["definition"] == definition, "Japanese definition is authoritative")
        require((entry["classification"] == "synthetic") == (provenance["method"] == "synthetic"),
                "Synthetic translation classification mismatch")
        if translation["state"] != "verified":
            require(translation["review"] is None, "Draft cannot assert human verification")
            require(translation["state"] != "needs_review" or translation["flags"],
                    "Needs-review translation lacks flags")
            continue
        require(entry["classification"] != "synthetic" and provenance["method"] != "synthetic",
                "Synthetic translation cannot claim verification")
        review = translation["review"]
        require(review is not None and not translation["flags"], "Verification needs evidence and cleared flags")
        require(created <= date.fromisoformat(review["reviewed_at"]) <= date_today(), "Invalid review date")
        https(review["evidence_url"])
        payload = {k:v for k,v in translation.items() if k != "review"}
        require(review["translation_sha256"] == digest(payload), "Review does not bind translation")
        key = (entry["dataset_id"], entry["semantic_version"], object_id, language)
        require(TRANSLATION_REVIEWS.get(key) == review, "Untrusted human translation review")


def validate_entry(entry):
    dataset = entry["dataset_id"]
    synthetic = entry["classification"] == "synthetic"
    prefix = ("mock." if synthetic else "") + entry["domain"] + "."
    require(dataset.startswith(prefix) and (synthetic or entry["domain"] != "mock"), "Dataset/domain classification mismatch")
    validate_localized(entry, dataset, entry["definition_ja"], entry["localized"])
    sources = index_unique(entry["sources"], "id", "source")
    for source in sources.values():
        https(source["source_url"])
        retrieved = datetime.strptime(source["retrieved"], UTC_RETRIEVAL).date()
        require(date.fromisoformat(source["released"]) <= retrieved <= date_today(), "Invalid source dates")
        require(not synthetic or source["source_url"].split("/")[2].endswith(".example.invalid"),
                "Synthetic source must use fictional host")
    geography, time, coverage = (entry[k] for k in ("geography", "time", "coverage"))
    require(time["frequency"] == time["grain"], "Time grain/frequency mismatch")
    require(time["calendar"] != "japan_fiscal" or time["grain"] in {"annual","quarterly"},
            "Unsupported fiscal period grain")
    start, end = (period_index(coverage[k], time) for k in ("earliest", "latest"))
    require(start <= end, "Reversed coverage")
    seen = set()
    for gap in coverage["gaps"]:
        pos = period_index(gap["period"], time)
        key = (gap["period"], gap["geography"])
        require(start <= pos <= end and gap["geography"] in geography["codes"] and key not in seen,
                "Invalid or duplicate coverage gap")
        seen.add(key)
    seen_breaks = set()
    for item in coverage["breaks"]:
        pos = period_index(item["period"], time)
        require(start <= pos <= end and pos not in seen_breaks, "Invalid or duplicate methodology break")
        seen_breaks.add(pos)

    field_map = index_unique(entry["fields"], "id", "field")
    indicator_map = index_unique(entry["indicators"], "id", "indicator")
    require(not set(field_map) & set(indicator_map), "Field and indicator IDs collide")
    require(len({f["name"] for f in field_map.values()}) == len(field_map), "Duplicate field name")
    for field in field_map.values():
        require(field["id"] == dataset+"."+field["name"], "Field ID/name mismatch")
        require(field["unit"] in UNITS, "Unsupported unit")
        mapped = set()
        for col in field["source_columns"]:
            require(col["source_id"] in sources, "Unregistered source column")
            key = (col["source_id"], col["original_field"])
            require(key not in mapped, "Duplicate source column mapping")
            mapped.add(key)
        if field["role"] in {"period", "geography", "state"}:
            require(field["datatype"] == "string" and field["unit"] ==
                    ("period" if field["role"] == "period" else "code"), "Invalid key/status datatype or unit")
        validate_localized(entry, field["id"], field["definition_ja"], field["localized"])

    key_fields = {f["id"] for f in field_map.values() if f["role"] in {"period", "geography", "dimension"}}
    require(set(entry["row_grain"]) == key_fields and
            all(sum(f["role"] == role for f in field_map.values()) == 1 for role in ("period","geography")),
            "Invalid observation grain")
    used = set()
    for indicator in indicator_map.values():
        require(indicator["id"].startswith(dataset+".") and indicator["id"].count(".") == dataset.count(".")+1,
                "Indicator ID outside dataset")
        value, state = (field_map.get(indicator[k]) for k in ("value_field","state_field"))
        require(value and state and value["role"] == "value" and state["role"] == "state"
                and value["id"] not in used and state["id"] not in used, "Indicator field mapping mismatch")
        used.update((value["id"], state["id"]))
        measure = indicator["measure"]
        kind, unit, denom = (measure[k] for k in ("kind","unit","denominator"))
        require(unit == value["unit"] and unit in MEASURES[kind], "Incompatible measure unit")
        require(value["datatype"] in {"integer","decimal"} and
                (kind != "count" or value["datatype"] == "integer"), "Incompatible measure datatype")
        require((kind in {"mean","rate"}) == (denom is not None), "Invalid measure denominator")
        require((kind == "index") == (measure["basis"] is not None), "Invalid index base")
        if denom:
            require(denom["unit"] in COUNTS and (kind != "mean" or unit.split("/")[1] == denom["unit"]),
                    "Incompatible denominator unit")
        validate_localized(entry, indicator["id"], indicator["definition_ja"], indicator["localized"])
    require(used == set(field_map)-key_fields, "Unbound value or status field")


def meaning(entry):
    """Identity-bearing definitions. Versioned provenance/labels do not change meaning."""
    return {
        "dataset": [entry[k] for k in ("domain","classification","definition_ja","geography","time","row_grain","missingness")],
        "fields": sorted([{k:f[k] for k in ("id","name","role","datatype","unit","definition_ja")}
                          for f in entry["fields"]],key=lambda x:x["id"]),
        "indicators": sorted([{k:i[k] for k in ("id","value_field","state_field","definition_ja","measure")}
                             for i in entry["indicators"]],key=lambda x:x["id"]),
    }


def validate_registry(registry, previous=None):
    validator = STAGING_VALIDATOR if isinstance(registry, dict) and registry.get("schema_version") == STAGING_VERSION else VALIDATOR
    return _validate_registry(registry, validator, previous, validate_registry)


def validate_multisource_registry(registry, previous=None):
    """V2.2 metadata only; official staging requires the separate rights/plan gate."""
    return _validate_registry(registry, MULTISOURCE_VALIDATOR, previous, validate_multisource_registry)


def _validate_registry(registry, validator, previous, recurse):
    errors = sorted(validator.iter_errors(registry), key=lambda e: str(list(e.absolute_path)))
    require(not errors, "Semantic schema mismatch: "+(errors[0].message if errors else ""))
    entries, bindings = {}, {}
    all_ids, source_history, source_identity = {}, {}, {}
    for entry in registry["entries"]:
        validate_entry(entry)
        require(registry["schema_version"] != STAGING_VERSION or entry["classification"] == "synthetic",
                "v2.1 is synthetic staging only")
        dataset, version = entry["dataset_id"], entry["semantic_version"]
        key = (dataset, version)
        require(key not in entries, "Duplicate semantic version")
        for ident in [dataset] + [f["id"] for f in entry["fields"]] + [i["id"] for i in entry["indicators"]]:
            require(all_ids.setdefault(ident, dataset) == dataset, "Stable ID collision across datasets")
        if version == "1":
            require(entry["previous_sha256"] is None, "First semantic version has predecessor")
        else:
            parent = entries.get((dataset,str(int(version)-1)))
            require(parent and entry["previous_sha256"] == digest(parent), "Missing or mismatched semantic predecessor")
            require(meaning(parent) == meaning(entry), "Breaking semantic change requires new dataset/IDs")
            time = entry["time"]
            require(period_index(entry["coverage"]["earliest"],time) <= period_index(parent["coverage"]["earliest"],time)
                    and period_index(entry["coverage"]["latest"],time) >= period_index(parent["coverage"]["latest"],time),
                    "Historical coverage shrank")
            old_sources = {(s["id"],s["revision"]):s for s in parent["sources"]}
            for source in entry["sources"]:
                old = old_sources.get((source["id"],source["revision"]))
                require(old is None or old["snapshot_sha256"] == source["snapshot_sha256"],
                        "Source revision silently changed bytes")
        for source in entry["sources"]:
            identity = (dataset,source["id"])
            edition = identity+(source["revision"],)
            require(source_identity.setdefault(identity,(source["publisher"],source["table_id"]))
                    == (source["publisher"],source["table_id"]), "Source identity changed")
            require(source_history.setdefault(edition,source["snapshot_sha256"]) == source["snapshot_sha256"],
                    "Source revision silently changed bytes")
        entries[key] = entry
    for item in registry["bindings"]:
        key = item["dataset_id"], item["data_version"]
        require(key not in bindings, "Duplicate release binding")
        entry = entries.get((key[0], item["semantic_version"]))
        require(entry and digest(entry) == item["semantic_sha256"], "Unknown semantic version/hash")
        require(entry["classification"] == "synthetic", "Official release bindings are not enabled")
        bindings[key] = item
    if previous is not None:
        require(previous["schema_version"] == registry["schema_version"],
                "Registry schema migration requires explicit separate registry")
        old_entries, old_bindings = recurse(previous)
        require(all(entries.get(k) == v for k,v in old_entries.items()), "Immutable semantic history changed")
        require(all(bindings.get(k) == v for k,v in old_bindings.items()), "Immutable release binding changed")
    return entries, bindings


def validate_observations(entry, rows):
    """Check canonical row shape and meaning; observations.py adds inventory/lineage QA."""
    require(entry["classification"] == "synthetic", "Official observation validation not enabled")
    _validate_observations(entry, rows)


def _validate_observations(entry, rows):
    """Shared internal physical checks; admission is owned by the caller's gate."""
    fields = {f["id"]: f for f in entry["fields"]}
    names = {f["name"] for f in fields.values()}
    keys = [fields[k]["name"] for k in entry["row_grain"]]
    period = next(f["name"] for f in fields.values() if f["role"] == "period")
    geography = next(f["name"] for f in fields.values() if f["role"] == "geography")
    time, coverage = entry["time"], entry["coverage"]
    start, end = (period_index(coverage[k], time) for k in ("earliest","latest"))
    gaps = {(g["period"],g["geography"]) for g in coverage["gaps"]}
    seen = set()
    require(type(rows) is list and rows, "No observations")
    for row in rows:
        require(type(row) is dict and row.keys() == names, "Observation fields mismatch")
        require(start <= period_index(row[period], time) <= end and isinstance(row[geography],str) and row[geography] in entry["geography"]["codes"]
                and (row[period],row[geography]) not in gaps, "Observation outside coverage/geography")
        for field in fields.values():
            value = row[field["name"]]
            if value is None and field["role"] == "value":
                continue
            dtype = field["datatype"]
            valid = ((dtype == "integer" and type(value) is int and -2**63 <= value < 2**63)
                     or (dtype == "string" and isinstance(value,str) and bool(value.strip()))
                     or (dtype == "boolean" and type(value) is bool)
                     or (dtype == "decimal" and isinstance(value,str)
                         and re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", value) is not None))
            require(valid, "Observation datatype mismatch")
        key = tuple(row[k] for k in keys)
        require(key not in seen, "Duplicate observation key")
        seen.add(key)
        for indicator in entry["indicators"]:
            value, state = (row[fields[indicator[k]]["name"]] for k in ("value_field","state_field"))
            require(state in STATES and ((state == "observed") == (value is not None)),
                    "Observed zero and missing/suppression must remain distinct")
            if value is not None and indicator["measure"]["kind"] == "count":
                require(value >= 0, "Negative count")


def require_compatible_join(a, ai, b, bi):
    """Strict metadata compatibility only; no review or observation authorization."""
    def types(entry, indicator):
        by_id = {f["id"]:f for f in entry["fields"]}
        return [tuple(by_id[indicator[k]][p] for p in ("datatype","unit","definition_ja"))
                for k in ("value_field","state_field")]
    require(ai["definition_ja"] == bi["definition_ja"] and ai["measure"] == bi["measure"]
            and types(a,ai) == types(b,bi),
            "Incompatible measure, unit, denominator or methodology")
    def grain_signature(e):
        by_id = {f["id"]:f for f in e["fields"]}
        return [tuple(by_id[k][p] for p in ("name","role","datatype","unit","definition_ja"))
                for k in e["row_grain"]]
    require(a["geography"] == b["geography"] and a["time"] == b["time"]
            and grain_signature(a) == grain_signature(b), "Incompatible geography/time/row grain")
    require(a["coverage"] == b["coverage"] and not a["coverage"]["breaks"], "Incompatible coverage or revision break")


def check_join(registry, left, right):
    """Review gate for exact semantic pair, never performs a data join."""
    entries, _ = validate_registry(registry)
    pair = []
    for dataset, version, indicator_id in (left, right):
        entry = entries.get((dataset,version))
        require(entry is not None, "Unknown join endpoint/version")
        indicator = next((i for i in entry["indicators"] if i["id"] == indicator_id),None)
        require(indicator is not None, "Unknown join indicator")
        pair.append((entry,indicator))
    (a, ai), (b, bi) = pair
    require(left != right and a["classification"] == b["classification"], "Invalid comparison classification")
    require_compatible_join(a, ai, b, bi)
    evidence = JOIN_REVIEWS.get((left,right))
    expected = [digest(a),digest(b)]
    require(type(evidence) is dict and evidence.get("semantic_sha256") == expected
            and evidence.get("status") == "approved" and isinstance(evidence.get("reviewer"),str)
            and bool(evidence["reviewer"].strip()) and isinstance(evidence.get("evidence_url"),str),
            "No trusted exact join review")
    https(evidence["evidence_url"])
    review_day = date.fromisoformat(evidence["reviewed_at"])
    latest_source = max(datetime.strptime(source["retrieved"],UTC_RETRIEVAL).date()
                        for entry in (a,b) for source in entry["sources"])
    require(latest_source <= review_day <= date_today(), "Invalid join review date")
