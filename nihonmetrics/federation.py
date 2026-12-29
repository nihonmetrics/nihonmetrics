"""Version 1 synthetic release boundary. No networking or publishing."""
import csv
import gzip
import hashlib
import io
import json
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

import pyarrow as pa
import pyarrow.parquet as pq

from . import rights
from .rights import fields, require, nonblank

CONTRACT = "1.0.0"
ENCODER = "pyarrow-25.0.1"
COLUMNS = ("period", "geography", "value", "state")
SCHEMA = pa.schema([pa.field("period", pa.string(), nullable=False),
                    pa.field("geography", pa.string(), nullable=False),
                    pa.field("value", pa.int64()),
                    pa.field("state", pa.string(), nullable=False)])
ID = r"[a-z][a-z0-9]*(?:\.[a-z][a-z0-9]*)+"
LANGUAGES = {"en", "ja", "zh", "ko"}
FORMATS = {"csv.gz": ("csv", "gzip"), "parquet": ("parquet", "zstd")}


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("utf-8")


def parse(blob):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "Duplicate JSON key")
        return result
    return json.loads(blob, object_pairs_hook=unique)


def token(value, pattern):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def sha(value):
    require(token(value, r"[0-9a-f]{64}"), "Invalid checksum")


def ident(value):
    require(token(value, ID), "Invalid stable ID")


def version(value):
    require(token(value, r"[1-9][0-9]{0,8}"), "Invalid dataset version")
    return int(value)


def safe_path(path):
    require(token(path, r"[A-Za-z0-9_-]+(?:[.][A-Za-z0-9_-]+)*(?:/[A-Za-z0-9_-]+(?:[.][A-Za-z0-9_-]+)*)*"),
            "Unsafe relative path")


def base_uri(uri):
    require(nonblank(uri), "Missing release location")
    parts = urlsplit(uri)
    require(parts.scheme == "https" and parts.hostname and parts.username is None
            and not parts.query and not parts.fragment and uri.endswith("/")
            and not any(c.isspace() for c in uri), "Invalid release location")


def period_index(period, grain):
    if grain == "annual":
        require(token(period, r"[0-9]{4}") and int(period) > 0, "Invalid annual period")
        return int(period)
    require(grain == "monthly" and token(period, r"[0-9]{4}-(0[1-9]|1[0-2])")
            and int(period[:4]) > 0, "Invalid monthly period")
    return int(period[:4]) * 12 + int(period[5:]) - 1


def item_bytes(reader, base, item):
    fields(item, {"path", "sha256", "bytes"})
    safe_path(item["path"])
    sha(item["sha256"])
    require(type(item["bytes"]) is int and item["bytes"] > 0, "Invalid byte size")
    blob = reader(base + item["path"])
    require(isinstance(blob, bytes) and len(blob) == item["bytes"]
            and digest(blob) == item["sha256"], "Artifact size or checksum mismatch")
    return blob


def descriptor(path, blob):
    return {"path": path, "bytes": len(blob), "sha256": digest(blob)}


def validate_catalog(catalog):
    fields(catalog, {"version", "datasets"})
    require(catalog["version"] == CONTRACT and type(catalog["datasets"]) is dict
            and catalog["datasets"], "Incompatible catalog")
    for dataset, spec in catalog["datasets"].items():
        ident(dataset)
        fields(spec, {"domain", "indicator_id", "grain", "geography", "fields"})
        require(spec["domain"] in {"demographics", "economy"} and dataset.startswith("mock." + spec["domain"] + "."),
                "Unregistered synthetic domain")
        ident(spec["indicator_id"])
        require(spec["indicator_id"] == dataset + ".count", "Invalid indicator ID")
        require(spec["grain"] in {"annual", "monthly"} and spec["geography"] == "MOCK",
                "Unsupported grain or geography")
        fields(spec["fields"], set(COLUMNS))
        for name, dtype in zip(COLUMNS, ("string", "string", "int64", "string")):
            field = spec["fields"][name]
            fields(field, {"id", "type", "unit", "definition", "original_ja", "original_field", "localized"})
            require(field["id"] == dataset + "." + name and field["type"] == dtype, "Invalid field ID/type")
            require(all(nonblank(field[k]) for k in ("unit", "definition", "original_ja", "original_field")),
                    "Missing semantic definition")
            fields(field["localized"], LANGUAGES)
            for loc in field["localized"].values():
                fields(loc, {"label", "description", "translation_provenance", "human_review"})
                require(all(nonblank(loc[k]) for k in ("label", "description", "translation_provenance"))
                        and loc["human_review"] is False, "Invalid synthetic translation status")


def encode(rows, fmt):
    require(pa.__version__ == "25.0.1", "Incompatible Parquet encoder")
    out = io.BytesIO()
    if fmt == "csv.gz":
        text = io.StringIO(newline="")
        writer = csv.DictWriter(text, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        with gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=0, compresslevel=9) as f:
            f.write(text.getvalue().encode("utf-8"))
    elif fmt == "parquet":
        pq.write_table(pa.Table.from_pylist(rows, schema=SCHEMA), out,
                       compression="zstd", compression_level=3, use_dictionary=False,
                       version="2.6", write_statistics=True, row_group_size=10000)
    else:
        raise ValueError("Unsupported format")
    return out.getvalue()


def decode(blob, fmt):
    if fmt == "csv.gz":
        reader = csv.DictReader(io.StringIO(gzip.decompress(blob).decode("utf-8"), newline=""))
        require(reader.fieldnames == list(COLUMNS), "CSV schema mismatch")
        rows = []
        for row in reader:
            fields(row, set(COLUMNS))
            value = row["value"]
            require(value == "" or token(value, r"0|[1-9][0-9]*"), "Noncanonical CSV integer")
            row["value"] = None if value == "" else int(value)
            rows.append(row)
        return rows
    file = pq.ParquetFile(io.BytesIO(blob))
    require(file.schema_arrow == SCHEMA, "Parquet schema mismatch")
    for i in range(file.metadata.num_row_groups):
        group = file.metadata.row_group(i)
        require(all(group.column(j).compression == "ZSTD" for j in range(group.num_columns)),
                "Parquet compression mismatch")
    return file.read().to_pylist()


@dataclass(frozen=True)
class VerifiedRelease:
    dataset_id: str
    version: str
    manifest_sha256: str
    rows: tuple
    downloads: tuple
    citations: tuple


def catalog_digest(catalog, dataset):
    """Bind only the selected dataset definition, independent of other domains."""
    return digest(json_bytes({"version": catalog["version"],
                              "dataset": catalog["datasets"][dataset]}))


def check_registry(registry, previous=None):
    fields(registry, {"contract", "catalog", "releases"})
    require(registry["contract"] == CONTRACT, "Incompatible registry contract")
    validate_catalog(registry["catalog"])
    require(type(registry["releases"]) is list and registry["releases"], "Empty registry")
    records = {}
    locations = set()
    for record in registry["releases"]:
        fields(record, {"dataset_id", "version", "base_uri", "manifest_sha256", "previous_sha256"})
        dataset, revision = record["dataset_id"], record["version"]
        ident(dataset)
        number = version(revision)
        require(dataset in registry["catalog"]["datasets"], "Unknown dataset")
        key = (dataset, revision)
        require(key not in records, "Duplicate release/version conflict")
        sha(record["manifest_sha256"])
        base_uri(record["base_uri"])
        require(record["base_uri"] not in locations, "Duplicate release location")
        locations.add(record["base_uri"])
        if number == 1:
            require(record["previous_sha256"] is None, "Invalid initial predecessor")
        else:
            parent = records.get((dataset, str(number-1)))
            require(parent and record["previous_sha256"] == parent["manifest_sha256"],
                    "Missing or conflicting predecessor")
        records[key] = record
    require(set(registry["catalog"]["datasets"]) == {k[0] for k in records}, "Incomplete registry")
    if previous is not None:
        old = check_registry(previous)
        require(previous["catalog"]["version"] == registry["catalog"]["version"]
                and all(registry["catalog"]["datasets"].get(k) == v
                        for k, v in previous["catalog"]["datasets"].items()),
                "Existing catalog definition changed; migration required")
        for key, record in old.items():
            require(key in records and all(records[key][k] == record[k]
                    for k in record if k != "base_uri"), "Immutable release changed or removed")
    return records


def checked_rows(rows, spec, start, end, gaps):
    require(type(rows) is list and rows, "Empty release")
    points = []
    for row in rows:
        fields(row, set(COLUMNS))
        points.append(period_index(row["period"], spec["grain"]))
        require(row["geography"] == spec["geography"], "Unregistered geography")
        require((row["state"] == "observed" and type(row["value"]) is int
                 and 0 <= row["value"] < 2**63)
                or (row["state"] in {"suppressed", "not_available", "not_applicable"}
                    and row["value"] is None), "Invalid observation or missingness")
    require(points == sorted(set(points)), "Duplicate or unsorted periods")
    require(set(points).isdisjoint(gaps) and set(points) | gaps == set(range(start, end+1)),
            "Coverage mismatch or undeclared gap")


def validate_release(registry, record, reader):
    """Resolve only a pinned release. Reader is supplied by the trusted consumer."""
    records = check_registry(registry)
    key = (record["dataset_id"], record["version"])
    require(records.get(key) == record, "Unregistered release")
    base = record["base_uri"]
    blob = reader(base + "manifest.json")
    require(digest(blob) == record["manifest_sha256"], "Manifest checksum mismatch")
    m = parse(blob)
    fields(m, {"contract", "synthetic", "dataset_id", "version", "domain", "previous_sha256",
               "catalog_sha256", "dependencies", "coverage", "revision_note", "rights",
               "raw", "partitions"})
    require(m["contract"] == CONTRACT and m["synthetic"] is True
            and (m["dataset_id"], m["version"]) == key
            and m["previous_sha256"] == record["previous_sha256"], "Incompatible manifest identity")
    spec = registry["catalog"]["datasets"][key[0]]
    require(m["domain"] == spec["domain"] and m["catalog_sha256"] == catalog_digest(registry["catalog"], key[0]),
            "Catalog or domain mismatch")
    require(m["dependencies"] == {"core": CONTRACT, "catalog": CONTRACT, "encoder": ENCODER,
                                  "transform": "mock-identity-v1", "joins": [], "datasets": []},
            "Incompatible dependency or unsupported join")
    require(nonblank(m["revision_note"]), "Missing revision explanation")
    coverage = m["coverage"]
    fields(coverage, {"grain", "earliest", "latest", "gaps"})
    require(coverage["grain"] == spec["grain"] and type(coverage["gaps"]) is dict, "Invalid coverage")
    start, end = [period_index(coverage[k], spec["grain"]) for k in ("earliest", "latest")]
    require(start <= end, "Reversed coverage")
    gaps = {period_index(p, spec["grain"]) for p, reason in coverage["gaps"].items() if nonblank(reason)}
    require(len(gaps) == len(coverage["gaps"]) and gaps <= set(range(start, end+1)), "Invalid gaps")
    if version(key[1]) > 1:
        predecessor = records[(key[0], str(version(key[1])-1))]
        prior = reader(predecessor["base_uri"] + "manifest.json")
        require(digest(prior) == predecessor["manifest_sha256"], "Predecessor checksum mismatch")
        prior = parse(prior)
        require(prior["coverage"]["grain"] == spec["grain"]
                and start <= period_index(prior["coverage"]["earliest"], spec["grain"])
                and end >= period_index(prior["coverage"]["latest"], spec["grain"]),
                "Historical coverage shrank")
    rights_request = m["rights"]
    require((rights_request["dataset_id"], rights_request["version"]) == key, "Rights identity mismatch")
    rights.check_rights(rights_request)
    sources = rights_request["sources"]
    # V1 is the one-source synthetic aggregate slice. Multiple sources require
    # reviewed row-to-source mapping and compatibility work before activation.
    require(len(sources) == 1 and m["raw"].keys() == sources.keys(), "Raw source inventory mismatch")
    source_id, scope = next(iter(sources.items()))
    require(scope["coverage"] == json_bytes(coverage).decode().strip()
            and scope["gaps"] == json_bytes(coverage["gaps"]).decode().strip(),
            "Rights coverage mismatch")
    raw = m["raw"][source_id]
    fields(raw, {"snapshot", "terms"})
    original = item_bytes(reader, base, raw["snapshot"])
    terms = item_bytes(reader, base, raw["terms"])
    require(raw["snapshot"]["path"] != raw["terms"]["path"]
            and all(item["path"] != "manifest.json" for item in raw.values()), "Duplicate raw path")
    require(digest(original) == scope["snapshot_sha256"] and digest(terms) == scope["terms_sha256"],
            "Source or terms evidence mismatch")
    source_rows = parse(original)
    checked_rows(source_rows, spec, start, end, gaps)
    rows, downloads, seen = [], [], {"manifest.json", raw["snapshot"]["path"], raw["terms"]["path"]}
    require(type(m["partitions"]) is list and m["partitions"], "Missing partitions")
    next_period = start
    for part in m["partitions"]:
        fields(part, {"start", "end", "artifacts"})
        a, b = [period_index(part[k], spec["grain"]) for k in ("start", "end")]
        require(a == next_period and a <= b <= end, "Partition overlap or omission")
        next_period = b + 1
        fields(part["artifacts"], set(FORMATS))
        decoded = {}
        for fmt, (format_name, compression) in FORMATS.items():
            asset = part["artifacts"][fmt]
            fields(asset, {"path", "sha256", "bytes", "rows", "format", "compression", "schema"})
            require(asset["format"] == format_name and asset["compression"] == compression
                    and asset["schema"] == CONTRACT and asset["path"].endswith("." + fmt)
                    and asset["path"] not in seen, "Artifact contract mismatch")
            seen.add(asset["path"])
            content = item_bytes(reader, base, {k: asset[k] for k in ("path", "sha256", "bytes")})
            decoded[fmt] = decode(content, fmt)
            require(type(asset["rows"]) is int and asset["rows"] == len(decoded[fmt])
                    and content == encode(decoded[fmt], fmt), "Artifact count or encoding mismatch")
            downloads.append((fmt, base + asset["path"], asset["sha256"], content))
        require(decoded["csv.gz"] == decoded["parquet"], "Formats contain different rows")
        actual = decoded["csv.gz"]
        # No rows may cross a partition boundary, including suppressed rows.
        require(all(a <= period_index(row["period"], spec["grain"]) <= b for row in actual),
                "Rows outside partition")
        rows.extend(actual)
    require(next_period == end+1 and rows == source_rows, "Partition coverage or transform mismatch")
    return VerifiedRelease(*key, record["manifest_sha256"],
                           tuple(tuple(row[k] for k in COLUMNS) for row in rows),
                           tuple(downloads), tuple(scope[k] for k in ("citation", "transformation", "api_credit")))


def resolve(registry, dataset, revision, reader):
    records = check_registry(registry)
    require((dataset, revision) in records, "Unknown release selection")
    return validate_release(registry, records[(dataset, revision)], reader)


@dataclass(frozen=True)
class SemanticRelease:
    """Semantically bound synthetic release; never an official publication."""
    release: VerifiedRelease
    semantic_version: str
    semantic_sha256: str
    synthetic: bool = True


def resolve_semantic(registry, semantic_registry, dataset, revision, reader):
    """Semantic binding profile 1.0 wraps immutable v1 release manifests.

    Both registries must be trusted core inputs. Sidecar pins preserve the
    original manifest bytes and prevent silent semantic substitution.
    """
    from . import semantic as s

    entries, bindings = s.validate_registry(semantic_registry)
    records = check_registry(registry)
    require(set(bindings) == set(records) and all(
            bindings[k]["manifest_sha256"] == v["manifest_sha256"] for k,v in records.items()),
            "Incomplete or mismatched semantic release inventory")
    key = dataset, revision
    record, binding = records.get(key), bindings.get(key)
    require(record and binding and record["manifest_sha256"] == binding["manifest_sha256"],
            "Missing or mismatched semantic release binding")
    entry = entries[(dataset, binding["semantic_version"])]
    spec = registry["catalog"]["datasets"][dataset]
    require(entry["classification"] == "synthetic" and entry["domain"] == spec["domain"],
            "Official or mismatched semantic release prohibited")
    url = record["base_uri"] + "manifest.json"
    manifest_bytes = reader(url)
    require(digest(manifest_bytes) == record["manifest_sha256"], "Manifest checksum mismatch")
    # Reuse exactly the pinned bytes for the original validator.
    verified = validate_release(registry, record, lambda u: manifest_bytes if u == url else reader(u))
    manifest = parse(manifest_bytes)
    coverage = manifest["coverage"]
    require(entry["time"]["grain"] == spec["grain"] and entry["time"]["calendar"] == "gregorian"
            and entry["geography"] == {"system":"mock.geo","version":"1","level":"other","codes":[spec["geography"]]}
            and entry["coverage"] == {"earliest":coverage["earliest"], "latest":coverage["latest"],
                "gaps":[{"period":p,"geography":spec["geography"],"reason":r}
                        for p,r in sorted(coverage["gaps"].items())], "breaks":[]},
            "Semantic coverage, geography or time mismatch")
    fmap = {f["name"]:f for f in entry["fields"]}
    require(set(fmap) == set(COLUMNS) and len(entry["indicators"]) == 1, "Unsupported v1 semantic field profile")
    require(entry["row_grain"] == [fmap["period"]["id"],fmap["geography"]["id"]], "Incompatible v1 grain")
    for name, role, dtype, units in (
        ("period","period","string",{"period"}), ("geography","geography","string",{"code"}),
        ("value","value","integer",s.COUNTS), ("state","state","string",{"code"}),
    ):
        field = fmap[name]
        legacy_unit = "count" if role == "value" else "period" if role == "period" else "code"
        require(spec["fields"][name]["unit"] == legacy_unit
                and field["id"] == spec["fields"][name]["id"] and field["role"] == role
                and field["datatype"] == dtype and field["unit"] in units, "Incompatible physical/semantic field")
    indicator = entry["indicators"][0]
    require(indicator["id"] == spec["indicator_id"] and indicator["measure"]["kind"] == "count",
            "Incompatible v1 indicator/measure")
    scopes = manifest["rights"]["sources"]
    require({source["id"] for source in entry["sources"]} == set(scopes), "Semantic source inventory mismatch")
    for source in entry["sources"]:
        scope = scopes[source["id"]]
        require(all(source[k] == scope[k] for k in ("publisher","table_id","source_url","revision",
                    "released","retrieved","snapshot_sha256")) and source["rights_scope_sha256"] == s.digest(scope),
                "Semantic source or rights scope mismatch")
    for name, field in fmap.items():
        require(field["source_columns"] == [{"source_id":next(iter(scopes)),
                    "original_field":spec["fields"][name]["original_field"],
                    "label_ja":spec["fields"][name]["original_ja"]}], "Semantic source column mismatch")
    s.validate_observations(entry, [dict(zip(COLUMNS,row)) for row in verified.rows])
    return SemanticRelease(verified, binding["semantic_version"], binding["semantic_sha256"])
