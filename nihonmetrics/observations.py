"""Synthetic-only observation staging profile. No acquisition or publishing.

Registry and mapping are trusted, version-controlled inputs. Reject the entire
batch on any error; never repair, drop, impute, or infer source codes.
"""
import calendar
import csv
import gzip
import io
import re
from datetime import date

import pyarrow as pa
import pyarrow.parquet as pq

from . import federation as f, semantic as s
from .rights import fields, nonblank, require

VERSION = "1.0.0"
LIMIT = 100_000


def canonical(obj):
    return f.json_bytes(obj).decode("utf-8").rstrip("\n")


def day(value):
    require(f.token(value, r"[0-9]{4}-[0-9]{2}-[0-9]{2}"), "Ambiguous date")
    return date.fromisoformat(value)


def bounds(period, time):
    """Inclusive calendar bounds, never an inferred source reference date."""
    s.period_index(period, time)
    grain = time["grain"]
    if grain == "irregular":
        pieces = period.split("/")
        return day(pieces[0]), day(pieces[-1])
    if grain == "daily":
        return day(period), day(period)
    year = int(period[:4])
    if grain == "annual":
        start_month, months = (4 if time["calendar"] == "japan_fiscal" else 1), 12
    elif grain == "quarterly":
        start_month, months = (4 if time["calendar"] == "japan_fiscal" else 1) + 3*(int(period[-1])-1), 3
    else:
        start_month, months = int(period[5:]), 1
    y, m = divmod(start_month-1, 12)
    ey, em = divmod(start_month+months-2, 12)
    return date(year+y, m+1, 1), date(year+ey, em+1, calendar.monthrange(year+ey, em+1)[1])


def field_type(value, dtype):
    # Raw integers can be JSON integers or exact canonical strings; floats,
    # bool-as-int, exponents, separators and whitespace are not coerced.
    if dtype == "integer":
        require(type(value) is int or f.token(value, r"-?(?:0|[1-9][0-9]*)"), "Invalid exact integer")
        value = int(value)
        require(-2**63 <= value < 2**63, "Integer overflow")
    elif dtype == "decimal":
        require(f.token(value, r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?"), "Invalid exact decimal")
    elif dtype == "boolean":
        require(type(value) is bool, "Invalid boolean")
    else:
        require(nonblank(value), "Invalid string")
    return value


def mapping_lookup(mapping, raw):
    require(type(raw) is str and raw in mapping, "Unknown original code or status")
    return mapping[raw]


def inventory(entry, profile, fmap, source):
    time, coverage = entry["time"], entry["coverage"]
    periods = profile["periods"]
    require(type(periods) is dict and periods and len(periods) <= LIMIT, "Missing period inventory")
    by_id = {}
    for token, value in periods.items():
        require(nonblank(token), "Invalid original period code")
        fields(value, {"id", "start", "end", "reference"})
        period = value["id"]
        low, high = bounds(period, time)
        require((day(value["start"]), day(value["end"])) == (low, high), "Calendar bounds mismatch")
        if time["period_basis"] == "point":
            require(low <= day(value["reference"]) <= high, "Reference date outside period")
        else:
            require(value["reference"] is None, "Interval cannot have point reference")
        require((day(value["reference"]) if value["reference"] else high) <= day(source["released"]),
                "Period after source release vintage")
        require(period not in by_id, "Ambiguous period mapping")
        by_id[period] = (low, high)
    ordered = sorted(by_id, key=lambda p: s.period_index(p, time))
    require((ordered[0], ordered[-1]) == (coverage["earliest"], coverage["latest"]), "Coverage bounds mismatch")
    for a, b in zip(ordered, ordered[1:]):
        require(by_id[a][1] < by_id[b][0], "Overlapping periods")
        if time["grain"] != "irregular":
            require(s.period_index(b, time) == s.period_index(a, time)+1, "Period inventory omission")
    require(all(x["period"] in by_id for x in coverage["gaps"]+coverage["breaks"]),
            "Gap/break absent from inventory")
    geo = profile["geography"]
    require(type(geo) is dict and all(nonblank(k) and nonblank(v) for k,v in geo.items())
            and set(geo.values()) == set(entry["geography"]["codes"])
            and len(geo) == len(set(geo.values())), "Unsupported/ambiguous geography mapping")
    dims = {name: field for name,field in fmap.items() if field["role"] == "dimension"}
    fields(profile["dimensions"], set(dims))
    for name, code_map in profile["dimensions"].items():
        require(type(code_map) is dict and code_map and all(nonblank(k) for k in code_map),
                "Invalid dimension mapping")
        require(all(type(v) is type(field_type(v,dims[name]["datatype"])) for v in code_map.values())
                and len({canonical(v) for v in code_map.values()}) == len(code_map), "Ambiguous dimension mapping")
    # Enumerate only explicitly supported series, never cross-product arbitrary dimensions.
    series = profile["series"]
    require(type(series) is list and series, "Missing series inventory")
    series_keys = set()
    geo_name = next(n for n,x in fmap.items() if x["role"] == "geography")
    for item in series:
        fields(item, {geo_name}|set(dims))
        require(item[geo_name] in geo.values() and all(
            canonical(item[n]) in {canonical(v) for v in profile["dimensions"][n].values()} for n in dims),
            "Unsupported series")
        key = canonical(item)
        require(key not in series_keys, "Duplicate series")
        series_keys.add(key)
    require({item[geo_name] for item in series} == set(geo.values()), "Incomplete geography inventory")
    for name in dims:
        require({canonical(item[name]) for item in series} ==
                {canonical(v) for v in profile["dimensions"][name].values()}, "Incomplete dimension inventory")
    require(len(periods)*len(series) <= LIMIT, "Synthetic inventory limit exceeded")
    gaps = {(g["period"],g["geography"]) for g in coverage["gaps"]}
    return {(p, canonical(item)) for p in ordered for item in series if (p,item[geo_name]) not in gaps}


def _normalize(registry, profile, raw_bytes, bound=None):
    entries, _ = s.validate_registry(registry)
    fields(profile, {"contract","dataset_id","semantic_version","semantic_sha256","source_id",
                     "source_revision","snapshot_sha256","columns","periods","geography","dimensions",
                     "series","measures","statuses","missing_tokens"})
    require(profile["contract"] == VERSION, "Unsupported normalization contract")
    entry = entries.get((profile["dataset_id"], profile["semantic_version"]))
    require(entry and entry["classification"] == "synthetic" and s.digest(entry) == profile["semantic_sha256"],
            "Unpinned or non-synthetic semantics")
    require(len(entry["sources"]) == 1, "Single-source staging only")
    source = entry["sources"][0]
    require((profile["source_id"],profile["source_revision"],profile["snapshot_sha256"]) ==
            (source["id"],source["revision"],source["snapshot_sha256"]) and
            f.digest(raw_bytes) == source["snapshot_sha256"], "Source revision/snapshot mismatch")
    return _normalize_entry(entry, profile, source, f.parse(raw_bytes), registry["schema_version"], bound)


def _normalize_entry(entry, profile, source, raw, schema_version, bound=None, *,
                     synthetic=True, value_reader=None, expected_inventory=None):
    """Internal deterministic replay after the calling boundary checks source pins."""
    fmap = {x["name"]:x for x in entry["fields"]}
    columns = profile["columns"]
    fields(columns, set(fmap))
    for name, original in columns.items():
        require(original in [c["original_field"] for c in fmap[name]["source_columns"]
                             if c["source_id"] == source["id"]], "Original field is not pinned")
    require(len(set(columns.values())) == len(columns), "Ambiguous source column mapping")
    indicators = {i["id"]:i for i in entry["indicators"]}
    fields(profile["measures"], set(indicators))
    for ident, measure in profile["measures"].items():
        fields(measure, {"unit","denominator","original_unit","original_denominator"})
        canonical_measure = indicators[ident]["measure"]
        require(measure["unit"] == canonical_measure["unit"] and
                measure["denominator"] == canonical_measure["denominator"] and
                nonblank(measure["original_unit"]) and
                (nonblank(measure["original_denominator"]) if measure["denominator"] else
                 measure["original_denominator"] is None), "Unit/denominator mismatch")
    statuses, missing = profile["statuses"], profile["missing_tokens"]
    require(type(statuses) is dict and statuses and all(nonblank(k) and v in s.STATES for k,v in statuses.items()),
            "Unsupported status mapping")
    fields(missing, set(statuses.values())-{"observed"})
    require(all(type(tokens) is list and tokens and all(t is None or type(t) is str for t in tokens)
                and all(t is None or not f.token(t,r"[+-]?[0-9]+(?:\.[0-9]+)?") for t in tokens)
                for tokens in missing.values()), "Numeric zero/value cannot be missing token")
    expected = inventory(entry, profile, fmap, source)
    if expected_inventory is not None:
        require(expected_inventory <= expected, "Source-series inventory exceeds mapped coverage")
        expected = expected_inventory
    if bound is None:
        fields(raw, {"synthetic","revision","table_id","measures","rows"})
        require(raw["synthetic"] is synthetic and raw["revision"] == source["revision"] and
                raw["table_id"] == source["table_id"] and raw["measures"] ==
                {i: {k:m[k] for k in ("original_unit","original_denominator")}
                 for i,m in profile["measures"].items()}, "Source header revision/table/unit/denominator mismatch")
        raw_rows = raw["rows"]
    else:
        raw_rows = raw
        require(all(m["original_unit"] == "count" and m["original_denominator"] is None
                    for m in profile["measures"].values()), "Legacy original measure mismatch")
        require(columns == {name:name for name in f.COLUMNS}, "Legacy physical column mismatch")
    require(type(raw_rows) is list and 0 < len(raw_rows) <= LIMIT, "Missing or oversized raw rows")
    period_name = next(n for n,x in fmap.items() if x["role"] == "period")
    geo_name = next(n for n,x in fmap.items() if x["role"] == "geography")
    by_field = {x["id"]:x["name"] for x in fmap.values()}
    rows, records, seen = [], [], set()
    profile_sha = s.digest(profile)
    data_version, manifest_sha = bound if bound else (None,None)
    for row in raw_rows:
        fields(row, set(columns.values()))
        original = {n:row[c] for n,c in columns.items()}
        period = mapping_lookup(profile["periods"], original[period_name])
        normalized = {period_name:period["id"],geo_name:mapping_lookup(profile["geography"],original[geo_name])}
        for name, code_map in profile["dimensions"].items():
            normalized[name] = mapping_lookup(code_map,original[name])
        series = {n:v for n,v in normalized.items() if n != period_name}
        key = (period["id"],canonical(series))
        require(key in expected and key not in seen, "Duplicate or unsupported observation/coverage")
        seen.add(key)
        for ident, indicator in indicators.items():
            vn, sn = (by_field[indicator[k]] for k in ("value_field","state_field"))
            state = mapping_lookup(statuses,original[sn])
            dtype = fmap[vn]["datatype"]
            if state == "observed":
                value = (value_reader(ident, original[vn], dtype) if value_reader else
                         field_type(original[vn],dtype))
            else:
                require(original[vn] in missing[state], "Missing/suppressed status conflicts with raw value")
                value = None
            normalized.update({vn:value,sn:state})
            identity = {"dataset_id":entry["dataset_id"],"indicator_id":ident,
                        "geography_system":entry["geography"]["system"],"geography_version":entry["geography"]["version"],
                        "series":series,"time":entry["time"],"period":period["id"],"reference":period["reference"]}
            oid = s.digest(identity)
            vintage = s.digest([oid,profile["semantic_sha256"],source["id"],source["revision"],
                                source["snapshot_sha256"],profile_sha,bound])
            records.append(dict(contract=VERSION,classification="synthetic_staging",observation_id=oid,
                vintage_id=vintage,dataset_id=entry["dataset_id"],indicator_id=ident,
                geography_system=entry["geography"]["system"],geography_version=entry["geography"]["version"],
                geography_level=entry["geography"]["level"],geography_code=normalized[geo_name],
                dimensions_json=canonical({fmap[n]["id"]:v for n,v in series.items() if n!=geo_name}),
                period_id=period["id"],period_start=period["start"],period_end=period["end"],
                reference_date=period["reference"],calendar=entry["time"]["calendar"],grain=entry["time"]["grain"],
                frequency=entry["time"]["frequency"],period_basis=entry["time"]["period_basis"],
                datatype=dtype,value_field_id=indicator["value_field"],state_field_id=indicator["state_field"],
                integer_value=value if dtype=="integer" else None,
                decimal_value=value if dtype=="decimal" else None,state=state,unit=indicator["measure"]["unit"],
                denominator_json=canonical(indicator["measure"]["denominator"]),measure_json=canonical(indicator["measure"]),
                source_id=source["id"],publisher=source["publisher"],table_label_ja=source["table_label_ja"],
                table_id=source["table_id"],source_url=source["source_url"],source_revision=source["revision"],
                released=source["released"],retrieved=source["retrieved"],snapshot_sha256=source["snapshot_sha256"],
                rights_scope_sha256=source["rights_scope_sha256"],raw_row_sha256=s.digest(row),raw_json=canonical(row),
                semantic_schema_version=schema_version,semantic_version=entry["semantic_version"],
                semantic_sha256=profile["semantic_sha256"],mapping_sha256=profile_sha,
                data_version=data_version,manifest_sha256=manifest_sha))
        rows.append(normalized)
    require(seen == expected, "Incomplete observation coverage; missing cells need explicit status or declared gap")
    s._validate_observations(entry, rows)
    return sorted(records,key=lambda r:(r["dataset_id"],r["indicator_id"],r["period_start"],r["period_end"],
                                        r["geography_code"],r["dimensions_json"])), rows


def normalize(registry, profile, raw_bytes):
    """Return validated staging records or raise; no partial output or rights approval."""
    return _normalize(registry,profile,raw_bytes)[0]


def normalize_bound_release(registry, semantic_registry, dataset, version, reader, profile):
    """Verify #3/#7/#9 exact binding first, then compare normalized physical rows."""
    verified = f.resolve_semantic(registry,semantic_registry,dataset,version,reader)
    release = verified.release
    require((dataset,verified.semantic_version,verified.semantic_sha256) ==
            (profile["dataset_id"],profile["semantic_version"],profile["semantic_sha256"]),
            "Profile does not bind exact release semantics")
    record = f.check_registry(registry)[(dataset,version)]
    base = record["base_uri"]
    manifest_bytes = reader(base+"manifest.json")
    require(f.digest(manifest_bytes)==release.manifest_sha256,"Manifest changed after verification")
    manifest = f.parse(manifest_bytes)
    require(profile["source_id"] in manifest["raw"], "Profile source not in pinned manifest")
    raw = f.item_bytes(reader,base,manifest["raw"][profile["source_id"]]["snapshot"])
    records, rows = _normalize(semantic_registry,profile,raw,(release.version,release.manifest_sha256))
    require(rows == [dict(zip(f.COLUMNS,r)) for r in release.rows], "Normalization changed verified release rows")
    return records


# Portable flat physical schema: canonical decimal strings (no binary float),
# int64, and JSON sidecars for typed dimension keys and original tokens.
STRING_COLUMNS = """contract classification observation_id vintage_id dataset_id indicator_id geography_system
geography_version geography_level geography_code dimensions_json period_id period_start period_end reference_date calendar grain
frequency period_basis datatype value_field_id state_field_id decimal_value state unit denominator_json measure_json
source_id publisher table_id table_label_ja source_url source_revision
released retrieved snapshot_sha256 rights_scope_sha256 raw_row_sha256 raw_json semantic_schema_version semantic_version semantic_sha256
mapping_sha256 data_version manifest_sha256""".split()
NULLABLE = {"reference_date","decimal_value","manifest_sha256","data_version","integer_value"}
SCHEMA = pa.schema([pa.field(n,pa.string(),nullable=n in NULLABLE) for n in STRING_COLUMNS]+
                   [pa.field("integer_value",pa.int64())])
COLUMNS = SCHEMA.names


def encode(records, fmt):
    require(pa.__version__ == "25.0.1", "Incompatible encoder")
    require(type(records) is list and records, "No staging records")
    seen = set()
    for r in records:
        fields(r,set(COLUMNS))
        require(all((r[n] is None and n in NULLABLE) or (type(r[n]) is str and r[n]!="") for n in STRING_COLUMNS)
                and (r["integer_value"] is None or type(r["integer_value"]) is int)
                and r["classification"]=="synthetic_staging" and r["contract"]==VERSION,
                "Physical staging schema mismatch")
        require(r["observation_id"] not in seen, "Duplicate physical observation")
        seen.add(r["observation_id"])
        require(r["state"] in s.STATES and r["datatype"] in {"integer","decimal"} and
                (r["state"]=="observed") == (r["integer_value"] is not None or r["decimal_value"] is not None)
                and (r["integer_value"] is None or r["datatype"]=="integer")
                and (r["decimal_value"] is None or r["datatype"]=="decimal")
                and (r["manifest_sha256"] is None) == (r["data_version"] is None),
                "Physical value/state/manifest mismatch")
        if r["decimal_value"] is not None:
            field_type(r["decimal_value"],"decimal")
        if r["integer_value"] is not None:
            field_type(r["integer_value"],"integer")
    out = io.BytesIO()
    if fmt == "csv.gz":
        stream = io.StringIO(newline="")
        writer = csv.DictWriter(stream,fieldnames=COLUMNS,lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
        with gzip.GzipFile(filename="",mode="wb",fileobj=out,mtime=0,compresslevel=9) as file:
            file.write(stream.getvalue().encode("utf-8"))
    elif fmt == "parquet":
        pq.write_table(pa.Table.from_pylist(records,schema=SCHEMA),out,compression="zstd",
                       compression_level=3,use_dictionary=False,version="2.6",
                       write_statistics=True,row_group_size=10000)
    else:
        raise ValueError("Unsupported format")
    return out.getvalue()


def decode(blob, fmt):
    """Read only canonical staging encodings; semantic validation requires raw replay."""
    if fmt == "csv.gz":
        reader = csv.DictReader(io.StringIO(gzip.decompress(blob).decode("utf-8"),newline=""))
        require(reader.fieldnames == COLUMNS,"CSV schema mismatch")
        records = []
        for row in reader:
            fields(row,set(COLUMNS))
            for name in NULLABLE:
                if row[name] == "":
                    row[name] = None
            if row["integer_value"] is not None:
                row["integer_value"] = field_type(row["integer_value"],"integer")
            records.append(row)
    elif fmt == "parquet":
        file = pq.ParquetFile(io.BytesIO(blob))
        require(file.schema_arrow == SCHEMA,"Parquet schema mismatch")
        records = file.read().to_pylist()
    else:
        raise ValueError("Unsupported format")
    require(encode(records,fmt)==blob,"Noncanonical staging encoding")
    return records
