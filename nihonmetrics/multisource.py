"""Federated release contract v2: offline multi-source validation, NOT publication.

Original bytes and the exact source mapping are independently pinned. Only
core-controlled review inventories and versioned adapters can admit a bundle.
The legacy synthetic v1 readers and writers do not accept this contract.
"""
import csv
import gzip
import io
from dataclasses import dataclass
from datetime import datetime
from fractions import Fraction
from pathlib import Path
from urllib.parse import urlsplit

import pyarrow as pa
import pyarrow.parquet as pq

from . import comparability as c, federation as f, observations as o, rights, semantic as s
from .rights import fields, nonblank, require
from .population_totals import adapters as population_total_adapters
from .population_total_reviews import PLAN_REVIEWS as TOTAL_PLAN_REVIEWS
from .population_history_reviews import PLAN_REVIEWS as HISTORY_PLAN_REVIEWS
from .population_history_correction_reviews import PLAN_REVIEWS as CORRECTED_HISTORY_PLAN_REVIEWS
from .population_archive1920_reviews import PLAN_REVIEWS as EARLY_ARCHIVE_PLAN_REVIEWS
from .population_censusbase2025_reviews import PLAN_REVIEWS as CENSUSBASE_2025_PLAN_REVIEWS
from .population_precensus_reviews import PLAN_REVIEWS as PRECENSUS_PLAN_REVIEWS
from .population_history import ADAPTER as HISTORY_ADAPTER, decode_source as history_adapter

from .population_history_localization import ADAPTER as HISTORY_JA_ADAPTER, decode_source as history_ja_adapter

from .population_archive1972 import ADAPTER as ARCHIVE_1972_ADAPTER, decode_source as archive_1972_adapter

from .population_archive1920 import ADAPTER as ARCHIVE_1920_ADAPTER, decode_source as archive_1920_adapter

from .population_censusbase2025 import ADAPTER as CENSUSBASE_2025_ADAPTER, decode_source as censusbase_2025_adapter

from .population_precensus_original import ADAPTER as PRECENSUS_ADAPTER, decode_source as precensus_adapter

PLAN_REVIEWS = TOTAL_PLAN_REVIEWS | HISTORY_PLAN_REVIEWS | CORRECTED_HISTORY_PLAN_REVIEWS | EARLY_ARCHIVE_PLAN_REVIEWS | CENSUSBASE_2025_PLAN_REVIEWS | PRECENSUS_PLAN_REVIEWS

CONTRACT = "2.0.0"
DEPENDENCIES = {"release": CONTRACT, "semantic": s.MULTISOURCE_VERSION,
                "normalizer": CONTRACT, "encoder": f.ENCODER, "joins": [], "datasets": []}
# Source-specific candidate decoders only; registration is NOT plan or rights approval.
# Keys are immutable adapter version IDs; values decode EXACT original bytes
# into (legacy-shaped source envelope, original row locators).
OFFICIAL_ADAPTERS = population_total_adapters() | {HISTORY_ADAPTER: history_adapter,
                                                   HISTORY_JA_ADAPTER: history_ja_adapter,
                                                   ARCHIVE_1972_ADAPTER: archive_1972_adapter,
                                                   ARCHIVE_1920_ADAPTER: archive_1920_adapter,
                                                   CENSUSBASE_2025_ADAPTER: censusbase_2025_adapter,
                                                   PRECENSUS_ADAPTER: precensus_adapter}
SYNTHETIC_ADAPTER = "fictional-json-v1"
CLASSIFICATIONS = {"synthetic": "synthetic_multisource_staging",
                   "official_candidate": "official_candidate_staging"}
PROFILE_FIELDS = {"contract", "dataset_id", "semantic_version", "semantic_sha256", "source_id",
                  "source_revision", "snapshot_sha256", "columns", "periods", "geography",
                  "dimensions", "series", "measures", "statuses", "missing_tokens"}
RECORD_FIELDS = {"dataset_id", "version", "base_uri", "manifest_sha256", "previous_sha256",
                 "semantic_version", "semantic_sha256"}
MANIFEST_FIELDS = {"contract", "classification", "dataset_id", "version", "domain",
                   "previous_sha256", "semantic_version", "semantic_sha256", "dependencies",
                   "publication_enabled", "revision_note", "coverage", "rights", "raw",
                   "overlaps", "artifacts"}
SCHEMA = pa.schema(list(o.SCHEMA) + [pa.field("source_locator", pa.string(), nullable=False)])
COLUMNS = SCHEMA.names


def fictional(url):
    s.https(url)
    return urlsplit(url).hostname.endswith(".example.invalid")


def scoped_url(url, synthetic):
    require(fictional(url) == synthetic, "Fictional/official URL classification mismatch")


def check_registry(registry, previous=None):
    fields(registry, {"contract", "semantic", "releases"})
    require(registry["contract"] == CONTRACT, "Incompatible multi-source registry")
    entries, _ = s.validate_multisource_registry(registry["semantic"])
    require(type(registry["releases"]) is list and registry["releases"], "Empty release registry")
    records, locations = {}, set()
    for record in registry["releases"]:
        fields(record, RECORD_FIELDS)
        dataset, version = record["dataset_id"], record["version"]
        key = dataset, version
        number = f.version(version)
        f.sha(record["manifest_sha256"])
        entry = entries.get((dataset, record["semantic_version"]))
        require(entry and s.digest(entry) == record["semantic_sha256"], "Unpinned semantic version")
        f.base_uri(record["base_uri"])
        scoped_url(record["base_uri"], entry["classification"] == "synthetic")
        require(key not in records and not any(record["base_uri"].startswith(x) or x.startswith(record["base_uri"])
                    for x in locations), "Conflicting version or location")
        parent = records.get((dataset, str(number-1)))
        if number == 1:
            require(record["previous_sha256"] is None, "Initial release has predecessor")
        else:
            require(parent and record["previous_sha256"] == parent["manifest_sha256"]
                    and f.version(record["semantic_version"]) >= f.version(parent["semantic_version"]),
                    "Missing/conflicting predecessor or semantic rollback")
        records[key] = record
        locations.add(record["base_uri"])
    if previous is not None:
        _, old = check_registry(previous)
        s.validate_multisource_registry(registry["semantic"], previous["semantic"])
        require(all(key in records and all(records[key][k] == prior[k] for k in RECORD_FIELDS-{"base_uri"})
                    for key, prior in old.items()), "Immutable release changed or removed")
    return entries, records


def manifest_for(record, entry, reader):
    blob = reader(record["base_uri"] + "manifest.json")
    require(type(blob) is bytes and f.digest(blob) == record["manifest_sha256"], "Manifest checksum mismatch")
    manifest = f.parse(blob)
    fields(manifest, MANIFEST_FIELDS)
    require(blob == f.json_bytes(manifest), "Noncanonical manifest")
    require(manifest["contract"] == CONTRACT and manifest["classification"] == entry["classification"]
            and manifest["domain"] == entry["domain"]
            and all(manifest[k] == record[k] for k in RECORD_FIELDS-{"base_uri", "manifest_sha256"}),
            "Manifest or semantic identity mismatch")
    require(manifest["dependencies"] == DEPENDENCIES and manifest["publication_enabled"] is False,
            "Unsupported dependencies, join or publication request")
    require(nonblank(manifest["revision_note"]), "Missing revision explanation")
    return manifest


def plan_review(record, manifest, entry):
    """Bind all mappings, coverage, overlap choices and output bytes to a core decision."""
    key = record["dataset_id"], record["version"]
    review = PLAN_REVIEWS.get(key)
    require(type(review) is dict, "No trusted exact staging plan review")
    fields(review, {"contract", "classification", "manifest_sha256", "semantic_sha256", "status",
                    "reviewer", "evidence_url", "reviewed", "expires", "rationale"})
    synthetic = entry["classification"] == "synthetic"
    require(review["contract"] == CONTRACT and review["status"] == "approved"
            and review["classification"] == ("synthetic_fixture" if synthetic else "official_candidate")
            and review["manifest_sha256"] == record["manifest_sha256"]
            and review["semantic_sha256"] == record["semantic_sha256"]
            and all(nonblank(review[k]) for k in ("reviewer", "evidence_url", "reviewed", "expires", "rationale")),
            "Changed or incomplete staging plan review")
    scoped_url(review["evidence_url"], synthetic)
    reviewed, expires = map(o.day, (review["reviewed"], review["expires"]))
    latest = max(datetime.strptime(x["retrieved"],s.UTC_RETRIEVAL).date() for x in entry["sources"])
    require(latest <= reviewed <= s.date_today() < expires and (expires-reviewed).days <= 365,
            "Expired or inconsistent staging plan review")
    return s.digest(review)


def source_rights(manifest, entry):
    request = manifest["rights"]
    fields(request, {"dataset_id", "version", "sources"})
    key = manifest["dataset_id"], manifest["version"]
    require((request["dataset_id"], request["version"]) == key, "Rights identity mismatch")
    sources = {source["id"]:source for source in entry["sources"]}
    require(type(request["sources"]) is dict and type(manifest["raw"]) is dict
            and sources.keys() == request["sources"].keys() == manifest["raw"].keys(),
            "Incomplete exact source inventory")
    rights.check_rights(request)
    synthetic = entry["classification"] == "synthetic"
    for ident, source in sources.items():
        scope = request["sources"][ident]
        require(all(scope[k] == source[k] for k in ("publisher","table_id","source_url","revision",
                    "released","retrieved","snapshot_sha256"))
                and s.digest(scope) == source["rights_scope_sha256"], "Semantic source/rights scope mismatch")
        for url in (scope["source_url"], scope["terms_url"], rights.REVIEWS[key][ident]["evidence_url"]):
            scoped_url(url, synthetic)
    return sources


def inventory(entry, coverage):
    """Enumerate each declared period and typed series, including explicit per-series gaps."""
    fields(coverage, {"periods", "series", "gaps"})
    time, semcov = entry["time"], entry["coverage"]
    periods = coverage["periods"]
    require(type(periods) is list and periods and len(periods) <= o.LIMIT, "Missing global periods")
    by_period = {}
    prior = None
    breaks = {b["period"] for b in semcov["breaks"]}
    for period in periods:
        fields(period, {"id", "start", "end", "reference"})
        p = period["id"]
        low, high = o.bounds(p,time)
        require((o.day(period["start"]),o.day(period["end"])) == (low,high), "Global period bounds mismatch")
        if time["period_basis"] == "point":
            require(low <= o.day(period["reference"]) <= high, "Global reference outside period")
        else:
            require(period["reference"] is None, "Invalid interval reference")
        require(p not in by_period, "Duplicate global period")
        if prior:
            require(prior["end"] < period["start"], "Overlapping/unsorted global periods")
            if time["grain"] != "irregular":
                require(s.period_index(p,time) == s.period_index(prior["id"],time)+1, "Undeclared global period gap")
                if c.reference_anchor(_anchor(prior,time)) != c.reference_anchor(_anchor(period,time)):
                    require(p in breaks, "Reference convention change without methodology break")
        by_period[p] = period
        prior = period
    require(periods[0]["id"] == semcov["earliest"] and periods[-1]["id"] == semcov["latest"]
            and breaks <= by_period.keys(), "Global semantic coverage/break mismatch")
    fmap = {field["name"]:field for field in entry["fields"] if field["role"] in {"geography","dimension"}}
    geo = next(name for name,field in fmap.items() if field["role"] == "geography")
    require(type(coverage["series"]) is list and coverage["series"], "Missing global series")
    series = {}
    for item in coverage["series"]:
        fields(item, set(fmap))
        require(item[geo] in entry["geography"]["codes"], "Unsupported global geography")
        for name, field in fmap.items():
            require(type(item[name]) is type(o.field_type(item[name],field["datatype"])),
                    "Noncanonical global series type")
        key = o.canonical(item)
        require(key not in series, "Duplicate global series")
        series[key] = item
    require({item[geo] for item in series.values()} == set(entry["geography"]["codes"])
            and len(by_period)*len(series)*len(entry["indicators"]) <= o.LIMIT,
            "Incomplete or oversized global inventory")
    gaps = set()
    require(type(coverage["gaps"]) is list,"Invalid global gaps")
    for item in coverage["gaps"]:
        fields(item, {"period", "series", "reason"})
        key = item["period"],o.canonical(item["series"])
        require(key[0] in by_period and key[1] in series and key not in gaps
                and nonblank(item["reason"]), "Unknown, duplicate or unexplained series gap")
        gaps.add(key)
    # Geography-wide gaps must exactly agree with the canonical semantic metadata.
    computed = {(p,g) for p in by_period for g in entry["geography"]["codes"]
                if all((p,k) in gaps for k,item in series.items() if item[geo] == g)}
    require(computed == {(g["period"],g["geography"]) for g in semcov["gaps"]},
            "Semantic geography gaps differ from series inventory")
    expected = {(p,k) for p in by_period for k in series} - gaps
    require(expected, "Empty global observations")
    return by_period, series, expected


def _anchor(p, time):
    return dict(time, period_start=p["start"],period_end=p["end"],reference_date=p["reference"])


def scoped_coverage(mapping):
    """Canonical exact rights descriptor; avoid a semantic/rights hash cycle."""
    profile = {k:v for k,v in mapping["profile"].items() if k != "semantic_sha256"}
    return o.canonical({"coverage": mapping["coverage"], "profile_sha256": s.digest(profile),
                        "interpretation": mapping["interpretation"], "units": mapping["units"],
                        "adapter": mapping["adapter"], "series_gaps": mapping["series_gaps"]})


def _fictional_adapter(blob):
    payload = f.parse(blob)
    fields(payload, {"source", "locators"})
    return payload["source"], payload["locators"]


def exact_value(raw, dtype, conversion, canonical_unit):
    fields(conversion, {"source_unit", "factor"})
    factor = conversion["factor"]
    require(type(factor) is int, "Invalid exact conversion factor")
    if conversion["source_unit"] == canonical_unit and factor == 1:
        return o.field_type(raw, dtype)
    require(conversion["source_unit"] == "thousand_person" and canonical_unit == "person"
            and factor == 1000 and dtype == "integer", "Unsupported unit conversion")
    # Never round, infer precision, or create a binary float.
    literal = str(raw) if type(raw) is int else raw
    o.field_type(literal, "decimal")
    scaled = Fraction(literal)*factor
    require(scaled.denominator == 1, "Inexact person conversion")
    return o.field_type(scaled.numerator, "integer")


def replay_source(entry, source, scope, mapping, raw_bytes, global_periods, global_series, data_version):
    fields(mapping, {"contract", "adapter", "coverage", "series_gaps", "interpretation", "units", "profile"})
    fields(mapping["coverage"], {"earliest", "latest", "gaps", "breaks"})
    fields(mapping["profile"], PROFILE_FIELDS)
    require(type(mapping["profile"]["periods"]) is dict and type(mapping["profile"]["series"]) is list
            and type(mapping["profile"]["geography"]) is dict, "Invalid source inventory")
    require(mapping["contract"] == CONTRACT and scope["coverage"] == scoped_coverage(mapping)
            and scope["gaps"] == o.canonical(mapping["coverage"]["gaps"]), "Changed source mapping/coverage scope")
    interpretation = mapping["interpretation"]
    fields(interpretation, {"meaning_sha256","canonical_meaning","population_scope_ja","methodology_ja","geography_ja","evidence_url"})
    require(interpretation["meaning_sha256"] == s.digest(s.meaning(entry))
            and interpretation["canonical_meaning"] == s.meaning(entry)
            and all(nonblank(interpretation[k]) for k in ("population_scope_ja","methodology_ja","geography_ja","evidence_url")),
            "Source interpretation not bound to semantics")
    synthetic = entry["classification"] == "synthetic"
    scoped_url(interpretation["evidence_url"],synthetic)
    p = mapping["profile"]
    require(p["contract"] == o.VERSION and (p["dataset_id"],p["semantic_version"],p["semantic_sha256"]) ==
            (entry["dataset_id"],entry["semantic_version"],s.digest(entry))
            and (p["source_id"],p["source_revision"],p["snapshot_sha256"]) ==
            (source["id"],source["revision"],source["snapshot_sha256"])
            and f.digest(raw_bytes) == source["snapshot_sha256"], "Source mapping pin mismatch")
    require(all(global_periods.get(x["id"]) == x for x in p["periods"].values())
            and all(o.canonical(x) in global_series for x in p["series"]), "Source period or series differs from global inventory")
    require(all(b in entry["coverage"]["breaks"] for b in mapping["coverage"]["breaks"]),
            "Source methodology break missing from canonical coverage")
    # Project only the explicitly supported source geography and coverage, not
    # its canonical definition, IDs, fields, or source revision.
    local = dict(entry, coverage=mapping["coverage"],
                 geography=dict(entry["geography"],codes=sorted(set(p["geography"].values()))))
    s.validate_entry(local)
    local_periods = sorted(p["periods"].values(),key=lambda x:x["start"])
    _,_,local_expected = inventory(local,{"periods":local_periods,"series":p["series"],
                                          "gaps":mapping["series_gaps"]})
    indicators = {i["id"]:i for i in entry["indicators"]}
    fields(mapping["units"],set(indicators))
    for ident, unit in mapping["units"].items():
        fields(unit, {"source_unit", "factor"})
        # Validate conversion even when every observation is missing.
        dtype = next(x["datatype"] for x in entry["fields"] if x["id"] == indicators[ident]["value_field"])
        exact_value("0",dtype,unit,indicators[ident]["measure"]["unit"])
    if synthetic:
        require(mapping["adapter"] == SYNTHETIC_ADAPTER, "Unknown synthetic adapter")
        adapter = _fictional_adapter
    else:
        adapter = OFFICIAL_ADAPTERS.get(mapping["adapter"])
        require(mapping["adapter"] != SYNTHETIC_ADAPTER and callable(adapter),
                "Official adapter not implemented/reviewed")
    payload, locators = adapter(raw_bytes)
    require(type(locators) is list and type(payload) is dict and type(payload.get("rows")) is list
            and len(locators) == len(payload["rows"]) and all(nonblank(x) for x in locators)
            and len(set(locators)) == len(locators), "Missing or ambiguous source row locators")
    by_row = {s.digest(row):loc for row,loc in zip(payload["rows"],locators)}
    require(len(by_row) == len(locators), "Duplicate original row")
    records, _ = o._normalize_entry(local,p,source,payload,s.MULTISOURCE_VERSION,
        synthetic=synthetic,expected_inventory=local_expected,value_reader=lambda ident,value,dtype: exact_value(
            value,dtype,mapping["units"][ident],indicators[ident]["measure"]["unit"]))
    for row in records:
        row.update(contract=CONTRACT,classification=CLASSIFICATIONS[entry["classification"]],
                   mapping_sha256=s.digest(mapping),data_version=data_version,
                   source_locator=by_row[row["raw_row_sha256"]])
        # Manifest hashes cannot be embedded in content they themselves hash.
        # The returned bundle binds the records to the exact manifest.
        row["vintage_id"] = s.digest([row["vintage_id"],row["mapping_sha256"],data_version,CONTRACT])
    return records


def logical_key(entry, row):
    geo = next(fld["name"] for fld in entry["fields"] if fld["role"] == "geography")
    names = {fld["id"]:fld["name"] for fld in entry["fields"] if fld["role"] == "dimension"}
    series = {geo:row["geography_code"]} | {names[k]:v for k,v in f.parse(row["dimensions_json"]).items()}
    return row["period_id"],o.canonical(series),row["indicator_id"]


def select_rows(entry, all_rows, expected, overlaps):
    """Resolve duplicate logical cells only by an exact reviewed overlap decision."""
    groups = {}
    for row in all_rows:
        key = logical_key(entry,row)
        groups.setdefault(key,[]).append(row)
    required = {(p,series,i["id"]) for p,series in expected for i in entry["indicators"]}
    require(groups.keys() == required, "Global coverage mismatch or undeclared gap")
    require(type(overlaps) is dict and set(overlaps) == {s.digest(list(k)) for k,v in groups.items() if len(v)>1},
            "Missing or extra overlap resolution")
    selected = []
    for key, candidates in groups.items():
        if len(candidates) == 1:
            selected.append(candidates[0])
            continue
        sources = {r["source_id"]:r for r in candidates}
        require(len(sources) == len(candidates), "Duplicate source observation")
        decision = overlaps[s.digest(list(key))]
        fields(decision, {"sources","selected","kind","reason","evidence_url"})
        require(decision["sources"] == sorted(sources) and decision["selected"] in sources
                and nonblank(decision["reason"]), "Overlap scope mismatch")
        scoped_url(decision["evidence_url"],entry["classification"]=="synthetic")
        chosen = sources[decision["selected"]]
        comparable = c.GEO+c.TIME+c.PERIOD+("dimensions_json","measure_json","unit","denominator_json","datatype")
        require(all(c.pick(r,comparable) == c.pick(chosen,comparable) for r in candidates),
                "Incompatible overlap semantics or reference")
        observed = ("state","integer_value","decimal_value")
        if decision["kind"] == "identical":
            require(all(c.pick(r,observed) == c.pick(chosen,observed) for r in candidates),
                    "Conflicting overlap values")
        elif decision["kind"] == "revision":
            require(chosen["state"] == "observed" and all(r["state"] == "observed" and
                    chosen["released"] > r["released"] and chosen["source_revision"] != r["source_revision"]
                    for r in candidates if r is not chosen), "Unresolved or inconsistent overlap revision")
        else:
            raise ValueError("Unsupported overlap decision")
        selected.append(chosen)
    return sorted(selected,key=lambda r:(r["indicator_id"],r["period_start"],r["period_end"],
                                          r["geography_code"],r["dimensions_json"]))


def encode(records, fmt):
    """Deterministic staging bytes. Encoding alone is not validation."""
    require(pa.__version__ == "25.0.1" and type(records) is list and records,"Invalid staging encoding")
    seen = set()
    identity = None
    for row in records:
        fields(row,set(COLUMNS))
        require(row["contract"] == CONTRACT and row["classification"] in CLASSIFICATIONS.values()
                and row["manifest_sha256"] is None and nonblank(row["source_locator"])
                and all((row[k] is None and k in o.NULLABLE) or nonblank(row[k]) for k in o.STRING_COLUMNS)
                and nonblank(row["data_version"])
                and row["observation_id"] not in seen, "Invalid staging record")
        key = c.pick(row, ("dataset_id","data_version","classification","semantic_version","semantic_sha256"))
        require(identity is None or key == identity, "Mixed staging identities")
        identity = key
        f.version(row["data_version"])
        for k in ("observation_id","vintage_id","snapshot_sha256","rights_scope_sha256",
                  "raw_row_sha256","semantic_sha256","mapping_sha256"):
            f.sha(row[k])
        require(s.digest(f.parse(row["raw_json"])) == row["raw_row_sha256"], "Raw row lineage mismatch")
        seen.add(row["observation_id"])
        v,d = row["integer_value"],row["decimal_value"]
        require(row["state"] in s.STATES and row["datatype"] in {"integer","decimal"}
                and (row["state"] == "observed") == (v is not None or d is not None)
                and (v is None or (type(v) is int and row["datatype"] == "integer"))
                and (d is None or row["datatype"] == "decimal"), "Invalid staging value/state")
        if v is not None:
            o.field_type(v,"integer")
        if d is not None:
            o.field_type(d,"decimal")
    out = io.BytesIO()
    if fmt == "csv.gz":
        text = io.StringIO(newline="")
        writer = csv.DictWriter(text,fieldnames=COLUMNS,lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
        with gzip.GzipFile(filename="",mode="wb",fileobj=out,mtime=0,compresslevel=9) as file:
            file.write(text.getvalue().encode("utf-8"))
    elif fmt == "parquet":
        pq.write_table(pa.Table.from_pylist(records,schema=SCHEMA),out,compression="zstd",
                       compression_level=3,use_dictionary=False,version="2.6",write_statistics=True,row_group_size=10000)
    else:
        raise ValueError("Unsupported format")
    return out.getvalue()


def decode(blob, fmt):
    if fmt == "csv.gz":
        reader = csv.DictReader(io.StringIO(gzip.decompress(blob).decode("utf-8"),newline=""))
        require(reader.fieldnames == COLUMNS,"CSV schema mismatch")
        rows = []
        for row in reader:
            fields(row,set(COLUMNS))
            for name in o.NULLABLE:
                if row[name] == "":
                    row[name] = None
            if row["integer_value"] is not None:
                row["integer_value"] = o.field_type(row["integer_value"],"integer")
            rows.append(row)
    elif fmt == "parquet":
        file = pq.ParquetFile(io.BytesIO(blob))
        require(file.schema_arrow == SCHEMA,"Parquet schema mismatch")
        rows = file.read().to_pylist()
    else:
        raise ValueError("Unsupported format")
    require(blob == encode(rows,fmt),"Noncanonical staging encoding")
    return rows


@dataclass(frozen=True)
class VerifiedStaging:
    dataset_id: str
    version: str
    manifest_sha256: str
    semantic_sha256: str
    plan_review_sha256: str
    classification: str
    rows: tuple
    artifacts: tuple
    publication: bool = False


def validate_release(registry, dataset, version, reader):
    """Verify exact staged bytes, replay and rights; never returns publication approval."""
    entries, records = check_registry(registry)
    record = records.get((dataset,version))
    require(record is not None,"Unregistered release")
    entry = entries[(dataset,record["semantic_version"])]
    manifest = manifest_for(record,entry,reader)
    # Rights and independent mapping/selection review BEFORE reading raw source assets.
    sources = source_rights(manifest,entry)
    review_sha = plan_review(record,manifest,entry)
    periods, series, expected = inventory(entry,manifest["coverage"])
    # Re-read every immutable predecessor manifest (not the expired old rights
    # grants). A newer version cannot erase history or silently roll back a
    # source edition. The current version independently requires live rights.
    current_entry = entry
    current_periods,current_series,current_expected = periods,series,expected
    for number in range(f.version(version)-1,0,-1):
        prior = records[(dataset,str(number))]
        prior_entry = entries[(dataset,prior["semantic_version"])]
        old = manifest_for(prior,prior_entry,reader)
        old_periods,old_series,old_expected = inventory(prior_entry,old["coverage"])
        require(all(current_periods.get(p)==v for p,v in old_periods.items())
                and all(current_series.get(k)==v for k,v in old_series.items()) and old_expected <= current_expected,
                "Historical inventory shrank or reference changed; explicit migration required")
        newer = {src["id"]:src for src in current_entry["sources"]}
        for source in prior_entry["sources"]:
            other = newer.get(source["id"])
            require(other is not None, "Historical source removed; explicit migration required")
            require((other["revision"] == source["revision"] and other["snapshot_sha256"] == source["snapshot_sha256"]
                     and other["released"] == source["released"]) or
                    (other["revision"] != source["revision"] and other["released"] > source["released"]),
                    "Source revision rollback or ambiguous vintage")
        current_entry = prior_entry
        current_periods,current_series,current_expected = old_periods,old_series,old_expected
    base = record["base_uri"]
    seen = {"manifest.json":None}

    def read_asset(item,kind):
        require(type(item) is dict and "path" in item,"Missing artifact path")
        path = item["path"]
        f.safe_path(path)
        # Raw snapshots/terms may be shared exactly between contribution IDs.
        # Mapping/output paths never alias another object.
        if path in seen:
            require(kind in {"snapshot","terms"} and seen[path] == (kind,item),
                    "Conflicting or duplicate artifact path")
        seen[path] = kind,item
        return f.item_bytes(reader,base,item)

    all_rows = []
    for ident, source in sorted(sources.items()):
        raw = manifest["raw"][ident]
        fields(raw,{"snapshot","terms","mapping"})
        scope = manifest["rights"]["sources"][ident]
        snapshot = read_asset(raw["snapshot"],"snapshot")
        terms = read_asset(raw["terms"],"terms")
        require(f.digest(snapshot) == scope["snapshot_sha256"] and f.digest(terms) == scope["terms_sha256"],
                "Raw snapshot or terms mismatch")
        mapping_blob = read_asset(raw["mapping"],"mapping")
        mapping = f.parse(mapping_blob)
        require(mapping_blob == f.json_bytes(mapping),"Noncanonical source mapping")
        all_rows.extend(replay_source(entry,source,scope,mapping,snapshot,periods,series,version))
        require(len(all_rows) <= o.LIMIT * 2,"Oversized contribution inventory")
    rows = select_rows(entry,all_rows,expected,manifest["overlaps"])
    fields(manifest["artifacts"],set(f.FORMATS))
    assets = []
    for fmt,(format_name,compression) in sorted(f.FORMATS.items()):
        item = manifest["artifacts"][fmt]
        fields(item,{"path","sha256","bytes","rows","format","compression","schema"})
        require(item["format"]==format_name and item["compression"]==compression
                and item["schema"]==CONTRACT and item["path"].endswith("."+fmt)
                and type(item["rows"]) is int and item["rows"]==len(rows),"Output artifact metadata mismatch")
        blob = read_asset({k:item[k] for k in ("path","sha256","bytes")},"output")
        require(blob == encode(rows,fmt) and decode(blob,fmt)==rows,"Output differs from canonical replay")
        assets.append((fmt,base+item["path"],item["sha256"],blob))
    return VerifiedStaging(dataset,version,record["manifest_sha256"],record["semantic_sha256"],
                           review_sha,CLASSIFICATIONS[entry["classification"]],
                           tuple(tuple(row[k] for k in COLUMNS) for row in rows),tuple(assets))


def validate_local_bundle(root, dataset, version):
    """Offline CLI reader: registry.json and releases/<dataset>/<version>/ assets."""
    root = Path(root).resolve()
    registry = s.load_json(root/"registry.json")
    _,records = check_registry(registry)

    def reader(uri):
        for (ds,ver),record in records.items():
            base = record["base_uri"]
            if uri.startswith(base):
                path = uri[len(base):]
                f.safe_path(path)
                directory = root/"releases"/ds/ver
                target = (directory/path).resolve()
                require(target.is_relative_to(directory.resolve()) and target.is_relative_to(root),
                        "Asset path escapes local bundle")
                return target.read_bytes()
        raise ValueError("Unregistered asset location")

    return validate_release(registry,dataset,version,reader)
