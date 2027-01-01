"""Explicit public historical profile for the exact reviewed Table 2 cohort.

Preparation and private inspection are not admission. The original aggregate
profile remains separate. No comparison, join or publication action here.
"""
import argparse
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path

import pyarrow as pa

from . import federation as f, multisource as m, observations as o
from . import population_history as h, publication as p, semantic as s, rights
from . import population_history_localization as loc, population_history_correction_reviews as corrected
from .rights import fields, nonblank, require

CONTRACT = "public-historical-aggregate-1.0.0"
DATASET = h.DATASET
VERSION = "1"
STAGE_SHA = "e787b60f49db42241bbd84ab7bc00d2a04e0bfd0dc809581ea7d9d136a4315f2"
SEMANTIC_SHA = "6f6db1e1a6bad0185099c96a073a75f5fb50c8ab69ff30c1aa2670d484975bcf"
MAPPING_SHA = "9bce40f410a032bd0dc38d069a11c894c34daa2f9c5fdcc7699b8b095f94e6ce"
# The obsolete definition remains inspectable for audit but cannot enter
# public admission, even if a caller supplies a newly pinned candidate.
OBSOLETE_SEMANTIC_SHA = SEMANTIC_SHA
OBSOLETE_MANIFEST_SHA = "321eec90f188e3aef3294a29100b02228861a16f6ad115cb3cdf58a456ffd22a"
CORRECTED_STAGE_SHA = corrected.STAGE_SHA
CORRECTED_SEMANTIC_SHA = corrected.SEMANTIC_SHA
CORRECTED_MAPPING_SHA = corrected.MAPPING_SHA


@dataclass(frozen=True)
class Profile:
    dataset: str
    indicator: str
    adapter: str
    stage_sha: str
    semantic_sha: str
    mapping_sha: str


def binding(dataset, version):
    """Only the two explicit exact identities; no profile inferred from caller pins."""
    require(version == VERSION, "Unsupported historical version")
    if dataset == DATASET:
        return Profile(DATASET, h.INDICATOR, h.ADAPTER, STAGE_SHA, SEMANTIC_SHA, MAPPING_SHA)
    require(dataset == loc.DATASET, "Unsupported historical identity")
    return Profile(loc.DATASET, loc.INDICATOR, loc.ADAPTER,
                   CORRECTED_STAGE_SHA, CORRECTED_SEMANTIC_SHA, CORRECTED_MAPPING_SHA)


COLUMNS = p.COLUMNS + ("observation_type", "methodology_boundary", "segment_id")
SCHEMA = pa.schema(list(p.SCHEMA) + [
    pa.field(k, pa.string(), nullable=False) for k in COLUMNS[len(p.COLUMNS):]])
# Machine-readable policy, not language-reviewed UI text or comparability evidence.
POLICY = dict(automatic_comparisons=False, cross_boundary_comparisons=False,
              cross_series_comparisons=False, joins=[])
MANIFEST_FIELDS = {"contract","dataset_id","version","semantic","semantic_sha256",
    "staging_manifest_sha256","staging_plan_review_sha256","rights_review_sha256",
    "private_staging_evidence","display_targets","source_mapping","boundaries",
    "comparison_policy","artifacts"}


def exact(a, b):
    """Canonical equality rejects bool/int substitution as well as changed order."""
    return f.json_bytes(a) == f.json_bytes(b)


def profile(entry, stage, mapping):
    """Two explicit immutable bindings for the same source cohort."""
    bound = binding(entry["dataset_id"], stage["version"])
    require(stage["dataset_id"] == bound.dataset and
            entry["classification"] == "official_candidate" and
            entry["semantic_version"] == VERSION and stage["previous_sha256"] is None and
            stage["overlaps"] == {} and stage["publication_enabled"] is False and
            s.digest(entry) == bound.semantic_sha and s.digest(stage) == bound.stage_sha,
            "Unsupported or changed exact historical staging/semantic profile")
    require(stage["semantic_sha256"] == bound.semantic_sha and
            stage["dependencies"] == m.DEPENDENCIES and
            entry["time"] == dict(calendar="gregorian",frequency="annual",grain="annual",period_basis="point") and
            entry["geography"]["level"] == "national" and entry["geography"]["codes"] == [h.p.GEO] and
            len(entry["indicators"]) == 1 and entry["indicators"][0]["id"] == bound.indicator and
            len(entry["fields"]) == 4 and {x["role"] for x in entry["fields"]} ==
            {"period","geography","value","state"}, "Unsupported historical data grain")
    ind = entry["indicators"][0]
    require(ind["measure"]["kind"] == "count" and ind["measure"]["unit"] == "person" and
            ind["measure"]["denominator"] is None and ind["measure"]["basis"] is None and
            next(x for x in entry["fields"] if x["id"] == ind["value_field"])["datatype"] == "integer",
            "Unsupported historical measure")
    require(len(entry["sources"]) == 1 and entry["sources"][0]["id"] == h.SOURCE,
            "Historical source inventory mismatch")
    source = entry["sources"][0]
    require(source["table_id"] == h.TABLE and source["source_url"] == h.URL and
            source["revision"] == h.REVISION and source["released"] == h.RELEASED and
            source["snapshot_sha256"] == h.SHA and source["retrieved"] == h.RETRIEVED,
            "Changed historical edition or source")
    periods, series, expected = m.inventory(entry, stage["coverage"])
    require(list(periods.values()) == [h.p.period(y) for y in h.YEARS] and
            list(series.values()) == [h.p.SERIES] and len(expected) == len(h.YEARS) and
            not stage["coverage"]["gaps"] and not entry["coverage"]["gaps"],
            "Historical October 1 inventory mismatch")
    markers = [str(y) for b in h.BENCHMARKS for y in (b,b+1)]
    breaks = entry["coverage"]["breaks"]
    require([b["period"] for b in breaks] == markers and all(nonblank(b["reason"]) for b in breaks),
            "Missing, extra or reordered historical boundaries")
    scope = stage["rights"]["sources"][h.SOURCE]
    # Exact mapping metadata, no raw source material in this profile.
    fields(mapping, {"contract","adapter","coverage","series_gaps","interpretation","units","profile"})
    require(f.digest(f.json_bytes(mapping)) == bound.mapping_sha and
            stage["raw"][h.SOURCE]["mapping"] ==
                f.descriptor(stage["raw"][h.SOURCE]["mapping"]["path"], f.json_bytes(mapping)) and
            scope["coverage"] == m.scoped_coverage(mapping) and
            mapping["adapter"] == bound.adapter and mapping["contract"] == m.CONTRACT and
            exact(mapping["coverage"],entry["coverage"]) and not mapping["series_gaps"] and
            exact(mapping["units"],{bound.indicator:dict(source_unit="thousand_person",factor=1000)}) and
            mapping["profile"]["semantic_sha256"] == bound.semantic_sha,
            "Historical mapping pin, coverage or precision mismatch")
    return periods, expected


def annotations(year):
    """Source benchmark/transition identity, not a trend or join permission."""
    if year in h.BENCHMARKS:
        return dict(observation_type="census_benchmark", methodology_boundary="census_benchmark",
                    segment_id=f"census-{year}")
    base = max(b for b in h.BENCHMARKS if b < year)
    end = min(base+4, h.YEARS[-1])
    return dict(observation_type="estimate",
                methodology_boundary="estimate_transition" if year == base+1 else "none",
                segment_id=f"estimate-{base+1}-{end}")


def boundary_inventory(entry):
    return [dict(period_id=b["period"], reference_date=b["period"]+"-10-01",
                 reason=b["reason"], **annotations(int(b["period"])))
            for b in entry["coverage"]["breaks"]]


def locator(year):
    return f"PDF page 2 / 表2 / {year} / {h.COLUMN}" + (" [5)]" if year in h.BENCHMARKS else "")


def project(stage_row):
    return {k:stage_row[k] for k in p.COLUMNS if k not in p.NUMERIC} | dict(
        value=stage_row["integer_value"], precision_persons=1000,
        **annotations(int(stage_row["period_id"])))


def check_facts(rows, entry, stage, mapping):
    """Validate full selected-column reconstruction against exact staging assets.

    Public readers never retrieve the PDF or terms. This is selected-fact
    round-trip parity, distinct from prepare()'s full pinned-source replay.
    """
    periods, expected = profile(entry,stage,mapping)
    bound = binding(entry["dataset_id"], stage["version"])
    require(type(rows) is list and len(rows) == len(h.YEARS), "Missing/extra historical facts")
    raw_rows = []
    locators = []
    for row, period in zip(rows, periods.values()):
        fields(row,set(COLUMNS))
        year = int(period["id"])
        require(row["period_id"] == period["id"] and row["reference_date"] == period["reference"] and
                row["source_locator"] == locator(year) and
                exact({k:row[k] for k in COLUMNS[len(p.COLUMNS):]},annotations(year)),
                "Historical period, locator or benchmark/transition/segment mismatch")
        require(type(row["value"]) is int and 0 <= row["value"] <= 2**53-1 and
                type(row["precision_persons"]) is int and row["precision_persons"] == 1000 and
                row["value"] % 1000 == 0, "Invalid exact historical value or precision")
        # The adapter extracts exactly these four fields (integer thousands
        # normalized to decimal text, explicit observed state, national scope).
        raw_rows.append({h.COLUMNS["period"]:str(year),h.COLUMNS["geography"]:"全国",
                         h.COLUMNS["value"]:str(row["value"]//1000),
                         h.COLUMNS["state"]:"observed"})
        locators.append(row["source_locator"])
    source = entry["sources"][0]
    payload = dict(synthetic=False,revision=h.REVISION,table_id=h.TABLE,
        measures={bound.indicator:dict(original_unit=h.UNIT,original_denominator=None)},rows=raw_rows)
    restored, _ = o._normalize_entry(entry,mapping["profile"],source,payload,s.MULTISOURCE_VERSION,
        synthetic=False,expected_inventory=expected,
        value_reader=lambda ident, value, dtype: m.exact_value(value,dtype,mapping["units"][ident],"person"))
    # Match the v2 staging provenance computation, including its bound vintage.
    for record, loc in zip(restored,locators):
        record.update(contract=m.CONTRACT,classification=m.CLASSIFICATIONS["official_candidate"],
                      mapping_sha256=bound.mapping_sha,data_version=VERSION,source_locator=loc)
        record["vintage_id"] = s.digest([record["vintage_id"],bound.mapping_sha,VERSION,m.CONTRACT])
    require(exact(rows,[project(row) for row in restored]), "Historical fact identity/provenance mismatch")
    fields(stage["artifacts"],set(f.FORMATS))
    for fmt,(form,compression) in f.FORMATS.items():
        item = stage["artifacts"][fmt]
        generated = m.encode(restored,fmt)
        require(exact(item,f.descriptor(item["path"],generated) |
            dict(rows=len(restored),format=form,compression=compression,schema=m.CONTRACT)),
            "Historical facts differ from exact reviewed staging bytes")


def make_assets(rows):
    blobs = {path:p._encode(rows,path,COLUMNS,SCHEMA) for path in p.FORMATS}
    require(all(0<len(blob)<p.LIMIT for blob in blobs.values()), "Large historical artifact unsupported")
    descriptors = {path:f.descriptor(path,blob) | dict(rows=len(rows),format=p.FORMATS[path][0],
                   compression=p.FORMATS[path][1],schema=CONTRACT) for path,blob in blobs.items()}
    return descriptors,blobs


def prepare(root, dataset, version, base_uri):
    bound = binding(dataset,version)
    verified = m.validate_local_bundle(root,dataset,version)
    require(verified.classification=="official_candidate_staging" and not verified.publication and
            verified.manifest_sha256==bound.stage_sha and verified.semantic_sha256==bound.semantic_sha,
            "Historical staging not exact approved candidate")
    root = Path(root)
    entry = next(x for x in s.load_json(root/"registry.json")["semantic"]["entries"]
                 if x["dataset_id"]==dataset and s.digest(x)==bound.semantic_sha)
    directory = root/"releases"/dataset/version
    stage = p.canonical((directory/"manifest.json").read_bytes())
    mapping_path = stage["raw"][h.SOURCE]["mapping"]["path"]
    f.safe_path(mapping_path)
    target = (directory/mapping_path).resolve()
    require(target.is_relative_to(directory.resolve()),"Unsafe historical mapping")
    mapping = p.canonical(target.read_bytes())
    rows = [project(dict(zip(m.COLUMNS,values))) for values in verified.rows]
    check_facts(rows,entry,stage,mapping)
    assets,blobs = make_assets(rows)
    manifest = dict(contract=CONTRACT,dataset_id=dataset,version=version,semantic=entry,
        semantic_sha256=bound.semantic_sha,staging_manifest_sha256=bound.stage_sha,
        staging_plan_review_sha256=verified.plan_review_sha256,
        rights_review_sha256=s.digest(rights.REVIEWS[(dataset,version)]),
        private_staging_evidence=stage,source_mapping=mapping,
        display_targets=p.display_pins(entry),boundaries=boundary_inventory(entry),
        comparison_policy=POLICY,artifacts=assets)
    p.stage_evidence(manifest,entry)
    blob=f.json_bytes(manifest)
    require(len(blob)<p.LIMIT,"Large historical manifest unsupported")
    f.base_uri(base_uri)
    m.scoped_url(base_uri,False)
    record=dict(contract=CONTRACT,dataset_id=dataset,version=version,base_uri=base_uri,
                manifest_sha256=f.digest(blob))
    return record,{"manifest.json":blob,**blobs}


def read_manifest(record,dataset,version,reader):
    fields(record,{"contract","dataset_id","version","base_uri","manifest_sha256"})
    require(record["contract"]==CONTRACT and (dataset,version)==(record["dataset_id"],record["version"])
            and (dataset,version) in {(DATASET,VERSION),(loc.DATASET,VERSION)},
            "Unsupported/unregistered historical contract or identity")
    bound = binding(dataset,version)
    f.base_uri(record["base_uri"])
    m.scoped_url(record["base_uri"],False)
    blob=reader(record["base_uri"]+"manifest.json")
    require(type(blob) is bytes and 0<len(blob)<p.LIMIT and f.digest(blob)==record["manifest_sha256"],"Historical manifest checksum mismatch")
    manifest=p.canonical(blob)
    fields(manifest,MANIFEST_FIELDS)
    require(all(manifest[k]==record[k] for k in ("contract","dataset_id","version")) and
            manifest["staging_manifest_sha256"]==bound.stage_sha and manifest["semantic_sha256"]==bound.semantic_sha,
            "Historical manifest identity or evidence pin mismatch")
    entry=manifest["semantic"]
    s.validate_multisource_registry(dict(schema_version=s.MULTISOURCE_VERSION,
        binding_profile=s.MULTISOURCE_BINDING,entries=[entry],bindings=[]))
    require(s.digest(entry)==bound.semantic_sha and exact(manifest["display_targets"],p.display_pins(entry)),
            "Changed historical semantics or display targets")
    stage=p.stage_evidence(manifest,entry)
    profile(entry,stage,manifest["source_mapping"])
    require(exact(manifest["boundaries"],boundary_inventory(entry)) and exact(manifest["comparison_policy"],POLICY),
            "Changed historical boundaries or comparison policy")
    return manifest


def read_assets(record,manifest,reader):
    fields(manifest["artifacts"],set(p.FORMATS))
    blobs={}
    for path,(fmt,compression) in p.FORMATS.items():
        item=manifest["artifacts"][path]
        fields(item,{"path","sha256","bytes","rows","format","compression","schema"})
        require(item["path"]==path and item["format"]==fmt and item["compression"]==compression and
                item["schema"]==CONTRACT and type(item["rows"]) is int and item["rows"]==len(h.YEARS) and
                type(item["bytes"]) is int and 0<item["bytes"]<p.LIMIT,
                "Invalid historical artifact descriptor")
        blobs[path]=f.item_bytes(reader,record["base_uri"],{k:item[k] for k in ("path","sha256","bytes")})
    rows=p.canonical(blobs["facts.json"])
    check_facts(rows,manifest["semantic"],manifest["private_staging_evidence"],manifest["source_mapping"])
    descriptors,expected=make_assets(rows)
    require(exact(manifest["artifacts"],descriptors) and blobs==expected,
            "Historical chart/table/download data or encoding mismatch")
    return rows,descriptors


@dataclass(frozen=True)
class VerifiedHistorical:
    dataset_id: str
    version: str
    manifest_sha256: str
    facts: tuple
    artifacts: tuple
    display: tuple
    quality_review: dict
    boundaries: tuple
    comparison_policy: dict
    contract: str = CONTRACT
    publication: bool = True


def validate(record,dataset,version,reader):
    """Only exact C/D can admit; no public fact assets read before both gates."""
    manifest=read_manifest(record,dataset,version,reader)
    require(record["manifest_sha256"] != OBSOLETE_MANIFEST_SHA and
            manifest["semantic_sha256"] != OBSOLETE_SEMANTIC_SHA,
            "Obsolete historical JA definition is on review hold")
    quality=p.quality(record,manifest,contract=CONTRACT)
    display=p.verified_display(manifest["semantic"])
    # Exact language reviews belong to this semantic entry, not the earlier
    # original-edition display. They cannot precede the historical A/B scope.
    key=(dataset,version)
    earliest=max(o.day(m.PLAN_REVIEWS[key]["reviewed"]),
                 *(o.day(x["reviewed"]) for x in rights.REVIEWS[key].values()))
    require(all(o.day(x["translation"]["review"]["reviewed_at"]) >= earliest for x in display),
            "Historical language review predates A/B scope")
    rows,descriptors=read_assets(record,manifest,reader)
    return VerifiedHistorical(dataset,version,record["manifest_sha256"],tuple(rows),
        tuple((record["base_uri"]+path,descriptors[path]["sha256"]) for path in p.FORMATS),
        tuple(display),quality,tuple(deepcopy(manifest["boundaries"])),deepcopy(manifest["comparison_policy"]))


def local_reader(root):
    root=Path(root).resolve()
    registry=root/"registry.json"
    require(registry.resolve()==registry and registry.is_file() and 0<registry.stat().st_size<p.LIMIT,
            "Unsafe or missing historical registry")
    record=p.canonical(registry.read_bytes())
    release=root/"release"
    require(release.resolve()==release and release.is_dir() and
            {x.name for x in release.iterdir()}=={"manifest.json",*p.FORMATS} and
            {x.name for x in root.iterdir()}=={"registry.json","release"},
            "Unexpected or missing historical asset; raw/private material is not publishable")
    def reader(uri):
        base=record["base_uri"]
        require(uri.startswith(base),"Unregistered historical URI")
        suffix=uri[len(base):]
        require(suffix in {"manifest.json",*p.FORMATS},"Unregistered historical artifact")
        target=release/suffix
        require(target.resolve()==target and target.is_file() and 0<target.stat().st_size<p.LIMIT,
                "Unsafe, absent or oversized historical artifact")
        return target.read_bytes()
    return record,reader


def validate_local(root,dataset,version):
    record,reader=local_reader(root)
    return validate(record,dataset,version,reader)


def inspect_private(root,dataset,version):
    """Private candidate QA summary only; NEVER returns public admission."""
    record,reader=local_reader(root)
    manifest=read_manifest(record,dataset,version,reader)
    rows,descriptors=read_assets(record,manifest,reader)
    return dict(publication=False,manifest_sha256=record["manifest_sha256"],rows=len(rows),
        census_benchmarks=sum(x["observation_type"]=="census_benchmark" for x in rows),
        methodology_boundaries=len(manifest["boundaries"]),artifacts=descriptors)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="action",required=True)
    for action in ("prepare","inspect-private","verify"):
        cmd=commands.add_parser(action)
        cmd.add_argument("root",type=Path)
        cmd.add_argument("dataset")
        cmd.add_argument("version")
        if action=="prepare":
            cmd.add_argument("base_uri")
            cmd.add_argument("output",type=Path)
    args=parser.parse_args()
    try:
        if args.action=="prepare":
            record,blobs=prepare(args.root,args.dataset,args.version,args.base_uri)
            p.write_private(args.output,record,blobs)
            print("Private candidate only; publication NOT approved. Manifest:",record["manifest_sha256"])
        elif args.action=="inspect-private":
            audit=inspect_private(args.root,args.dataset,args.version)
            print("Private QA only; publication NOT approved.",f.json_bytes(audit).decode())
        else:
            result=validate_local(args.root,args.dataset,args.version)
            print(f"Historical public admission passed for {len(result.facts)} rows; manifest {result.manifest_sha256}. No upload performed.")
    except (OSError,ValueError,KeyError,TypeError) as error:
        parser.error(str(error))


if __name__=="__main__":
    main()
