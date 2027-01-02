"""Small, offline public aggregate release profile; preparation is NOT admission.

Only trusted core inventories can admit an exact candidate. The public reader
never retrieves private workbooks, terms snapshots or staging artifacts.
"""
import argparse
import csv
import gzip
import io
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from jsonschema import Draft202012Validator, FormatChecker

from . import federation as f, multisource as m, observations as o, rights, semantic as s
from .rights import fields, nonblank, require

CONTRACT = "public-aggregate-1.0.0"
LIMIT = 10 * 1024 * 1024  # strict small-artifact profile, not a hosting quota
LANGUAGES = ("en", "ja")
# A separate human decision on the actual curated manifest and artifact hashes.
# Never populate from caller input, a staging review, or a test fixture.
from .population_public_reviews import QUALITY_REVIEWS as ORIGINAL_QUALITY_REVIEWS
from .population_history_public_reviews import QUALITY_REVIEWS as HISTORICAL_QUALITY_REVIEWS
from .population_censusbase2025_public_reviews import QUALITY_REVIEWS as CENSUSBASE_QUALITY_REVIEWS
from .population_precensus_public_reviews import QUALITY_REVIEWS as PRECENSUS_QUALITY_REVIEWS
QUALITY_REVIEWS = {**ORIGINAL_QUALITY_REVIEWS, **HISTORICAL_QUALITY_REVIEWS, **CENSUSBASE_QUALITY_REVIEWS, **PRECENSUS_QUALITY_REVIEWS}
FORMATS = {"facts.json": ("json", "none"), "facts.csv.gz": ("csv", "gzip"),
           "facts.parquet": ("parquet", "zstd")}
COLUMNS = ("dataset_id", "data_version", "indicator_id", "period_id", "reference_date",
           "geography_code", "state", "value", "unit", "precision_persons",
           "source_id", "source_revision", "source_locator", "snapshot_sha256",
           "rights_scope_sha256", "mapping_sha256", "observation_id", "vintage_id")
NUMERIC = {"value", "precision_persons"}
SCHEMA = pa.schema([pa.field(k, pa.int64() if k in NUMERIC else pa.string(), nullable=False)
                    for k in COLUMNS])


def canonical(blob):
    require(type(blob) is bytes and 0 < len(blob) < LIMIT, "Invalid small artifact size")
    obj = f.parse(blob)
    require(f.json_bytes(obj) == blob, "Noncanonical JSON")
    return obj


def display_targets(entry):
    """Exact prospective EN/JA review payloads; never assert review happened."""
    targets = []
    for obj in [entry, *entry["fields"], *entry["indicators"]]:
        ident = obj.get("id", entry["dataset_id"])
        for lang in LANGUAGES:
            payload = deepcopy(obj["localized"][lang])
            payload.pop("review")
            payload.update(state="verified", flags=[])
            targets.append(dict(object_id=ident, language=lang,
                                translation_sha256=s.digest(payload), payload=payload))
    return targets


def display_pins(entry):
    return [{k:v for k,v in target.items() if k != "payload"} for target in display_targets(entry)]


def verified_display(entry):
    result = []
    validator = Draft202012Validator(s.MULTISOURCE_SCHEMA["$defs"]["review"], format_checker=FormatChecker())
    for target in display_targets(entry):
        ident, lang = target["object_id"], target["language"]
        review = s.TRANSLATION_REVIEWS.get((entry["dataset_id"], entry["semantic_version"], ident, lang))
        require(validator.is_valid(review), "Missing or invalid trusted translation review: "+ident+" "+lang)
        m.scoped_url(review["evidence_url"], False)
        obj = next(x for x in [entry, *entry["fields"], *entry["indicators"]]
                   if x.get("id", entry["dataset_id"]) == ident)
        localized = dict(target["payload"], review=review)
        s.validate_localized(entry, ident, obj["definition_ja"], {lang: localized})
        result.append(dict(object_id=ident, language=lang, translation=localized))
    return result


def profile(entry, stage):
    # The distinct Census-base benchmark must retain its own edition/precision boundary.
    from .population_censusbase2025 import DATASET as CENSUSBASE_2025
    require(entry["dataset_id"] != CENSUSBASE_2025, "2025 Census-base requires its own public profile")
    require(entry["classification"] == "official_candidate" and stage["version"] == "1"
            and stage["previous_sha256"] is None and stage["overlaps"] == {},
            "Unsupported initial official release profile")
    require(entry["time"] == dict(calendar="gregorian", frequency="annual", grain="annual", period_basis="point")
            and entry["geography"]["level"] == "national" and len(entry["geography"]["codes"]) == 1
            and len(entry["indicators"]) == 1 and len(entry["fields"]) == 4 and {x["role"] for x in entry["fields"]} ==
            {"period", "geography", "value", "state"}, "Unsupported geography, time or series profile")
    ind = entry["indicators"][0]
    require(ind["measure"]["kind"] == "count" and ind["measure"]["unit"] == "person"
            and ind["measure"]["denominator"] is None and ind["measure"]["basis"] is None
            and next(x for x in entry["fields"] if x["id"] == ind["value_field"])["datatype"] == "integer",
            "Unsupported measure")
    periods, _, expected = m.inventory(entry, stage["coverage"])
    require(not stage["coverage"]["gaps"] and all(x["period"] == entry["coverage"]["earliest"]
            for x in entry["coverage"]["breaks"]) and len(periods) == len(expected),
            "Gaps, internal methodology changes or multiple series require a different profile")
    return periods


def checked_facts(rows, entry, stage):
    periods = profile(entry, stage)
    sources = {x["id"]: x for x in entry["sources"]}
    require(type(rows) is list and len(rows) == len(periods), "Missing/extra public observations")
    seen = set()
    for row, period in zip(rows, periods.values()):
        fields(row, set(COLUMNS))
        for k in set(COLUMNS)-NUMERIC:
            require(nonblank(row[k]), "Invalid public text field")
        require(row["dataset_id"] == entry["dataset_id"] and row["data_version"] == stage["version"]
                and row["indicator_id"] == entry["indicators"][0]["id"]
                and row["period_id"] == period["id"] and row["reference_date"] == period["reference"]
                and row["geography_code"] == entry["geography"]["codes"][0]
                and row["state"] == "observed" and row["unit"] == "person", "Public observation identity/status mismatch")
        source = sources.get(row["source_id"])
        require(source is not None, "Unknown source")
        scope = stage["rights"]["sources"][row["source_id"]]
        coverage = f.parse(scope["coverage"])
        local = coverage["coverage"]
        conversion = coverage["units"][row["indicator_id"]]
        m.exact_value("0", "integer", conversion, "person")
        require(local["earliest"] <= row["period_id"] <= local["latest"]
                and not local["gaps"] and not coverage["series_gaps"]
                and row["source_revision"] == source["revision"]
                and row["snapshot_sha256"] == source["snapshot_sha256"]
                and row["rights_scope_sha256"] == source["rights_scope_sha256"]
                and row["mapping_sha256"] == stage["raw"][row["source_id"]]["mapping"]["sha256"],
                "Public source scope/vintage mismatch")
        require(type(row["precision_persons"]) is int and row["precision_persons"] == conversion["factor"]
                and type(row["value"]) is int and 0 <= row["value"] <= 2**53-1
                and row["value"] % row["precision_persons"] == 0, "Invalid exact value or source precision")
        for k in ("observation_id", "vintage_id", "mapping_sha256"):
            f.sha(row[k])
        require(row["observation_id"] not in seen, "Duplicate observation")
        seen.add(row["observation_id"])


def _encode(rows, path, columns, schema):
    if path == "facts.json":
        return f.json_bytes(rows)
    out = io.BytesIO()
    if path == "facts.csv.gz":
        data = io.StringIO(newline="")
        writer = csv.DictWriter(data, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        with gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=0, compresslevel=9) as gz:
            gz.write(data.getvalue().encode("utf-8"))
    elif path == "facts.parquet":
        pq.write_table(pa.Table.from_pylist(rows, schema=schema), out, compression="zstd",
                       compression_level=3, use_dictionary=False, version="2.6",
                       write_statistics=True, row_group_size=10000)
    else:
        raise ValueError("Unsupported public artifact")
    return out.getvalue()


def encode(rows, path):
    return _encode(rows, path, COLUMNS, SCHEMA)


def make_assets(rows):
    blobs = {path: encode(rows, path) for path in FORMATS}
    require(all(0 < len(blob) < LIMIT for blob in blobs.values()), "Large public artifact unsupported")
    descriptors = {path: f.descriptor(path, blob) | dict(rows=len(rows), format=FORMATS[path][0],
                   compression=FORMATS[path][1], schema=CONTRACT) for path, blob in blobs.items()}
    return descriptors, blobs


def stage_evidence(manifest, entry):
    stage = manifest["private_staging_evidence"]
    srec = dict(dataset_id=stage["dataset_id"], version=stage["version"], base_uri="https://private.invalid/",
                previous_sha256=stage["previous_sha256"], semantic_version=stage["semantic_version"],
                semantic_sha256=stage["semantic_sha256"], manifest_sha256=manifest["staging_manifest_sha256"])
    m.manifest_for(srec, entry, lambda _: f.json_bytes(stage))
    require(manifest["dataset_id"] == stage["dataset_id"] and manifest["version"] == stage["version"]
            and stage["semantic_sha256"] == s.digest(entry) and stage["semantic_version"] == entry["semantic_version"],
            "Staging/public identity mismatch")
    m.source_rights(stage, entry)
    require(m.plan_review(srec, stage, entry) == manifest["staging_plan_review_sha256"]
            and s.digest(rights.REVIEWS[(stage["dataset_id"],stage["version"])]) == manifest["rights_review_sha256"],
            "Changed staging or rights review evidence")
    return stage


def prepare(root, dataset, version, base_uri):
    """Read and replay exact private staging; return candidate bytes, not approval."""
    verified = m.validate_local_bundle(root, dataset, version)
    require(not verified.publication and verified.classification == "official_candidate_staging",
            "Synthetic staging cannot enter the public profile")
    root = Path(root)
    sem = s.load_json(root/"registry.json")["semantic"]
    entry = next(x for x in sem["entries"] if x["dataset_id"] == dataset
                 and s.digest(x) == verified.semantic_sha256)
    stage = canonical((root/"releases"/dataset/version/"manifest.json").read_bytes())
    rows = []
    for values in verified.rows:
        row = dict(zip(m.COLUMNS, values))
        precision = f.parse(stage["rights"]["sources"][row["source_id"]]["coverage"])["units"][row["indicator_id"]]["factor"]
        facts = {k: row[k] for k in COLUMNS if k not in NUMERIC}
        rows.append(facts | dict(value=row["integer_value"], precision_persons=precision))
    checked_facts(rows, entry, stage)
    assets, blobs = make_assets(rows)
    manifest = dict(contract=CONTRACT, dataset_id=dataset, version=version, semantic=entry,
                    semantic_sha256=verified.semantic_sha256, staging_manifest_sha256=verified.manifest_sha256,
                    staging_plan_review_sha256=verified.plan_review_sha256,
                    rights_review_sha256=s.digest(rights.REVIEWS[(dataset,version)]),
                    private_staging_evidence=stage, display_targets=display_pins(entry), artifacts=assets)
    stage_evidence(manifest, entry)
    blob = f.json_bytes(manifest)
    require(len(blob) < LIMIT, "Large public manifest unsupported")
    f.base_uri(base_uri)
    m.scoped_url(base_uri, False)
    record = dict(contract=CONTRACT, dataset_id=dataset, version=version, base_uri=base_uri,
                  manifest_sha256=f.digest(blob))
    return record, {"manifest.json": blob, **blobs}


def quality(record, manifest, *, contract=CONTRACT):
    key = record["dataset_id"],record["version"]
    review = QUALITY_REVIEWS.get(key)
    require(type(review) is dict, "No trusted separate public release quality review")
    fields(review, {"contract","status","manifest_sha256","semantic_sha256","staging_manifest_sha256",
                    "reviewer","evidence_url","reviewed","expires","rationale"})
    require(review["contract"] == contract and review["status"] == "approved"
            and review["manifest_sha256"] == record["manifest_sha256"]
            and all(review[k] == manifest[k] for k in ("semantic_sha256","staging_manifest_sha256"))
            and all(nonblank(review[k]) for k in ("reviewer","evidence_url","rationale")),
            "Public quality review differs from exact candidate")
    m.scoped_url(review["evidence_url"], False)
    plan = m.PLAN_REVIEWS[key]
    reviewed, expires = map(o.day, (review["reviewed"],review["expires"]))
    require(max(o.day(plan["reviewed"]), *(o.day(x["reviewed"]) for x in rights.REVIEWS[key].values()))
            <= reviewed <= s.date_today() < expires
            <= min(o.day(plan["expires"]), *(o.day(x["expires"]) for x in rights.REVIEWS[key].values()))
            and (expires-reviewed).days <= 365, "Stale or inconsistent public quality review")
    return deepcopy(review)


@dataclass(frozen=True)
class VerifiedPublic:
    dataset_id: str
    version: str
    manifest_sha256: str
    facts: tuple
    artifacts: tuple
    display: tuple
    quality_review: dict
    publication: bool = True


def validate(record, dataset, version, reader):
    """Verify exact pin and trusted decisions BEFORE reading public data assets."""
    fields(record, {"contract","dataset_id","version","base_uri","manifest_sha256"})
    require(record["contract"] == CONTRACT and (dataset,version) == (record["dataset_id"],record["version"])
            and version == "1", "Unsupported/unregistered public version")
    f.base_uri(record["base_uri"])
    m.scoped_url(record["base_uri"], False)
    base = record["base_uri"]
    blob = reader(base+"manifest.json")
    require(type(blob) is bytes and 0 < len(blob) < LIMIT and f.digest(blob) == record["manifest_sha256"], "Public manifest checksum mismatch")
    manifest = canonical(blob)
    fields(manifest, {"contract","dataset_id","version","semantic","semantic_sha256","staging_manifest_sha256",
                     "staging_plan_review_sha256","rights_review_sha256","private_staging_evidence","display_targets","artifacts"})
    require(all(manifest[k] == record[k] for k in ("contract","dataset_id","version")),
            "Public manifest identity mismatch")
    entry = manifest["semantic"]
    s.validate_multisource_registry(dict(schema_version=s.MULTISOURCE_VERSION,
        binding_profile=s.MULTISOURCE_BINDING,entries=[entry],bindings=[]))
    require(s.digest(entry) == manifest["semantic_sha256"] and entry["dataset_id"] == dataset
            and manifest["display_targets"] == display_pins(entry), "Changed semantics or display targets")
    stage = stage_evidence(manifest, entry)
    profile(entry, stage)
    quality_review = quality(record, manifest)
    display = verified_display(entry)
    fields(manifest["artifacts"], set(FORMATS))
    blobs = {}
    for path, (fmt, compression) in FORMATS.items():
        item = manifest["artifacts"][path]
        fields(item, {"path","sha256","bytes","rows","format","compression","schema"})
        require(item["path"] == path and item["format"] == fmt and item["compression"] == compression
                and item["schema"] == CONTRACT and type(item["bytes"]) is int and 0 < item["bytes"] < LIMIT,
                "Invalid public artifact descriptor")
        blobs[path] = f.item_bytes(reader,base,{k:item[k] for k in ("path","sha256","bytes")})
    rows = canonical(blobs["facts.json"])
    checked_facts(rows, entry, stage)
    descriptors, expected = make_assets(rows)
    require(manifest["artifacts"] == descriptors and blobs == expected, "Chart/table/download data or encoding mismatch")
    return VerifiedPublic(dataset,version,record["manifest_sha256"],tuple(rows),
        tuple((base+path,descriptors[path]["sha256"]) for path in FORMATS),tuple(display),quality_review)


def write_private(output, record, blobs):
    root = Path(output)
    root.mkdir(mode=0o700, parents=False, exist_ok=False)
    (root/"release").mkdir(mode=0o700)
    for path, blob in {"registry.json": f.json_bytes(record), **{"release/"+k:v for k,v in blobs.items()}}.items():
        with (root/path).open("xb") as file:
            file.write(blob)
        (root/path).chmod(0o600)


def validate_local(root, dataset, version):
    root = Path(root).resolve()
    record = canonical((root/"registry.json").read_bytes())
    release = root/"release"
    require(release.resolve() == release and release.is_dir()
            and {x.name for x in release.iterdir()} == {"manifest.json", *FORMATS},
            "Unexpected or missing release asset; raw/private material is not publishable")
    def reader(uri):
        require(uri.startswith(record["base_uri"]), "Unregistered URI")
        suffix = uri[len(record["base_uri"]):]
        require(suffix in {"manifest.json", *FORMATS}, "Unregistered artifact")
        target = root/"release"/suffix
        require(target.resolve() == target and target.is_file() and 0 < target.stat().st_size < LIMIT,
                "Unsafe, absent or oversized artifact")
        return target.read_bytes()
    return validate(record, dataset, version, reader)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("prepare","verify"):
        cmd = commands.add_parser(action)
        cmd.add_argument("root", type=Path)
        cmd.add_argument("dataset")
        cmd.add_argument("version")
        if action == "prepare":
            cmd.add_argument("base_uri")
            cmd.add_argument("output",type=Path)
    args = parser.parse_args()
    try:
        if args.action == "prepare":
            record, blobs = prepare(args.root,args.dataset,args.version,args.base_uri)
            write_private(args.output,record,blobs)
            print("Private candidate only; publication NOT approved. Manifest:",record["manifest_sha256"])
        else:
            verified = validate_local(args.root,args.dataset,args.version)
            print(f"Public admission passed for {len(verified.facts)} rows; manifest {verified.manifest_sha256}. No upload performed.")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
