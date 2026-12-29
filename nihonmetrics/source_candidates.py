"""Metadata-only source discovery gate; never confers rights or release approval."""
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from jsonschema import Draft202012Validator, FormatChecker

from . import semantic
from .rights import require

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "sources/population"
SCHEMA = semantic.load_json(ROOT / "schema/source-candidate-v1.schema.json")
# Reuse only portable semantic definitions, not the release entry schema. A
# draft may cite display labels but must never pretend to have source hashes.
SCHEMA = {**SCHEMA, "$defs": {**SCHEMA["$defs"], **semantic.SCHEMA["$defs"]}}
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())
IDENTITIES = {
    "pop.census": ("demographics.census", "0003410380", {"population": ("count", "person", "人口")}),
    "pop.estimates": ("demographics.estimates", "0003448237", {"population": ("count", "person", "人口")}),
    "pop.vital": ("demographics.vital", "0003411561", {"births": ("count", "person", "出生数"),
                                                        "deaths": ("count", "person", "死亡数")}),
    "pop.life": ("demographics.life", "0003109558", {"expectancy": ("mean", "year", "平均余命(ex)")}),
}
PINS = semantic.load_json(DIRECTORY / "evidence-pins.json")


def semantic_scope(draft):
    """Bind source field mappings and measure definitions, not translation prose."""
    scope = {k: draft[k] for k in ("anchor_table", "row_grain", "missingness",
                                  "join_policy", "binding_blockers")}
    for section in ("fields", "indicators"):
        scope[section] = [{k: v for k, v in item.items() if k not in ("localized", "definition_ja")}
                          for item in draft[section]]
    return scope


def validate_candidate(record):
    errors = sorted(VALIDATOR.iter_errors(record), key=lambda e: str(e.path))
    require(not errors, "Candidate schema mismatch: " + (errors[0].message if errors else ""))
    legacy = record["legacy_id"]
    require(legacy in IDENTITIES, "Unknown candidate ID")
    dataset, anchor, expected_measures = IDENTITIES[legacy]
    require(record["dataset_id"] == dataset, "Candidate identity mismatch")
    evidence = record["evidence"]
    require(semantic.digest(evidence) == PINS[legacy]["evidence_sha256"], "Unpinned source evidence or scope")
    tables = semantic.index_unique(evidence["tables"], "id", "table")
    require(anchor in tables, "Missing verified anchor table")
    observed = []
    for table in tables.values():
        url = urlsplit(table["url"])
        query = parse_qs(url.query)
        key = "stat_infid" if table["kind"] == "file" else ("statdisp_id" if "statdisp_id" in query else "sid")
        require(url.scheme == "https" and url.netloc == "www.e-stat.go.jp"
                and query.get(key) == [table["id"]], "Table ID/URL mismatch")
        require(datetime.fromisoformat(table["published_jst"]).date().isoformat()
                <= record["reviewed_metadata_on"], "Future table publication")
        axis = table["axis"]
        periods = axis["observed_periods"]
        require(periods == sorted(set(periods)), "Invalid or duplicate time axis")
        require((axis["earliest"], axis["latest"]) == ((periods[0], periods[-1]) if periods
                else (None, None)), "Unverified range")
        require(not (set(periods) & {g["period"] for g in axis["gaps"]}), "Gap appears in observed axis")
        if table["kind"] == "db":
            require(periods and table["dimensions_ja"], "Missing database selector evidence")
        observed.extend(periods)
    require(evidence["observed_bounds"] == [min(observed), max(observed)], "Candidate bounds mismatch")
    for item in evidence["primary_sources"]:
        semantic.https(item["url"])
    require({item["language"] for item in evidence["primary_sources"]} >= {"en", "ja"},
            "Primary Japanese/English evidence missing")
    rights = evidence["rights"]
    require(rights["reviewed_metadata_on"] == record["reviewed_metadata_on"], "Rights research date mismatch")
    credits = semantic.index_unique(rights["attribution"], "table_id", "attribution")
    require(set(credits) == set(tables), "Missing table-specific attribution")
    for id_, attribution in credits.items():
        require(id_ in attribution["citation"] and tables[id_]["url"] in attribution["citation"]
                and record["publisher"] in attribution["citation"], "Attribution scope mismatch")
    for key in ("publisher_policy_url", "pdl_url", "portal_url", "api_terms_url",
                "api_credit_url", "exceptions_url"):
        semantic.https(rights[key])

    draft = record["semantic_draft"]
    require(draft["dataset_id"] == dataset and draft["anchor_table"] == anchor, "Semantic anchor mismatch")
    table = tables[anchor]
    fields = semantic.index_unique(draft["fields"], "id", "field")
    require(len({f["name"] for f in fields.values()}) == len(fields), "Duplicate field name")
    indicators = semantic.index_unique(draft["indicators"], "id", "indicator")
    require(set(indicators) == {dataset + ".indicator." + name for name in expected_measures}, "Unexpected indicator scope")
    allowed_labels = set(table["dimensions_ja"] + table["measures_ja"])
    objects = [(dataset, draft)] + list(fields.items()) + list(indicators.items())
    for ident, obj in objects:
        require(ident == dataset or ident.startswith(dataset + "."), "Foreign semantic ID")
        semantic.validate_localized(draft, ident, obj["definition_ja"], obj["localized"])
        for trans in obj["localized"].values():
            require(trans["state"] == "needs_review" and trans["review"] is None
                    and trans["provenance"]["method"] == "machine"
                    and trans["provenance"]["created_at"] == record["reviewed_metadata_on"]
                    and "human_review_required" in trans["flags"], "Translation must remain unreviewed draft")
    for field in fields.values():
        require(field["id"] == dataset + "." + field["name"].replace("_", ""), "Field ID/name mismatch")
        for column in field["source_columns"]:
            require(column["source_id"] == anchor and column["original_field"] == column["label_ja"]
                    and column["label_ja"] in allowed_labels, "Unverified source column/label")
    require(set(draft["row_grain"]) == {f["id"] for f in fields.values()
            if f["role"] in ("period", "geography", "dimension")}, "Invalid row grain")
    require(sum(f["role"] == "period" for f in fields.values()) == 1, "Period field required")
    require(sum(f["role"] == "geography" for f in fields.values()) == int("prefecture" in table["geography"]),
            "Geography field exceeds anchor scope or is missing")
    used = set()
    for name, (kind, unit, label) in expected_measures.items():
        indicator = indicators[dataset + ".indicator." + name]
        measure = indicator["measure"]
        require((measure["kind"], measure["unit"]) == (kind, unit), "Measure unit/kind mismatch")
        require((measure["denominator"] is None and measure["basis"] is None) if kind == "count"
                else (measure["denominator"] is not None and measure["denominator"]["unit"] == "person"
                      and measure["basis"] == "person-years / hypothetical survivors"),
                "Measure denominator mismatch")
        for key, role, expected_unit, dt in (
                ("value_field", "value", unit, "integer" if kind == "count" else "decimal"),
                ("state_field", "state", "dimensionless", "string")):
            field = fields.get(indicator[key])
            require(field is not None and field["id"] not in used
                    and (field["role"], field["unit"], field["datatype"]) == (role, expected_unit, dt)
                    and all(c["label_ja"] == label for c in field["source_columns"]),
                    "Indicator field or label mismatch")
            used.add(field["id"])
    require(used == {f["id"] for f in fields.values() if f["role"] in ("value", "state")},
            "Unbound value/state field")
    require(semantic.digest(semantic_scope(draft)) == PINS[legacy]["semantic_scope_sha256"],
            "Unpinned semantic scope")
    return record


def validate_directory(path=DIRECTORY):
    path = Path(path)
    names = {f.name for f in path.glob("*.json")}
    require(names == {legacy + ".json" for legacy in IDENTITIES} | {"evidence-pins.json"},
            "Missing or unexpected candidate records")
    require(semantic.load_json(path / "evidence-pins.json") == PINS, "Unknown evidence inventory")
    return [validate_candidate(semantic.load_json(path / (legacy + ".json"))) for legacy in IDENTITIES]
