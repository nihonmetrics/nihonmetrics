"""Dedicated exact 1920–1971 archive release profile; private prepare is not admission.

Never homogenizes the five source-specific geography partitions. C and twelve
EN/JA D reviews are required independently of the actual A/B staging review.
"""
import argparse
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path

import pyarrow as pa

from . import federation as f, historical_publication as hp, multisource as m
from . import observations as o, population_archive1920 as a, publication as p
from . import population_archive1920_reviews as r, rights, semantic as s
from .rights import fields, require

CONTRACT = "public-archive1920-aggregate-1.0.0"
DATASET, VERSION = r.KEY
BASE_URI = "https://github.com/nihonmetrics/demographics/releases/download/population-archive-1920-v1/"
STAGE_SHA, SEMANTIC_SHA, MAPPING_SHA, SCOPE_SHA = r.STAGE_SHA, r.SEMANTIC_SHA, r.MAPPING_SHA, r.SCOPE_SHA
EXTRA = ("original_era_label", "source_marker", "observation_type", "methodology_boundary",
         "segment_id", "sex_detail_status", "corroboration_status")
COLUMNS = p.COLUMNS + EXTRA
SCHEMA = pa.schema(list(p.SCHEMA) + [pa.field(k, pa.string(), nullable=False) for k in EXTRA])
POLICY = dict(automatic_comparisons=False, cross_boundary_comparisons=False,
              cross_series_comparisons=False, cross_edition_comparisons=False, joins=[],
              display_segments_only=True)
# Prospective display policy. No language becomes verified from this manifest.
LANGUAGE_POLICY = dict(review_required_languages=["en", "ja"], fallback_language="en",
                       unreviewed_languages=["zh", "ko"], require_fallback_notice=True)
MANIFEST_FIELDS = {"contract", "dataset_id", "version", "semantic", "semantic_sha256",
    "staging_manifest_sha256", "staging_plan_review_sha256", "rights_review_sha256",
    "private_staging_evidence", "display_targets", "source_mapping", "boundaries",
    "scope_partitions", "comparison_policy", "language_policy", "artifacts"}


def annotations(year):
    marker = a.MARKERS.get(year, "none")
    obs_type = {"1)": "census_benchmark", "2)": "corrected_census_benchmark",
                "3)": "corrected_survey", "4)": "extraordinary_census",
                "none": "estimate"}[marker]
    boundaries = {int(b["period"]) for b in a.breaks()}
    anchor = max(y for y in boundaries if y <= year)
    return dict(original_era_label=a.era_label(year), source_marker=marker,
                observation_type=obs_type, methodology_boundary="boundary" if year in boundaries else "none",
                segment_id=f"{a.scope_for(year)}-{anchor}",
                sex_detail_status="not_estimated" if year in a.SEX_ABSENT else "not_contributed",
                corroboration_status="different_geographic_scope" if year in a.SCOPE_DIFFERENCES
                    else "same_published_thousand")


def partitions():
    return [dict(first=lo, last=hi, code=code) for lo, hi, code in a.SCOPES]


def boundary_inventory(entry):
    return [dict(period_id=b["period"], reference_date=a.period(int(b["period"]))["reference"],
                 geography_code=a.scope_for(int(b["period"])), reason=b["reason"],
                 **annotations(int(b["period"]))) for b in entry["coverage"]["breaks"]]


def profile(entry, stage, mapping):
    """Immutable identity, semantic/inventory/source/mapping pins; never accept caller substitutions."""
    require(entry["dataset_id"] == stage["dataset_id"] == DATASET
            and entry["semantic_version"] == stage["semantic_version"] == stage["version"] == VERSION
            and entry["classification"] == stage["classification"] == "official_candidate"
            and stage["previous_sha256"] is None and stage["publication_enabled"] is False
            and stage["overlaps"] == {} and stage["dependencies"] == m.DEPENDENCIES
            and s.digest(stage) == STAGE_SHA and s.digest(entry) == stage["semantic_sha256"] == SEMANTIC_SHA,
            "Unsupported or changed exact early archive stage/semantic profile")
    codes = [code for _, _, code in a.SCOPES]
    require(hp.exact(entry["geography"], dict(system="nihonmetrics.jp.archive",
            version="estat-table1-1920-1971-v1", level="other", codes=codes))
            and hp.exact(entry["time"], dict(calendar="gregorian", frequency="annual",
                                           grain="annual", period_basis="point"))
            and len(entry["fields"]) == 4
            and {x["role"] for x in entry["fields"]} == {"period", "geography", "state", "value"}
            and len(entry["indicators"]) == 1 and entry["indicators"][0]["id"] == a.INDICATOR,
            "Unsupported early archive grain or geography")
    ind = entry["indicators"][0]
    require(ind["measure"]["kind"] == "count" and ind["measure"]["unit"] == "person"
            and ind["measure"]["basis"] is None and ind["measure"]["denominator"] is None
            and next(x for x in entry["fields"] if x["id"] == ind["value_field"])["datatype"] == "integer",
            "Unsupported early archive measure")
    require(len(entry["sources"]) == 1 and entry["sources"][0]["id"] == a.SOURCE,
            "Unsupported early archive source inventory")
    source = entry["sources"][0]
    require(source["table_id"] == a.SOURCE and source["source_url"] == a.URL
            and source["revision"] == a.EDITION.revision and source["released"] == a.EDITION.released
            and source["retrieved"] == a.EDITION.retrieved and source["snapshot_sha256"] == a.EDITION.sha256,
            "Changed early archive source edition")
    periods, series, expected = m.inventory(entry, stage["coverage"])
    require(hp.exact(list(periods.values()), [a.period(y) for y in a.YEARS])
            and hp.exact(list(series.values()), [dict(geography=code) for code in codes])
            and expected == {(str(y), o.canonical(dict(geography=a.scope_for(y)))) for y in a.YEARS}
            and len(stage["coverage"]["gaps"]) == 208 and len(entry["coverage"]["gaps"]) == 208
            and hp.exact(entry["coverage"]["breaks"], a.breaks()),
            "Changed early archive dates, missingness, partitions or boundaries")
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
            "Changed early archive mapping, rights scope or precision")
    return periods, expected


def project(row):
    return {k: row[k] for k in p.COLUMNS if k not in p.NUMERIC} | dict(
        value=row["integer_value"], precision_persons=1000, **annotations(int(row["period_id"])))


def check_facts(rows, entry, stage, mapping):
    """Reconstruct all selected staging fields from facts; bind both compressed staging bytes.

    The public verifier does not retrieve raw workbooks or the private Yearbook observation.
    Prepare performs the actual verified-source replay, not just projected-value checks.
    """
    periods, expected = profile(entry, stage, mapping)
    require(type(rows) is list and len(rows) == len(a.YEARS), "Missing/extra early archive facts")
    raw_rows, locators = [], []
    for row, period in zip(rows, periods.values()):
        fields(row, set(COLUMNS))
        year = int(period["id"])
        require(row["period_id"] == period["id"] and row["reference_date"] == period["reference"]
                and row["geography_code"] == a.scope_for(year) and row["source_locator"] == a.source_locator(year)
                and hp.exact({k: row[k] for k in EXTRA}, annotations(year)),
                "Changed early archive date, scope, locator, historical flag or segment")
        require(type(row["value"]) is int and 0 <= row["value"] <= 2**53-1
                and type(row["precision_persons"]) is int and row["precision_persons"] == 1000
                and row["value"] % 1000 == 0, "Invalid early archive exact value or precision")
        raw_rows.append({a.COLUMNS["period"]: a.period_token(year, row["original_era_label"]),
                         a.COLUMNS["geography"]: a.scope_for(year),
                         a.COLUMNS["value"]: str(row["value"]//1000), a.COLUMNS["state"]: "observed"})
        locators.append(row["source_locator"])
    source = entry["sources"][0]
    payload = dict(synthetic=False, revision=a.EDITION.revision, table_id=a.SOURCE,
                   measures={a.INDICATOR: dict(original_unit=a.p.UNIT, original_denominator=None)}, rows=raw_rows)
    restored, _ = o._normalize_entry(entry, mapping["profile"], source, payload, s.MULTISOURCE_VERSION,
        synthetic=False, expected_inventory=expected,
        value_reader=lambda ident, value, dtype: m.exact_value(value, dtype, mapping["units"][ident], "person"))
    for row, locator in zip(restored, locators):
        row.update(contract=m.CONTRACT, classification=m.CLASSIFICATIONS["official_candidate"],
                   mapping_sha256=MAPPING_SHA, data_version=VERSION, source_locator=locator)
        row["vintage_id"] = s.digest([row["vintage_id"], MAPPING_SHA, VERSION, m.CONTRACT])
    restored = m.select_rows(entry, restored, expected, {})
    require(hp.exact(rows, [project(row) for row in restored]), "Early archive fact identity/provenance mismatch")
    fields(stage["artifacts"], set(f.FORMATS))
    for fmt, (form, compression) in f.FORMATS.items():
        item = stage["artifacts"][fmt]
        require(hp.exact(item, f.descriptor(item["path"], m.encode(restored, fmt)) |
                dict(rows=len(restored), format=form, compression=compression, schema=m.CONTRACT)),
                "Early archive facts differ from exact reviewed staging bytes")


def make_assets(rows):
    blobs = {path: p._encode(rows, path, COLUMNS, SCHEMA) for path in p.FORMATS}
    require(all(0 < len(blob) < p.LIMIT for blob in blobs.values()), "Large early archive artifact unsupported")
    return {path: f.descriptor(path, blob) | dict(rows=len(rows), format=p.FORMATS[path][0],
            compression=p.FORMATS[path][1], schema=CONTRACT) for path, blob in blobs.items()}, blobs


def prepare(root, dataset, version, base_uri):
    require((dataset, version) == (DATASET, VERSION) and base_uri == BASE_URI,
            "Unsupported early archive identity or proposed immutable location")
    verified = m.validate_local_bundle(root, dataset, version)
    require(verified.classification == "official_candidate_staging" and not verified.publication
            and verified.manifest_sha256 == STAGE_SHA and verified.semantic_sha256 == SEMANTIC_SHA,
            "Early archive staging not exact approved candidate")
    root = Path(root)
    entry = next(x for x in s.load_json(root/"registry.json")["semantic"]["entries"]
                 if x["dataset_id"] == DATASET and s.digest(x) == SEMANTIC_SHA)
    directory = root/"releases"/dataset/version
    stage = p.canonical((directory/"manifest.json").read_bytes())
    mapping_path = stage["raw"][a.SOURCE]["mapping"]["path"]
    f.safe_path(mapping_path)
    target = (directory/mapping_path).resolve()
    require(target.is_relative_to(directory.resolve()), "Unsafe early archive mapping")
    mapping = p.canonical(target.read_bytes())
    rows = [project(dict(zip(m.COLUMNS, vals))) for vals in verified.rows]
    check_facts(rows, entry, stage, mapping)
    assets, blobs = make_assets(rows)
    manifest = dict(contract=CONTRACT, dataset_id=DATASET, version=VERSION, semantic=entry,
        semantic_sha256=SEMANTIC_SHA, staging_manifest_sha256=STAGE_SHA,
        staging_plan_review_sha256=verified.plan_review_sha256,
        rights_review_sha256=s.digest(rights.REVIEWS[r.KEY]), private_staging_evidence=stage,
        source_mapping=mapping, display_targets=p.display_pins(entry), boundaries=boundary_inventory(entry),
        scope_partitions=partitions(), comparison_policy=POLICY, language_policy=LANGUAGE_POLICY, artifacts=assets)
    p.stage_evidence(manifest, entry)
    blob = f.json_bytes(manifest)
    require(0 < len(blob) < p.LIMIT, "Large early archive manifest unsupported")
    f.base_uri(base_uri)
    m.scoped_url(base_uri, False)
    record = dict(contract=CONTRACT, dataset_id=DATASET, version=VERSION,
                  base_uri=base_uri, manifest_sha256=f.digest(blob))
    return record, {"manifest.json": blob, **blobs}


def read_manifest(record, dataset, version, reader):
    fields(record, {"contract", "dataset_id", "version", "base_uri", "manifest_sha256"})
    require(record["contract"] == CONTRACT and (dataset, version) == (DATASET, VERSION)
            == (record["dataset_id"], record["version"]) and record["base_uri"] == BASE_URI,
            "Unsupported early archive contract, identity or location")
    f.base_uri(record["base_uri"])
    m.scoped_url(record["base_uri"], False)
    blob = reader(BASE_URI+"manifest.json")
    require(type(blob) is bytes and 0 < len(blob) < p.LIMIT and f.digest(blob) == record["manifest_sha256"],
            "Early archive manifest checksum mismatch")
    manifest = p.canonical(blob)
    fields(manifest, MANIFEST_FIELDS)
    require(all(manifest[k] == record[k] for k in ("contract", "dataset_id", "version"))
            and manifest["staging_manifest_sha256"] == STAGE_SHA and manifest["semantic_sha256"] == SEMANTIC_SHA,
            "Early archive identity or evidence pin mismatch")
    entry = manifest["semantic"]
    s.validate_multisource_registry(dict(schema_version=s.MULTISOURCE_VERSION,
        binding_profile=s.MULTISOURCE_BINDING, entries=[entry], bindings=[]))
    require(s.digest(entry) == SEMANTIC_SHA and hp.exact(manifest["display_targets"], p.display_pins(entry)),
            "Changed early archive semantics or display targets")
    stage = p.stage_evidence(manifest, entry)
    profile(entry, stage, manifest["source_mapping"])
    require(hp.exact(manifest["boundaries"], boundary_inventory(entry))
            and hp.exact(manifest["scope_partitions"], partitions())
            and hp.exact(manifest["comparison_policy"], POLICY)
            and hp.exact(manifest["language_policy"], LANGUAGE_POLICY),
            "Changed early archive boundaries, partitions, comparison or language policy")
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
                "Invalid early archive asset descriptor")
        blobs[path] = f.item_bytes(reader, BASE_URI, {k: item[k] for k in ("path", "sha256", "bytes")})
    rows = p.canonical(blobs["facts.json"])
    check_facts(rows, manifest["semantic"], manifest["private_staging_evidence"], manifest["source_mapping"])
    descriptors, expected = make_assets(rows)
    require(hp.exact(manifest["artifacts"], descriptors) and blobs == expected,
            "Early archive JSON/CSV/Parquet mismatch")
    return rows, descriptors


@dataclass(frozen=True)
class VerifiedArchive:
    dataset_id: str
    version: str
    manifest_sha256: str
    facts: tuple
    artifacts: tuple
    display: tuple
    quality_review: dict
    boundaries: tuple
    scope_partitions: tuple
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
            "Early archive language review predates A/B")
    rows, descriptors = read_assets(record, manifest, reader)
    return VerifiedArchive(dataset, version, record["manifest_sha256"], tuple(rows),
        tuple((BASE_URI+path, descriptors[path]["sha256"]) for path in p.FORMATS),
        tuple(display), quality, tuple(deepcopy(manifest["boundaries"])),
        tuple(deepcopy(manifest["scope_partitions"])), deepcopy(POLICY), deepcopy(LANGUAGE_POLICY))


def validate_local(root, dataset, version):
    record, reader = hp.local_reader(root)
    return validate(record, dataset, version, reader)


def inspect_private(root, dataset, version):
    record, reader = hp.local_reader(root)
    manifest = read_manifest(record, dataset, version, reader)
    rows, descriptors = read_assets(record, manifest, reader)
    return dict(publication=False, manifest_sha256=record["manifest_sha256"], rows=len(rows),
        marked=sum(x["source_marker"] != "none" for x in rows),
        methodology_boundaries=len(manifest["boundaries"]), scope_partitions=manifest["scope_partitions"],
        nonapplicable_scope_gaps=len(manifest["private_staging_evidence"]["coverage"]["gaps"]),
        sex_not_estimated=sum(x["sex_detail_status"] == "not_estimated" for x in rows),
        corroborated_same_published_thousand=sum(x["corroboration_status"] == "same_published_thousand" for x in rows),
        corroborated_different_scope=sum(x["corroboration_status"] == "different_geographic_scope" for x in rows),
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
            print(f"Early archive public admission passed for {len(result.facts)} rows; manifest "
                  f"{result.manifest_sha256}. No upload performed.")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
