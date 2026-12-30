"""Fictional source files and mock approvals ONLY in this test harness."""
from copy import deepcopy
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from nihonmetrics import federation as f, multisource as m, observations as o, rights, semantic as s
from tests.semantic_fixture import entry, text

DS = "mock.demographics.multisource"
TERMS = b"Fictional terms; not government data or genuine clearances.\n"


def day(p):
    return dict(id=p,start=p+"-01-01",end=p+"-12-31",
                reference=p+("-05-05" if p=="1946" else "-10-01"))


def make_bundle(revision=False, version="1", predecessor=None):
    global_periods = [day(str(p)) for p in range(1942,1948)]
    gap = dict(period="1944",geography="MOCK",reason="Fictional unavailable year")
    breaks = [dict(period=p,reason="Fictional change of reference convention") for p in ("1946","1947")]
    series = [dict(geography="MOCK",category=c) for c in ("all","subset")]
    coverage = dict(periods=global_periods,series=series,
                    gaps=[dict(period=p,series=series[1],reason="Fictional subset unavailable") for p in ("1942","1943","1944")]
                         +[dict(period="1944",series=series[0],reason="Fictional unavailable year")])
    # Synthetic stand-in, NOT any real source table or code.
    base_scope = dict(publisher="Fictional publisher",table_id="fixture-old",source_url="https://source.example.invalid/old",
        revision="fixture-old-1",released="2020-01-01",retrieved="2020-02-01T00:00:00Z",
        snapshot_sha256="0"*64,terms_url="https://source.example.invalid/terms",terms_revision="fixture-1",
        terms_sha256=f.digest(TERMS),license="PDL-1.0",citation="Fictional catalog source only",
        transformation="Synthetic test transformation",route="download",api_credit=None,coverage="pending",gaps="pending")
    e = entry(DS,"1",base_scope,dict(grain="annual",earliest="1942",latest="1947",gaps={}),"population")
    e["coverage"].update(gaps=[gap],breaks=breaks)
    e["fields"].append(dict(id=DS+".category",name="category",role="dimension",datatype="string",
                            unit="code",source_columns=[dict(source_id="archive",original_field="category",label_ja="架空区分")],
                            **text("geography")))
    e["row_grain"].append(DS+".category")
    for field in e["fields"]:
        field["source_columns"].append(dict(source_id="modern",original_field="new_"+field["name"],label_ja="架空列"))
    scopes, raw_data, mappings = {}, {}, {}
    base = "https://demographics.example.invalid/releases/"+version+"/"
    for source_id, old in (("archive",True),("modern",False)):
        scope = deepcopy(base_scope)
        if not old:
            scope.update(table_id="fixture-new",source_url="https://source.example.invalid/new",
                         revision="fixture-new-2",released="2024-01-01",retrieved="2024-02-01T00:00:00Z")
        columns = {field["name"]:field["name"] if old else "new_"+field["name"] for field in e["fields"]}
        periods = global_periods[:4] if old else global_periods[3:]
        local_series = series[:1] if old else series
        unit = "person" if old else "thousand_person"
        indicator = e["indicators"][0]
        measures = {indicator["id"]:dict(unit="person",denominator=None,
                        original_unit="架空人" if old else "架空千人",original_denominator=None)}
        vals = [("1942","all","0","observed"),("1943","all","X","suppressed"),("1945","all","9","observed")] if old else [
             ("1945","all","0.010" if revision else "0.009","observed"),("1945","subset","0.002","observed"),
             ("1946","all","0.013","observed"),("1946","subset","0","observed"),
             ("1947","all","0.015","observed"),("1947","subset","?","unknown")]
        rows = [{columns[k]:v for k,v in dict(period=p,geography="架空",category=cat,value=value,state=state).items()}
                for p,cat,value,state in vals]
        payload = dict(synthetic=True,revision=scope["revision"],table_id=scope["table_id"],
                       measures={indicator["id"]:{k:measures[indicator["id"]][k] for k in ("original_unit","original_denominator")}},rows=rows)
        blob = f.json_bytes(dict(source=payload,locators=[f"fictional-sheet!row-{i+1}" for i in range(len(rows))]))
        scope["snapshot_sha256"] = f.digest(blob)
        profile = dict(contract=o.VERSION,dataset_id=DS,semantic_version="1",semantic_sha256="pending",
                source_id=source_id,source_revision=scope["revision"],snapshot_sha256=f.digest(blob),
                columns=columns,periods={p["id"]:p for p in periods},geography={"架空":"MOCK"},
                dimensions={"category":{x["category"]:x["category"] for x in local_series}},series=local_series,
                measures=measures,statuses={k:k for k in s.STATES},
                missing_tokens={k:(["X"] if k=="suppressed" else ["?"] if k=="unknown" else [None])
                                for k in s.STATES if k!="observed"})
        mapping = dict(contract=m.CONTRACT,adapter=m.SYNTHETIC_ADAPTER,
            coverage=dict(earliest=periods[0]["id"],latest=periods[-1]["id"],gaps=[gap] if old else [],
                          breaks=[] if old else breaks),
            series_gaps=([dict(period="1944",series=series[0],reason=gap["reason"])] if old else []),
            interpretation=dict(meaning_sha256=s.digest(s.meaning(e)),canonical_meaning=s.meaning(e),population_scope_ja="架空人口",
                methodology_ja="架空集計",geography_ja="架空地域",evidence_url="https://source.example.invalid/mapping"),
            units={indicator["id"]:dict(source_unit=unit,factor=1 if old else 1000)},profile=profile)
        scope.update(coverage=m.scoped_coverage(mapping),gaps=o.canonical(mapping["coverage"]["gaps"]))
        scopes[source_id],raw_data[source_id],mappings[source_id] = scope,blob,mapping
    e["sources"] = [dict(id=ident,table_label_ja="架空表（公式統計ではない）",rights_scope_sha256=s.digest(scope),
                **{k:scope[k] for k in ("publisher","table_id","source_url","revision","released","retrieved","snapshot_sha256")})
                for ident,scope in scopes.items()]
    semantic = dict(schema_version=s.MULTISOURCE_VERSION,binding_profile=s.MULTISOURCE_BINDING,entries=[e],bindings=[])
    manifest = dict(contract=m.CONTRACT,classification="synthetic",dataset_id=DS,version=version,domain=e["domain"],
        previous_sha256=predecessor,semantic_version="1",semantic_sha256=s.digest(e),dependencies=deepcopy(m.DEPENDENCIES),
        publication_enabled=False,revision_note="Fictional initial or revised staging",coverage=coverage,
        rights=dict(dataset_id=DS,version=version,sources=scopes),raw={},overlaps={},artifacts={})
    blobs, all_rows = {}, []
    gperiods,gseries,expected = m.inventory(e,coverage)
    for ident, mapping in mappings.items():
        mapping["profile"]["semantic_sha256"] = s.digest(e)
        raw = {}
        for kind, asset in (("snapshot",raw_data[ident]),("terms",TERMS),("mapping",f.json_bytes(mapping))):
            path=ident+"-"+kind+".json" if kind!="terms" else ident+"-terms.txt"
            raw[kind]=f.descriptor(path,asset)
            blobs[base+path]=asset
        manifest["raw"][ident]=raw
        source=next(x for x in e["sources"] if x["id"]==ident)
        all_rows.extend(m.replay_source(e,source,scopes[ident],mapping,raw_data[ident],gperiods,gseries,version))
    overlap = next(r for r in all_rows if r["period_id"]=="1945" and r["source_id"]=="archive")
    manifest["overlaps"][s.digest(list(m.logical_key(e,overlap)))]=dict(
        sources=["archive","modern"],selected="modern",kind="revision" if revision else "identical",
        reason="Fictional exact value/revision comparison",evidence_url="https://review.example.invalid/mock")
    rows=m.select_rows(e,all_rows,expected,manifest["overlaps"])
    for fmt,(format_name,compression) in f.FORMATS.items():
        blob=m.encode(rows,fmt)
        path="staging."+fmt
        manifest["artifacts"][fmt]=f.descriptor(path,blob)|dict(rows=len(rows),format=format_name,compression=compression,schema=m.CONTRACT)
        blobs[base+path]=blob
    encoded=f.json_bytes(manifest)
    blobs[base+"manifest.json"]=encoded
    record=dict(dataset_id=DS,version=version,base_uri=base,manifest_sha256=f.digest(encoded),previous_sha256=predecessor,
                semantic_version="1",semantic_sha256=s.digest(e))
    registry=dict(contract=m.CONTRACT,semantic=semantic,releases=[record])
    today=s.date_today()
    reviews={(DS,version):{ident:dict(status="approved",reviewer="Fictional fixture reviewer",reviewed=str(today),
                expires=str(today+timedelta(days=30)),exceptions="cleared",evidence_url="https://review.example.invalid/mock",
                redistribution=True,adaptation=True,compatible=True,scope=deepcopy(scope)) for ident,scope in scopes.items()}}
    plans={(DS,version):dict(contract=m.CONTRACT,classification="synthetic_fixture",manifest_sha256=f.digest(encoded),
                semantic_sha256=s.digest(e),status="approved",reviewer="Fictional fixture reviewer",
                evidence_url="https://review.example.invalid/mock",reviewed=str(today),expires=str(today+timedelta(days=30)),
                rationale="Synthetic fixture decision only")}
    return registry,manifest,blobs,reviews,plans


def write_bundle(root,registry,blobs):
    root=Path(root)
    (root/"registry.json").write_bytes(f.json_bytes(registry))
    for record in registry["releases"]:
        directory=root/"releases"/record["dataset_id"]/record["version"]
        directory.mkdir(parents=True,exist_ok=True)
        for uri,blob in blobs.items():
            if uri.startswith(record["base_uri"]):
                path=directory/uri[len(record["base_uri"]):]
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(blob)


def verify_reference():
    results=[]
    for revision in (False,True):
        registry,_,blobs,reviews,plans=make_bundle(revision)
        with TemporaryDirectory() as root, patch.object(rights,"REVIEWS",reviews), patch.object(m,"PLAN_REVIEWS",plans):
            write_bundle(root,registry,blobs)
            verified=m.validate_local_bundle(root,DS,"1")
            require_expected(verified,revision)
            results.append(verified)
    return results


def require_expected(verified,revision):
    rows=[dict(zip(m.COLUMNS,row)) for row in verified.rows]
    expected=[("1942","archive",0,"observed"),("1943","archive",None,"suppressed"),
              ("1945","modern",10 if revision else 9,"observed"),("1945","modern",2,"observed"),
              ("1946","modern",13,"observed"),("1946","modern",0,"observed"),
              ("1947","modern",15,"observed"),("1947","modern",None,"unknown")]
    assert [(r["period_id"],r["source_id"],r["integer_value"],r["state"]) for r in rows]==expected
    assert not verified.publication
    assert all(r["classification"]=="synthetic_multisource_staging" and r["source_locator"] for r in rows)
    for fmt,_,_,blob in verified.artifacts:
        assert m.decode(blob,fmt)==rows and m.encode(rows,fmt)==blob


if __name__=="__main__":
    batches=verify_reference()
    print(f"Verified {sum(len(x.rows) for x in batches)} fictional multi-source staged observations in "
          f"{len(batches)} exact-reviewed mock bundles with both compressed formats. Publication disabled.")
