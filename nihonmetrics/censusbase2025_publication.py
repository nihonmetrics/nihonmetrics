"""Dedicated single annual 2025 Census-base profile. Private preparation is not admission.

Only the exact A/B-approved J19 rounded fact is selected. The distinct exact
Census enumeration and old-base monthly/preliminary estimates are never assets.
"""
import argparse
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path

import pyarrow as pa

from . import federation as f, historical_publication as hp, multisource as m
from . import observations as o, population_censusbase2025 as a, publication as p
from . import population_censusbase2025_reviews as r, rights, semantic as s
from .rights import fields, require

CONTRACT = "public-censusbase2025-aggregate-1.0.0"
DATASET, VERSION = r.KEY
BASE_URI = "https://github.com/nihonmetrics/demographics/releases/download/population-censusbase-2025-v1/"
STAGE_SHA, SEMANTIC_SHA, MAPPING_SHA, SCOPE_SHA = r.STAGE_SHA, r.SEMANTIC_SHA, r.MAPPING_SHA, r.SCOPE_SHA
EXTRA = ("original_reference_label", "observation_type", "methodology_boundary", "segment_id")
COLUMNS = p.COLUMNS + EXTRA
SCHEMA = pa.schema(list(p.SCHEMA) + [pa.field(k, pa.string(), nullable=False) for k in EXTRA])
POLICY = dict(automatic_comparisons=False, cross_boundary_comparisons=False,
              cross_series_comparisons=False, cross_edition_comparisons=False,
              joins=[], display_points_only=True)
LANGUAGE_POLICY = dict(review_required_languages=["en", "ja"], fallback_language="en",
                       unreviewed_languages=["zh", "ko"], require_fallback_notice=True)
# A notice is not a revised release, a date forecast, or a comparison permission.
# Keep it distinct from the approved staging facts and mapping.
REVISION_NOTICE = dict(source_url="https://www.stat.go.jp/data/jinsui/pdf/202612.pdf#page=2",
                       publication_period="2026-12", product="monthly_first_day_population",
                       first_period="2020-11", last_period="2025-09",
                       status="announced_in_bulletin_not_admitted", correction_release_date=None)
MANIFEST_FIELDS = {"contract", "dataset_id", "version", "semantic", "semantic_sha256",
    "staging_manifest_sha256", "staging_plan_review_sha256", "rights_review_sha256",
    "private_staging_evidence", "display_targets", "source_mapping", "boundaries",
    "comparison_policy", "language_policy", "revision_notice", "artifacts"}


def annotations():
    return dict(original_reference_label=a.DATE_TOKEN,
                observation_type="rounded_final_census_base_benchmark",
                methodology_boundary="new_census_base",
                segment_id="censusbase-2025-only")


def boundary_inventory(entry):
    return [dict(period_id="2025", reference_date="2025-10-01", geography_code=a.p.GEO,
                 reason=entry["coverage"]["breaks"][0]["reason"], **annotations())]


def profile(entry, stage, mapping):
    """Independent exact identity and stage pins, not caller-supplied approval."""
    require(entry["dataset_id"] == stage["dataset_id"] == DATASET
            and entry["semantic_version"] == stage["semantic_version"] == stage["version"] == VERSION
            and entry["classification"] == stage["classification"] == "official_candidate"
            and stage["previous_sha256"] is None and stage["publication_enabled"] is False
            and stage["overlaps"] == {} and stage["dependencies"] == m.DEPENDENCIES
            and s.digest(stage) == STAGE_SHA and s.digest(entry) == stage["semantic_sha256"] == SEMANTIC_SHA,
            "Unsupported or changed exact 2025 Census-base stage/semantic profile")
    require(hp.exact(entry["geography"], dict(system="nihonmetrics.jp",
            version="candidate-2025-census-base-v1", level="national", codes=[a.p.GEO]))
            and hp.exact(entry["time"], dict(calendar="gregorian", frequency="annual",
                                           grain="annual", period_basis="point"))
            and len(entry["fields"]) == 4
            and {x["role"] for x in entry["fields"]} == {"period", "geography", "state", "value"}
            and len(entry["indicators"]) == 1 and entry["indicators"][0]["id"] == a.INDICATOR,
            "Unsupported 2025 Census-base grain or geography")
    ind = entry["indicators"][0]
    require(ind["measure"]["kind"] == "count" and ind["measure"]["unit"] == "person"
            and ind["measure"]["basis"] is None and ind["measure"]["denominator"] is None
            and next(x for x in entry["fields"] if x["id"] == ind["value_field"])["datatype"] == "integer",
            "Unsupported 2025 Census-base measure")
    require(len(entry["sources"]) == 1 and entry["sources"][0]["id"] == a.SOURCE,
            "Unsupported 2025 Census-base source inventory")
    source = entry["sources"][0]
    require(source["table_id"] == a.SOURCE and source["source_url"] == a.URL
            and source["revision"] == a.EDITION.revision and source["released"] == a.EDITION.released
            and source["retrieved"] == a.EDITION.retrieved and source["snapshot_sha256"] == a.EDITION.sha256,
            "Changed 2025 Census-base source edition")
    periods, series, expected = m.inventory(entry, stage["coverage"])
    require(hp.exact(list(periods.values()), [a.p.period(2025)])
            and hp.exact(list(series.values()), [a.p.SERIES])
            and expected == {("2025", o.canonical(a.p.SERIES))}
            and not stage["coverage"]["gaps"] and not entry["coverage"]["gaps"]
            and [x["period"] for x in entry["coverage"]["breaks"]] == ["2025"],
            "Changed 2025 Census-base date, scope or benchmark boundary")
    scope = stage["rights"]["sources"][a.SOURCE]
    fields(mapping, {"contract", "adapter", "coverage", "series_gaps", "interpretation", "units", "profile"})
    require(s.digest(scope) == SCOPE_SHA and s.digest(mapping) == MAPPING_SHA
            and stage["raw"][a.SOURCE]["mapping"] ==
                f.descriptor(stage["raw"][a.SOURCE]["mapping"]["path"], f.json_bytes(mapping))
            and scope["coverage"] == m.scoped_coverage(mapping)
            and mapping["contract"] == m.CONTRACT and mapping["adapter"] == a.ADAPTER
            and hp.exact(mapping["coverage"], entry["coverage"]) and not mapping["series_gaps"]
            and hp.exact(mapping["units"], {a.INDICATOR: dict(source_unit="thousand_person", factor=1000)})
            and mapping["profile"]["semantic_sha256"] == SEMANTIC_SHA,
            "Changed 2025 Census-base mapping, rights scope or precision")
    return expected


def project(row):
    return {k: row[k] for k in p.COLUMNS if k not in p.NUMERIC} | dict(
        value=row["integer_value"], precision_persons=1000, **annotations())


def check_facts(rows, entry, stage, mapping):
    """Reconstruct the one original J19 selection and both exact staging artifacts."""
    expected = profile(entry, stage, mapping)
    require(type(rows) is list and len(rows) == 1, "Missing or extra 2025 Census-base facts")
    row = rows[0]
    fields(row, set(COLUMNS))
    require(row["period_id"] == "2025" and row["reference_date"] == "2025-10-01"
            and row["geography_code"] == a.p.GEO and row["source_locator"] == a.LOCATOR
            and hp.exact({k: row[k] for k in EXTRA}, annotations()),
            "Changed 2025 Census-base date, scope, locator or benchmark")
    require(type(row["value"]) is int and 0 <= row["value"] <= 2**53-1
            and type(row["precision_persons"]) is int and row["precision_persons"] == 1000
            and row["value"] % 1000 == 0, "Invalid rounded 2025 value or precision")
    raw = {a.COLUMNS["period"]: a.DATE_TOKEN, a.COLUMNS["geography"]: "全国",
           a.COLUMNS["value"]: str(row["value"]//1000), a.COLUMNS["state"]: "observed"}
    payload = dict(synthetic=False, revision=a.EDITION.revision, table_id=a.SOURCE,
                   measures={a.INDICATOR: dict(original_unit=a.p.UNIT, original_denominator=None)}, rows=[raw])
    restored, _ = o._normalize_entry(entry, mapping["profile"], entry["sources"][0], payload,
        s.MULTISOURCE_VERSION, synthetic=False, expected_inventory=expected,
        value_reader=lambda ident, value, dtype: m.exact_value(value, dtype, mapping["units"][ident], "person"))
    restored[0].update(contract=m.CONTRACT, classification=m.CLASSIFICATIONS["official_candidate"],
                       mapping_sha256=MAPPING_SHA, data_version=VERSION, source_locator=a.LOCATOR)
    restored[0]["vintage_id"] = s.digest([restored[0]["vintage_id"], MAPPING_SHA, VERSION, m.CONTRACT])
    restored = m.select_rows(entry, restored, expected, {})
    require(hp.exact(rows, [project(value) for value in restored]), "2025 Census-base fact identity/provenance mismatch")
    fields(stage["artifacts"], set(f.FORMATS))
    for fmt, (form, compression) in f.FORMATS.items():
        item = stage["artifacts"][fmt]
        require(hp.exact(item, f.descriptor(item["path"], m.encode(restored, fmt)) |
                dict(rows=1, format=form, compression=compression, schema=m.CONTRACT)),
                "2025 Census-base facts differ from exact reviewed staging bytes")


def make_assets(rows):
    blobs = {path: p._encode(rows, path, COLUMNS, SCHEMA) for path in p.FORMATS}
    require(all(0 < len(blob) < p.LIMIT for blob in blobs.values()), "Large 2025 artifact unsupported")
    return {path: f.descriptor(path, blob) | dict(rows=len(rows), format=p.FORMATS[path][0],
            compression=p.FORMATS[path][1], schema=CONTRACT) for path, blob in blobs.items()}, blobs


def prepare(root, dataset, version, base_uri):
    require((dataset, version) == (DATASET, VERSION) and base_uri == BASE_URI,
            "Unsupported 2025 Census-base identity or proposed immutable location")
    verified = m.validate_local_bundle(root, dataset, version)
    require(verified.classification == "official_candidate_staging" and not verified.publication
            and verified.manifest_sha256 == STAGE_SHA and verified.semantic_sha256 == SEMANTIC_SHA,
            "2025 Census-base staging not exact approved candidate")
    root = Path(root)
    entry = next(x for x in s.load_json(root/"registry.json")["semantic"]["entries"]
                 if x["dataset_id"] == DATASET and s.digest(x) == SEMANTIC_SHA)
    directory = root/"releases"/dataset/version
    stage = p.canonical((directory/"manifest.json").read_bytes())
    mapping_path = stage["raw"][a.SOURCE]["mapping"]["path"]
    f.safe_path(mapping_path)
    target = (directory/mapping_path).resolve()
    require(target.is_relative_to(directory.resolve()), "Unsafe 2025 Census-base mapping")
    mapping = p.canonical(target.read_bytes())
    rows = [project(dict(zip(m.COLUMNS, values))) for values in verified.rows]
    check_facts(rows, entry, stage, mapping)
    assets, blobs = make_assets(rows)
    manifest = dict(contract=CONTRACT, dataset_id=DATASET, version=VERSION, semantic=entry,
        semantic_sha256=SEMANTIC_SHA, staging_manifest_sha256=STAGE_SHA,
        staging_plan_review_sha256=verified.plan_review_sha256,
        rights_review_sha256=s.digest(rights.REVIEWS[r.KEY]), private_staging_evidence=stage,
        source_mapping=mapping, display_targets=p.display_pins(entry), boundaries=boundary_inventory(entry),
        comparison_policy=POLICY, language_policy=LANGUAGE_POLICY, revision_notice=REVISION_NOTICE, artifacts=assets)
    p.stage_evidence(manifest, entry)
    blob = f.json_bytes(manifest)
    require(0 < len(blob) < p.LIMIT, "Large 2025 manifest unsupported")
    f.base_uri(base_uri)
    m.scoped_url(base_uri, False)
    record = dict(contract=CONTRACT, dataset_id=DATASET, version=VERSION,
                  base_uri=base_uri, manifest_sha256=f.digest(blob))
    return record, {"manifest.json": blob, **blobs}


def read_manifest(record, dataset, version, reader):
    fields(record, {"contract", "dataset_id", "version", "base_uri", "manifest_sha256"})
    require(record["contract"] == CONTRACT and (dataset, version) == (DATASET, VERSION)
            == (record["dataset_id"], record["version"]) and record["base_uri"] == BASE_URI,
            "Unsupported 2025 Census-base contract, identity or location")
    f.base_uri(record["base_uri"])
    m.scoped_url(record["base_uri"], False)
    blob = reader(BASE_URI+"manifest.json")
    require(type(blob) is bytes and 0 < len(blob) < p.LIMIT and f.digest(blob) == record["manifest_sha256"],
            "2025 Census-base manifest checksum mismatch")
    manifest = p.canonical(blob)
    fields(manifest, MANIFEST_FIELDS)
    require(all(manifest[k] == record[k] for k in ("contract", "dataset_id", "version"))
            and manifest["staging_manifest_sha256"] == STAGE_SHA and manifest["semantic_sha256"] == SEMANTIC_SHA,
            "2025 Census-base identity or evidence pin mismatch")
    entry = manifest["semantic"]
    s.validate_multisource_registry(dict(schema_version=s.MULTISOURCE_VERSION,
        binding_profile=s.MULTISOURCE_BINDING, entries=[entry], bindings=[]))
    require(s.digest(entry) == SEMANTIC_SHA and hp.exact(manifest["display_targets"], p.display_pins(entry)),
            "Changed 2025 Census-base semantics or display targets")
    stage = p.stage_evidence(manifest, entry)
    profile(entry, stage, manifest["source_mapping"])
    require(hp.exact(manifest["boundaries"], boundary_inventory(entry))
            and hp.exact(manifest["comparison_policy"], POLICY)
            and hp.exact(manifest["language_policy"], LANGUAGE_POLICY)
            and hp.exact(manifest["revision_notice"], REVISION_NOTICE),
            "Changed 2025 Census-base boundary, comparison, language or correction notice policy")
    return manifest


def read_assets(record, manifest, reader):
    fields(manifest["artifacts"], set(p.FORMATS))
    blobs = {}
    for path, (fmt, compression) in p.FORMATS.items():
        item = manifest["artifacts"][path]
        fields(item, {"path", "sha256", "bytes", "rows", "format", "compression", "schema"})
        require(item["path"] == path and item["format"] == fmt and item["compression"] == compression
                and item["schema"] == CONTRACT and type(item["rows"]) is int and item["rows"] == 1
                and type(item["bytes"]) is int and 0 < item["bytes"] < p.LIMIT,
                "Invalid 2025 Census-base asset descriptor")
        blobs[path] = f.item_bytes(reader, BASE_URI, {k: item[k] for k in ("path", "sha256", "bytes")})
    rows = p.canonical(blobs["facts.json"])
    check_facts(rows, manifest["semantic"], manifest["private_staging_evidence"], manifest["source_mapping"])
    descriptors, expected = make_assets(rows)
    require(hp.exact(manifest["artifacts"], descriptors) and blobs == expected,
            "2025 Census-base JSON/CSV/Parquet mismatch")
    return rows, descriptors


@dataclass(frozen=True)
class VerifiedCensusBase:
    dataset_id: str
    version: str
    manifest_sha256: str
    facts: tuple
    artifacts: tuple
    display: tuple
    quality_review: dict
    boundaries: tuple
    comparison_policy: dict
    language_policy: dict
    revision_notice: dict
    contract: str = CONTRACT
    publication: bool = True


def validate(record, dataset, version, reader):
    """No fact reads before exact C and twelve independently trusted EN/JA D records."""
    manifest = read_manifest(record, dataset, version, reader)
    quality = p.quality(record, manifest, contract=CONTRACT)
    display = p.verified_display(manifest["semantic"])
    earliest = max(o.day(m.PLAN_REVIEWS[r.KEY]["reviewed"]),
                   *(o.day(x["reviewed"]) for x in rights.REVIEWS[r.KEY].values()))
    require(all(o.day(x["translation"]["review"]["reviewed_at"]) >= earliest for x in display),
            "2025 Census-base language review predates A/B")
    rows, descriptors = read_assets(record, manifest, reader)
    return VerifiedCensusBase(dataset, version, record["manifest_sha256"], tuple(rows),
        tuple((BASE_URI+path, descriptors[path]["sha256"]) for path in p.FORMATS),
        tuple(display), quality, tuple(deepcopy(manifest["boundaries"])),
        deepcopy(POLICY), deepcopy(LANGUAGE_POLICY), deepcopy(REVISION_NOTICE))


def validate_local(root, dataset, version):
    record, reader = hp.local_reader(root)
    return validate(record, dataset, version, reader)


def inspect_private(root, dataset, version):
    record, reader = hp.local_reader(root)
    manifest = read_manifest(record, dataset, version, reader)
    rows, descriptors = read_assets(record, manifest, reader)
    return dict(publication=False, manifest_sha256=record["manifest_sha256"], rows=len(rows),
        methodology_boundaries=len(manifest["boundaries"]), reference_date=rows[0]["reference_date"],
        precision_persons=rows[0]["precision_persons"], revision_notice=manifest["revision_notice"],
        artifacts=descriptors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("prepare", "inspect-private", "verify"):
        cmd = commands.add_parser(action)
        cmd.add_argument("root", type=Path)
        cmd.add_argument("dataset")
        cmd.add_argument("version")
        if action == "prepare":
            cmd.add_argument("base_uri")
            cmd.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "prepare":
            record, blobs = prepare(args.root, args.dataset, args.version, args.base_uri)
            p.write_private(args.output, record, blobs)
            print("Private candidate only; publication NOT approved. Manifest:", record["manifest_sha256"])
        elif args.action == "inspect-private":
            print("Private QA only; publication NOT approved.", f.json_bytes(
                inspect_private(args.root, args.dataset, args.version)).decode())
        else:
            result = validate_local(args.root, args.dataset, args.version)
            print(f"2025 Census-base public admission passed for {len(result.facts)} row; manifest "
                  f"{result.manifest_sha256}. No upload performed.")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
