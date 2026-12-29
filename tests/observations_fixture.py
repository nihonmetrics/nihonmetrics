"""Entirely invented source rows; not mappings for the four candidate agencies."""
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from nihonmetrics import federation as f, observations as o, semantic as s
from tests.semantic_fixture import build_reference, entry, text

ROOT = Path(__file__).resolve().parents[1]/"fixtures/observations"


def period(p, time, reference=None):
    start,end = o.bounds(p,time)
    return dict(id=p,start=str(start),end=str(end),reference=reference)


def make_fixture(kind="population", irregular=False):
    sem, _, _, _ = build_reference()
    scope = deepcopy(sem["entries"][0]["sources"][0])
    scope.update(table_id="invented-"+kind,revision="invented-1",snapshot_sha256="0"*64,
                 released="2025-04-01",retrieved="2025-04-02T00:00:00Z",
                 source_url="https://source.example.invalid/invented-"+kind)
    ds = "mock.demographics.historical" if kind=="population" else "mock.economy.historical"
    labels = ["1942","1943","1944","1945","1946"] if not irregular else (
        ["1922-04-03","1971-04-05","2024-04-07"] if kind=="population" else
        ["1901-05-01/1904-07-31","1951-01-01/1953-12-31","2023-09-01/2025-02-28"])
    coverage = dict(grain="irregular" if irregular else "annual",earliest=labels[0],latest=labels[-1],gaps={})
    e = entry(ds,"1",scope,coverage,kind)
    e["geography"]["codes"] = ["MOCK-A","MOCK-B"]
    e["coverage"]["gaps"] = [dict(period=labels[1],geography="MOCK-B",reason="invented archive gap")]
    e["coverage"]["breaks"] = [dict(period=labels[-1],reason="invented scope break; no comparability asserted")]
    columns = dict(period="架空期間",geography="架空地域",value="架空値",state="架空状態",category="架空区分")
    e["fields"].append(dict(id=ds+".category",name="category",role="dimension",datatype="string",
        unit="code",source_columns=[dict(source_id="archive",original_field=columns["category"],label_ja="架空区分")],
        **text("geography")))
    e["row_grain"].append(ds+".category")
    for field in e["fields"]:
        field["source_columns"][0]["original_field"] = columns[field["name"]]
    i = e["indicators"][0]
    original_measure = dict(original_unit="架空人数" if kind=="population" else "架空円／人",
                            original_denominator=None if kind=="population" else "架空従業者")
    profile = dict(contract=o.VERSION,dataset_id=ds,semantic_version="1",semantic_sha256="",
                   source_id=scope["id"],source_revision=scope["revision"],snapshot_sha256="",
                   columns=columns,periods={},geography={"架空甲":"MOCK-A","架空乙":"MOCK-B"},
                   dimensions={"category":{"架空総数":"all","架空部分":"subset"}},
                   series=[dict(geography=g,category=c) for g,c in
                           [("MOCK-A","all"),("MOCK-A","subset"),("MOCK-B","all")]],
                   measures={i["id"]:dict(unit=i["measure"]["unit"],denominator=i["measure"]["denominator"],
                                          **original_measure)},
                   statuses={"有効":"observed","欠測":"missing","不明":"unknown","秘匿":"suppressed",
                             "対象外":"not_applicable","なし":"not_available"},
                   missing_tokens={"missing":["NA"],"unknown":["?"],"suppressed":["X"],
                                   "not_applicable":[None],"not_available":[None]})
    raw_rows = []
    for idx,p in enumerate(labels):
        raw_period = "架空期"+str(idx)
        start,end = o.bounds(p,e["time"])
        profile["periods"][raw_period] = period(p,e["time"],str(end) if kind=="population" else None)
        for g,c in [("架空甲","架空総数"),("架空甲","架空部分"),("架空乙","架空総数")]:
            if idx==1 and g=="架空乙":
                continue
            value = str(idx+7) if kind=="population" else "12345678901234567890.01234567890123456789"
            state = "有効"
            if idx==0 and c=="架空部分":
                value = "0" if kind=="population" else "0.000"
            elif idx==1 and c=="架空部分":
                value,state = "X","秘匿"
            elif idx==2 and c=="架空部分":
                value,state = "?","不明"
            raw_rows.append(dict(zip(columns.values(),[raw_period,g,value,state,c])))
    raw = dict(synthetic=True,revision=scope["revision"],table_id=scope["table_id"],
               measures={i["id"]:original_measure},rows=raw_rows)
    blob = f.json_bytes(raw)
    e["sources"][0]["snapshot_sha256"] = f.digest(blob)
    e["sources"][0]["rights_scope_sha256"] = s.digest({"synthetic_fixture":scope["table_id"],"snapshot":f.digest(blob)})
    profile.update(snapshot_sha256=f.digest(blob),semantic_sha256=s.digest(e))
    return dict(schema_version=s.STAGING_VERSION if irregular else s.VERSION,
                binding_profile=s.BINDING_PROFILE,entries=[e],bindings=[]),profile,blob


def repin(registry, profile, raw):
    """Test only: re-pin mutated bytes to exercise validation after hash check."""
    blob = f.json_bytes(raw)
    e = registry["entries"][0]
    e["sources"][0]["snapshot_sha256"] = profile["snapshot_sha256"] = f.digest(blob)
    profile["semantic_sha256"] = s.digest(e)
    return blob


def legacy_profile(entry):
    source = entry["sources"][0]
    i = entry["indicators"][0]
    time = entry["time"]
    coverage = entry["coverage"]
    if time["grain"]=="annual":
        periods = [str(y) for y in range(int(coverage["earliest"]),int(coverage["latest"])+1)]
    else:
        periods = [f"{idx//12:04d}-{idx%12+1:02d}" for idx in range(
            s.period_index(coverage["earliest"],time),s.period_index(coverage["latest"],time)+1)]
    return dict(contract=o.VERSION,dataset_id=entry["dataset_id"],semantic_version=entry["semantic_version"],
                semantic_sha256=s.digest(entry),source_id=source["id"],source_revision=source["revision"],
                snapshot_sha256=source["snapshot_sha256"],columns={k:k for k in f.COLUMNS},
                periods={p:period(p,time,str(o.bounds(p,time)[1]) if time["period_basis"]=="point" else None)
                         for p in periods},geography={"MOCK":"MOCK"},dimensions={},series=[{"geography":"MOCK"}],
                measures={i["id"]:dict(unit=i["measure"]["unit"],denominator=None,original_unit="count",
                                       original_denominator=None)},statuses={k:k for k in s.STATES},
                missing_tokens={k:[None] for k in s.STATES if k!="observed"})


def verify_reference():
    counts = []
    for name, kind, irregular in (("annual","population",False),("survey","population",True),
                                  ("interval","wages",True)):
        registry, profile, raw = make_fixture(kind,irregular)
        for suffix, expected in (("registry.json",f.json_bytes(registry)),("mapping.json",f.json_bytes(profile)),
                                 ("raw.json",raw)):
            if (ROOT/(name+"-"+suffix)).read_bytes()!=expected:
                raise ValueError("Fixture differs from pinned synthetic snapshot")
        records = o.normalize(registry,profile,raw)
        for fmt in f.FORMATS:
            blob = o.encode(records,fmt)
            if blob != o.encode(records,fmt) or records != o.decode(blob,fmt):
                raise ValueError("Encoding mismatch")
        counts.append(len(records))
    sem, registry, blobs, reviews = build_reference()
    with patch("nihonmetrics.rights.REVIEWS",reviews):
        for release in registry["releases"]:
            ds,ver = release["dataset_id"],release["version"]
            e = next(e for e in sem["entries"] if (e["dataset_id"],e["semantic_version"])==(ds,ver))
            records = o.normalize_bound_release(registry,sem,ds,ver,blobs.__getitem__,legacy_profile(e))
            if not all(r["manifest_sha256"]==release["manifest_sha256"] for r in records):
                raise ValueError("Manifest pin missing")
            counts.append(len(records))
    return counts


if __name__ == "__main__":
    counts = verify_reference()
    print(f"Verified {sum(counts)} synthetic staging observations in {len(counts)} batches, "
          "including 3 immutable release bindings and exact compressed round trips. No publication.")
