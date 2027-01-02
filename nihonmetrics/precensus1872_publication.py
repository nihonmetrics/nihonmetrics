"""Dedicated exact 1872–1919 pre-census profile; private prepare is not admission.

Historical Japanese nationals in Japan proper are not modern total population.
C and twelve EN/JA D reviews remain independent of the exact A/B decision.
"""
import argparse
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path

import pyarrow as pa

from . import federation as f, historical_publication as hp, multisource as m
from . import observations as o, population_precensus_original as a, publication as p
from . import population_precensus_reviews as r, rights, semantic as s
from .rights import fields, require

CONTRACT = "public-precensus1872-aggregate-1.0.0"
DATASET, VERSION = r.KEY
BASE_URI = "https://github.com/nihonmetrics/demographics/releases/download/population-precensus-1872-v1/"
STAGE_SHA, SEMANTIC_SHA, MAPPING_SHA, SCOPE_SHA = r.STAGE_SHA, r.SEMANTIC_SHA, r.MAPPING_SHA, r.SCOPE_SHA
EXTRA = ("original_year_token", "reference_convention", "observation_type", "methodology_boundary",
         "segment_id", "sex_detail_status", "corroboration_status")
COLUMNS = p.COLUMNS + EXTRA
SCHEMA = pa.schema(list(p.SCHEMA) + [pa.field(k, pa.string(), nullable=False) for k in EXTRA])
POLICY = dict(automatic_comparisons=False, cross_boundary_comparisons=False,
              cross_series_comparisons=False, cross_edition_comparisons=False, joins=[],
              display_points_only=True)
# Prospective display policy. No language becomes verified from this manifest.
LANGUAGE_POLICY = dict(review_required_languages=["en", "ja"], fallback_language="en",
                       unreviewed_languages=["zh", "ko"], require_fallback_notice=True)
MANIFEST_FIELDS = {"contract", "dataset_id", "version", "semantic", "semantic_sha256",
    "staging_manifest_sha256", "staging_plan_review_sha256", "rights_review_sha256",
    "private_staging_evidence", "display_targets", "source_mapping", "boundaries",
    "scope_partitions", "selection_policy", "comparison_policy", "language_policy", "artifacts"}


# This is a source-scope label, not a territorial crosswalk or a claim of
# constant boundaries. 1920 Jan 1 and sex cells are only original-byte QA.
SELECTION_POLICY = dict(selected_cells=["C13:C37", "C54:C76"], excluded_diagnostic_cell="C77",
    diagnostic_reference_date="1920-01-01", sex_fields="qa_only_not_contributed",
    geography_equivalence="not_established", source_calendar="1872_lunar_then_solar",
    reconstruction="agency_linked_forward_and_backward", extrapolation=False)


def annotations(year):
    require(year in a.YEARS, "Unsupported selected pre-census year")
    boundaries = {int(b["period"]) for b in a.breaks()}
    anchor = max(y for y in boundaries if y <= year)
    return dict(original_year_token=a.token(year,a.era(year)),
                reference_convention="lunar_january_end_converted" if year == 1872 else "solar_january_1",
                observation_type="agency_linked_forward_estimate" if year < 1899 else "agency_linked_backward_estimate",
                methodology_boundary="boundary" if year in boundaries else "none",
                segment_id=f"{a.GEO}-{anchor}",
                sex_detail_status="qa_only_not_contributed",
                corroboration_status="same_original_and_rendered_thousand")


def partitions():
    return [dict(first=1872, last=1919, code=a.GEO, territorial_crosswalk="not_established")]


def boundary_inventory(entry):
    return [dict(period_id=b["period"], reference_date=a.period(int(b["period"]))["reference"],
                 geography_code=a.GEO, reason=b["reason"],
                 **annotations(int(b["period"]))) for b in entry["coverage"]["breaks"]]


def profile(entry, stage, mapping):
    """Immutable identity, semantic/inventory/source/mapping pins; never accept caller substitutions."""
    require(entry["dataset_id"] == stage["dataset_id"] == DATASET
            and entry["semantic_version"] == stage["semantic_version"] == stage["version"] == VERSION
            and entry["classification"] == stage["classification"] == "official_candidate"
            and stage["previous_sha256"] is None and stage["publication_enabled"] is False
            and stage["overlaps"] == {} and stage["dependencies"] == m.DEPENDENCIES
            and s.digest(stage) == STAGE_SHA and s.digest(entry) == stage["semantic_sha256"] == SEMANTIC_SHA,
            "Unsupported or changed exact pre-census stage/semantic profile")
    codes = [a.GEO]
    require(hp.exact(entry["geography"], dict(system="nihonmetrics.jp.archive",
            version="yearbook76-precensus-v1", level="other", codes=codes))
            and hp.exact(entry["time"], dict(calendar="gregorian", frequency="annual",
                                           grain="annual", period_basis="point"))
            and len(entry["fields"]) == 4
            and {x["role"] for x in entry["fields"]} == {"period", "geography", "state", "value"}
            and len(entry["indicators"]) == 1 and entry["indicators"][0]["id"] == a.INDICATOR,
            "Unsupported pre-census grain or geography")
    ind = entry["indicators"][0]
    require(ind["measure"]["kind"] == "count" and ind["measure"]["unit"] == "person"
            and ind["measure"]["basis"] is None and ind["measure"]["denominator"] is None
            and next(x for x in entry["fields"] if x["id"] == ind["value_field"])["datatype"] == "integer",
            "Unsupported pre-census measure")
    require(len(entry["sources"]) == 1 and entry["sources"][0]["id"] == a.SOURCE,
            "Unsupported pre-census source inventory")
    source = entry["sources"][0]
    require(source["table_id"] == a.SOURCE and source["source_url"] == a.URL
            and source["revision"] == a.REVISION and source["released"] == a.RELEASED
            and source["retrieved"] == a.RETRIEVED and source["snapshot_sha256"] == a.SHA,
            "Changed pre-census source edition")
    periods, series, expected = m.inventory(entry, stage["coverage"])
    require(hp.exact(list(periods.values()), [a.period(y) for y in a.YEARS])
            and hp.exact(list(series.values()), [dict(geography=code) for code in codes])
            and expected == {(str(y), o.canonical(dict(geography=a.GEO))) for y in a.YEARS}
            and not stage["coverage"]["gaps"] and not entry["coverage"]["gaps"]
            and hp.exact(entry["coverage"]["breaks"], a.breaks()),
            "Changed pre-census dates, missingness, partitions or boundaries")
    scope = stage["rights"]["sources"][a.SOURCE]
    fields(mapping, {"contract", "adapter", "coverage", "series_gaps", "interpretation", "units", "profile"})
    require(s.digest(scope) == SCOPE_SHA and s.digest(mapping) == MAPPING_SHA
            and stage["raw"][a.SOURCE]["mapping"] ==
                f.descriptor(stage["raw"][a.SOURCE]["mapping"]["path"], f.json_bytes(mapping))
            and scope["coverage"] == m.scoped_coverage(mapping)
            and mapping["contract"] == m.CONTRACT and mapping["adapter"] == a.ADAPTER
            and hp.exact(mapping["coverage"], entry["coverage"])
            and hp.exact(mapping["series_gaps"], stage["coverage"]["gaps"])
            and hp.exact(mapping["units"], {a.INDICATOR: dict(source_unit="thousand_person", factor=1000)})
            and mapping["profile"]["semantic_sha256"] == SEMANTIC_SHA,
            "Changed pre-census mapping, rights scope or precision")
    return periods, expected


def project(row):
    return {k: row[k] for k in p.COLUMNS if k not in p.NUMERIC} | dict(
        value=row["integer_value"], precision_persons=1000, **annotations(int(row["period_id"])))


def check_facts(rows, entry, stage, mapping):
    """Reconstruct all selected staging fields from facts; bind both compressed staging bytes.

    The public verifier does not retrieve raw workbooks or the private Yearbook rendering evidence.
    Prepare performs the actual verified-source replay, not just projected-value checks.
    """
    periods, expected = profile(entry, stage, mapping)
    require(type(rows) is list and len(rows) == len(a.YEARS), "Missing/extra pre-census facts")
    raw_rows, locators = [], []
    for row, period in zip(rows, periods.values()):
        fields(row, set(COLUMNS))
        year = int(period["id"])
        require(row["period_id"] == period["id"] and row["reference_date"] == period["reference"]
                and row["geography_code"] == a.GEO and row["source_locator"] == f"{a.SHEET}!C{a.row_number(year)}"
                and hp.exact({k: row[k] for k in EXTRA}, annotations(year)),
                "Changed pre-census date, scope, locator, historical flag or segment")
        require(type(row["value"]) is int and 0 < row["value"] <= 2**53-1
                and type(row["precision_persons"]) is int and row["precision_persons"] == 1000
                and row["value"] % 1000 == 0, "Invalid pre-census exact value or precision")
        raw_rows.append({a.COLUMNS["period"]: a.token(year, a.era(year)),
                         a.COLUMNS["geography"]: a.GEO,
                         a.COLUMNS["value"]: str(row["value"]//1000), a.COLUMNS["state"]: "observed"})
        locators.append(row["source_locator"])
    source = entry["sources"][0]
    payload = dict(synthetic=False, revision=a.REVISION, table_id=a.SOURCE,
                   measures={a.INDICATOR: dict(original_unit=a.UNIT, original_denominator=None)}, rows=raw_rows)
    restored, _ = o._normalize_entry(entry, mapping["profile"], source, payload, s.MULTISOURCE_VERSION,
        synthetic=False, expected_inventory=expected,
        value_reader=lambda ident, value, dtype: m.exact_value(value, dtype, mapping["units"][ident], "person"))
    for row, locator in zip(restored, locators):
        row.update(contract=m.CONTRACT, classification=m.CLASSIFICATIONS["official_candidate"],
                   mapping_sha256=MAPPING_SHA, data_version=VERSION, source_locator=locator)
        row["vintage_id"] = s.digest([row["vintage_id"], MAPPING_SHA, VERSION, m.CONTRACT])
    restored = m.select_rows(entry, restored, expected, {})
    require(hp.exact(rows, [project(row) for row in restored]), "Pre-census fact identity/provenance mismatch")
    fields(stage["artifacts"], set(f.FORMATS))
    for fmt, (form, compression) in f.FORMATS.items():
        item = stage["artifacts"][fmt]
        require(hp.exact(item, f.descriptor(item["path"], m.encode(restored, fmt)) |
                dict(rows=len(restored), format=form, compression=compression, schema=m.CONTRACT)),
                "Pre-census facts differ from exact reviewed staging bytes")


def make_assets(rows):
    blobs = {path: p._encode(rows, path, COLUMNS, SCHEMA) for path in p.FORMATS}
    require(all(0 < len(blob) < p.LIMIT for blob in blobs.values()), "Large pre-census artifact unsupported")
    return {path: f.descriptor(path, blob) | dict(rows=len(rows), format=p.FORMATS[path][0],
            compression=p.FORMATS[path][1], schema=CONTRACT) for path, blob in blobs.items()}, blobs


def prepare(root, dataset, version, base_uri):
    require((dataset, version) == (DATASET, VERSION) and base_uri == BASE_URI,
            "Unsupported pre-census identity or proposed immutable location")
    verified = m.validate_local_bundle(root, dataset, version)
    require(verified.classification == "official_candidate_staging" and not verified.publication
            and verified.manifest_sha256 == STAGE_SHA and verified.semantic_sha256 == SEMANTIC_SHA,
            "Pre-census staging not exact approved candidate")
    root = Path(root)
    entry = next(x for x in s.load_json(root/"registry.json")["semantic"]["entries"]
                 if x["dataset_id"] == DATASET and s.digest(x) == SEMANTIC_SHA)
    directory = root/"releases"/dataset/version
    stage = p.canonical((directory/"manifest.json").read_bytes())
    mapping_path = stage["raw"][a.SOURCE]["mapping"]["path"]
    f.safe_path(mapping_path)
    target = (directory/mapping_path).resolve()
    require(target.is_relative_to(directory.resolve()), "Unsafe pre-census mapping")
    mapping = p.canonical(target.read_bytes())
    rows = [project(dict(zip(m.COLUMNS, vals))) for vals in verified.rows]
    check_facts(rows, entry, stage, mapping)
    assets, blobs = make_assets(rows)
    manifest = dict(contract=CONTRACT, dataset_id=DATASET, version=VERSION, semantic=entry,
        semantic_sha256=SEMANTIC_SHA, staging_manifest_sha256=STAGE_SHA,
        staging_plan_review_sha256=verified.plan_review_sha256,
        rights_review_sha256=s.digest(rights.REVIEWS[r.KEY]), private_staging_evidence=stage,
        source_mapping=mapping, display_targets=p.display_pins(entry), boundaries=boundary_inventory(entry),
        scope_partitions=partitions(), selection_policy=SELECTION_POLICY, comparison_policy=POLICY, language_policy=LANGUAGE_POLICY, artifacts=assets)
    p.stage_evidence(manifest, entry)
    blob = f.json_bytes(manifest)
    require(0 < len(blob) < p.LIMIT, "Large pre-census manifest unsupported")
    f.base_uri(base_uri)
    m.scoped_url(base_uri, False)
    record = dict(contract=CONTRACT, dataset_id=DATASET, version=VERSION,
                  base_uri=base_uri, manifest_sha256=f.digest(blob))
    return record, {"manifest.json": blob, **blobs}


def read_manifest(record, dataset, version, reader):
    fields(record, {"contract", "dataset_id", "version", "base_uri", "manifest_sha256"})
    require(record["contract"] == CONTRACT and (dataset, version) == (DATASET, VERSION)
            == (record["dataset_id"], record["version"]) and record["base_uri"] == BASE_URI,
            "Unsupported pre-census contract, identity or location")
    f.base_uri(record["base_uri"])
    m.scoped_url(record["base_uri"], False)
    blob = reader(BASE_URI+"manifest.json")
    require(type(blob) is bytes and 0 < len(blob) < p.LIMIT and f.digest(blob) == record["manifest_sha256"],
            "Pre-census manifest checksum mismatch")
    manifest = p.canonical(blob)
    fields(manifest, MANIFEST_FIELDS)
    require(all(manifest[k] == record[k] for k in ("contract", "dataset_id", "version"))
            and manifest["staging_manifest_sha256"] == STAGE_SHA and manifest["semantic_sha256"] == SEMANTIC_SHA,
            "Pre-census identity or evidence pin mismatch")
    entry = manifest["semantic"]
    s.validate_multisource_registry(dict(schema_version=s.MULTISOURCE_VERSION,
        binding_profile=s.MULTISOURCE_BINDING, entries=[entry], bindings=[]))
    require(s.digest(entry) == SEMANTIC_SHA and hp.exact(manifest["display_targets"], p.display_pins(entry)),
            "Changed pre-census semantics or display targets")
    stage = p.stage_evidence(manifest, entry)
    profile(entry, stage, manifest["source_mapping"])
    require(hp.exact(manifest["boundaries"], boundary_inventory(entry))
            and hp.exact(manifest["scope_partitions"], partitions())
            and hp.exact(manifest["selection_policy"], SELECTION_POLICY)
            and hp.exact(manifest["comparison_policy"], POLICY)
            and hp.exact(manifest["language_policy"], LANGUAGE_POLICY),
            "Changed pre-census boundaries, partitions, comparison or language policy")
    return manifest


def read_assets(record, manifest, reader):
    fields(manifest["artifacts"], set(p.FORMATS))
    blobs = {}
    for path, (fmt, compression) in p.FORMATS.items():
        item = manifest["artifacts"][path]
        fields(item, {"path", "sha256", "bytes", "rows", "format", "compression", "schema"})
        require(item["path"] == path and item["format"] == fmt and item["compression"] == compression
                and item["schema"] == CONTRACT and type(item["rows"]) is int and item["rows"] == len(a.YEARS)
                and type(item["bytes"]) is int and 0 < item["bytes"] < p.LIMIT,
                "Invalid pre-census asset descriptor")
        blobs[path] = f.item_bytes(reader, BASE_URI, {k: item[k] for k in ("path", "sha256", "bytes")})
    rows = p.canonical(blobs["facts.json"])
    check_facts(rows, manifest["semantic"], manifest["private_staging_evidence"], manifest["source_mapping"])
    descriptors, expected = make_assets(rows)
    require(hp.exact(manifest["artifacts"], descriptors) and blobs == expected,
            "Pre-census JSON/CSV/Parquet mismatch")
    return rows, descriptors


@dataclass(frozen=True)
class VerifiedPrecensus:
    dataset_id: str
    version: str
    manifest_sha256: str
    facts: tuple
    artifacts: tuple
    display: tuple
    quality_review: dict
    boundaries: tuple
    scope_partitions: tuple
    selection_policy: dict
    comparison_policy: dict
    language_policy: dict
    contract: str = CONTRACT
    publication: bool = True


def validate(record, dataset, version, reader):
    """No selected fact assets read before independent C and exact EN/JA D gates."""
    manifest = read_manifest(record, dataset, version, reader)
    quality = p.quality(record, manifest, contract=CONTRACT)
    display = p.verified_display(manifest["semantic"])
    earliest = max(o.day(m.PLAN_REVIEWS[r.KEY]["reviewed"]),
                   *(o.day(x["reviewed"]) for x in rights.REVIEWS[r.KEY].values()))
    require(all(o.day(x["translation"]["review"]["reviewed_at"]) >= earliest for x in display),
            "Pre-census language review predates A/B")
    rows, descriptors = read_assets(record, manifest, reader)
    return VerifiedPrecensus(dataset, version, record["manifest_sha256"], tuple(rows),
        tuple((BASE_URI+path, descriptors[path]["sha256"]) for path in p.FORMATS),
        tuple(display), quality, tuple(deepcopy(manifest["boundaries"])),
        tuple(deepcopy(manifest["scope_partitions"])), deepcopy(SELECTION_POLICY), deepcopy(POLICY), deepcopy(LANGUAGE_POLICY))


def validate_local(root, dataset, version):
    record, reader = hp.local_reader(root)
    return validate(record, dataset, version, reader)


def inspect_private(root, dataset, version):
    record, reader = hp.local_reader(root)
    manifest = read_manifest(record, dataset, version, reader)
    rows, descriptors = read_assets(record, manifest, reader)
    return dict(publication=False, manifest_sha256=record["manifest_sha256"], rows=len(rows),
        methodology_boundaries=len(manifest["boundaries"]), scope_partitions=manifest["scope_partitions"],
        reference_conventions=sorted({x["reference_convention"] for x in rows}),
        segments=len({x["segment_id"] for x in rows}),
        diagnostic_1920_contributed=False,
        sex_fields_contributed=False,
        corroborated_same_published_thousand=sum(x["corroboration_status"] == "same_original_and_rendered_thousand" for x in rows),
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
            print(f"Pre-census public admission passed for {len(result.facts)} rows; manifest "
                  f"{result.manifest_sha256}. No upload performed.")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
