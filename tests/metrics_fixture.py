"""Fictional bound datasets and exact test-only pair reviews for metric CLI."""
from copy import deepcopy
from contextlib import redirect_stdout
from datetime import timedelta
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from nihonmetrics import comparability as c, federation as f, metrics as d, observations as o, rights, semantic as s
from tests.comparability_fixture import evidence
from tests.federation_fixture import catalog
from tests.observations_fixture import legacy_profile
from tests.semantic_fixture import entry

ROOT=Path(__file__).resolve().parents[1]/"fixtures/metrics"
PRIMARY="mock.demographics.metriccounts"
DENOM="mock.economy.metriccounts"
MONTHLY="mock.economy.metrictransactions"
TERMS=b"INVENTED metric test terms only. No government data or actual review.\n"
ANNUAL=("2000","2001","2002","2003","2004","2005","2006")
MONTHS=tuple(f"{2000+i//12:04d}-{i%12+1:02d}" for i in range(14))
VALUES=(100,120,90,0,30,60,75)
DENOMS=(200,200,180,100,0,120,150)
OPS=("difference","yoy_growth","ratio","share","per_capita","rolling_average","rebase")
LABELS={
    "difference":("Difference","前年差","差值","차이"),
    "yoy_growth":("Year-on-year growth","前年比増減率","同比增长率","전년 대비 증감률"),
    "ratio":("Ratio","比率","比率","비율"),
    "share":("Share","構成比","占比","구성비"),
    "per_capita":("Per capita (persons/person)","1人当たり（人／人）","人均（人／人）","1인당(명/명)"),
    "rolling_average":("Trailing average","後方移動平均","后向移动平均","후행 이동평균"),
    "rebase":("Base period equals 100","基準期＝100","基期＝100","기준 시기＝100"),
}
DEFINITIONS={
    "difference":("Current minus immediately preceding observation.","当期値から直前期の観測値を引いた差。","本期观测值减去上期观测值。","당기 관측값에서 직전기 관측값을 뺀 차이."),
    "yoy_growth":("100 times change divided by positive same-period previous-year value.","前年同期の正の値に対する増減率（百分率）。","相对于上年同期正值的百分比变化。","전년 동기의 양수 값 대비 백분율 변화."),
    "ratio":("Numerator divided by a positive, comparable denominator.","分子を比較可能な正の分母で除した値。","分子除以正的可比分母。","분자를 양의 비교 가능한 분모로 나눈 값."),
    "share":("100 times an explicitly declared part divided by its positive whole.","明示した部分を正の全体で除し100倍した値。","明确指定的部分除以正的整体并乘以100。","명시된 부분을 양의 전체로 나누고 100을 곱한 값."),
    "per_capita":("Count divided by positive person count; fictional person/person example.","正の人数を分母とする1人当たりの数（架空の人／人の例）。","计数除以正的人数；虚构的人／人示例。","계수를 양의 인원수로 나눈 값(가상 명/명 예시)."),
    "rolling_average":("Unweighted mean of a complete trailing three-period window.","欠測のない直近3期の単純平均。","完整的最近三期的算术平均值。","결측 없는 최근 3개 기간의 산술평균."),
    "rebase":("100 times current value divided by the positive explicit base-period value.","当期値を指定した正の基準期値で除し100倍した値。","本期值除以指定的正基期值并乘以100。","당기값을 지정한 양의 기준기 값으로 나누고 100을 곱한 값."),
}


def build_inputs(primary=VALUES,denominator=DENOMS,monthly=tuple(100+i*5 for i in range(14)),
                 *,gap=None,peer_released="2020-01-01",state_overrides=None):
    """All values are invented. None denotes suppression, gap omits period."""
    cat=dict(version=f.CONTRACT,datasets={})
    registry=dict(contract=f.CONTRACT,catalog=cat,releases=[])
    sem=dict(schema_version=s.VERSION,binding_profile=s.BINDING_PROFILE,entries=[],bindings=[])
    blobs,reviews={},{}
    today=s.date_today()
    for dataset,periods,values,grain,kind,template,released in (
        (PRIMARY,ANNUAL,primary,"annual","population","mock.demographics.counts","2020-01-01"),
        (DENOM,ANNUAL,denominator,"annual","population","mock.demographics.counts",peer_released),
        (MONTHLY,MONTHS,monthly,"monthly","transactions","mock.economy.counts","2020-01-01")):
        assert len(periods)==len(values)
        spec=deepcopy(catalog()["datasets"][template])
        spec.update(domain=dataset.split(".")[1],indicator_id=dataset+".count")
        for name,field in spec["fields"].items(): field["id"]=dataset+"."+name
        cat["datasets"][dataset]=spec
        gaps={gap:"Invented unavailable period"} if gap in periods else {}
        coverage=dict(grain=grain,earliest=periods[0],latest=periods[-1],gaps=gaps)
        rows=[dict(period=p,geography="MOCK",state=(state_overrides or {}).get((dataset,p),"observed" if v is not None else "suppressed"),value=v)
              for p,v in zip(periods,values) if p not in gaps]
        raw=f.json_bytes(rows)
        base="https://metrics.example.invalid/"+dataset+"/1/"
        scope=dict(publisher="Fictional metric test publisher",table_id=dataset,revision="invented-v1",
            source_url="https://source.example.invalid/"+dataset+"/1",released=released,retrieved="2020-02-01T00:00:00Z",
            snapshot_sha256=f.digest(raw),terms_url="https://source.example.invalid/metric-terms",terms_revision="invented-v1",
            terms_sha256=f.digest(TERMS),license="PDL-1.0",citation="INVENTED test citation: "+dataset,
            transformation="Synthetic identity transform only",route="download",api_credit=None,
            coverage=f.json_bytes(coverage).decode().strip(),gaps=f.json_bytes(gaps).decode().strip())
        rawdesc={}
        for name,path,blob in (("snapshot","raw-snapshot.json",raw),("terms","raw-terms.txt",TERMS)):
            rawdesc[name]=f.descriptor(path,blob);blobs[base+path]=blob
        artifacts={}
        for fmt,(form,compression) in f.FORMATS.items():
            path="data."+fmt
            blob=f.encode(rows,fmt)
            artifacts[fmt]=f.descriptor(path,blob)|dict(rows=len(rows),format=form,compression=compression,schema=f.CONTRACT)
            blobs[base+path]=blob
        manifest=dict(contract=f.CONTRACT,synthetic=True,dataset_id=dataset,version="1",domain=spec["domain"],
            previous_sha256=None,catalog_sha256=f.catalog_digest(cat,dataset),
            dependencies=dict(core=f.CONTRACT,catalog=f.CONTRACT,encoder=f.ENCODER,transform="mock-identity-v1",joins=[],datasets=[]),
            coverage=coverage,revision_note="INVENTED metric fixture, not real data",rights=dict(dataset_id=dataset,version="1",sources={"archive":scope}),
            raw={"archive":rawdesc},partitions=[dict(start=periods[0],end=periods[-1],artifacts=artifacts)])
        mbytes=f.json_bytes(manifest);blobs[base+"manifest.json"]=mbytes
        record=dict(dataset_id=dataset,version="1",base_uri=base,manifest_sha256=f.digest(mbytes),previous_sha256=None)
        registry["releases"].append(record)
        item=entry(dataset,"1",scope,coverage,kind);sem["entries"].append(item)
        sem["bindings"].append(dict(dataset_id=dataset,data_version="1",manifest_sha256=record["manifest_sha256"],
                                   semantic_version="1",semantic_sha256=s.digest(item)))
        reviews[(dataset,"1")]={"archive":dict(status="approved",reviewer="Fictional test double, not a human review",
            reviewed=str(today),expires=str(today+timedelta(days=30)),exceptions="cleared",
            evidence_url="https://review.example.invalid/metric-test",redistribution=True,adaptation=True,
            compatible=True,scope=scope)}
    batches,records,specs={},{},{}
    with patch.object(rights,"REVIEWS",reviews):
        for item in sem["entries"]:
            dataset=item["dataset_id"];profile=legacy_profile(item)
            batches[dataset]=c.BatchInput(profile)
            normalized=o.normalize_bound_release(registry,sem,dataset,"1",blobs.__getitem__,profile)
            records[dataset]=normalized
            anchor=next(r for r in normalized if r["state"]=="observed")
            specs[dataset]=d.make_input(normalized,anchor["observation_id"],reviews[(dataset,"1")]["archive"]["scope"])
    return sem,registry,blobs,reviews,batches,records,specs


def metric(specs,op,*,dataset=PRIMARY,baseline="2000"):
    labels,definitions=LABELS[op],DEFINITIONS[op]
    localized={lang:dict(label=label,definition=definition,provenance=dict(method="synthetic",
        author="NihonMetrics invented metric fixture",created_at="2020-02-01",source_definition_sha256=s.digest(definitions[1])),
        state="draft",flags=["Fictional fixture; no human language review"],review=None)
        for lang,label,definition in zip(("en","ja","zh","ko"),labels,definitions)}
    inputs={"primary":deepcopy(specs[dataset])}
    relation={"ratio":"same_unit","share":"part_of_whole","per_capita":"population"}.get(op,"none")
    if op in d.TWO_INPUT:inputs["denominator"]=deepcopy(specs[DENOM])
    return dict(metric_id="mock.metrics."+op.replace("_","")+"."+("monthly" if dataset==MONTHLY else "annual"),
        version="1",previous_sha256=None,revision_note="Initial invented metric definition",classification="synthetic",
        origin="nihonmetrics_calculated",definition_ja=definitions[1],purpose="Synthetic arithmetic and provenance demonstration only.",
        localized=localized,unit={"yoy_growth":"percent","ratio":"dimensionless","share":"percent","per_capita":"dimensionless",
            "rebase":"index"}.get(op,inputs["primary"]["unit"]),
        formula=dict(operator=op,window=3 if op=="rolling_average" else None,baseline_period=baseline if op=="rebase" else None,
            denominator_relationship=relation,relationship_note=None if relation=="none" else
            {"same_unit":"Invented same-unit comparable counts; no causal meaning.",
             "part_of_whole":"In this invented test the numerator is a declared part of the denominator; no actual subset claim.",
             "population":"Invented person/person arithmetic only; real dissimilar measures not approved."}[relation]),
        policy=deepcopy(d.POLICY),rounding=dict(mode="half_even",decimal_places=2),inputs=inputs,
        limitations=["Synthetic fixture only, not public or official.","No aggregation across geography, dimensions, or vintages."])


def metric_registry(specs):
    return dict(contract=d.VERSION,metrics=[metric(specs,op) for op in OPS]+[metric(specs,"yoy_growth",dataset=MONTHLY)])


def selection(item,target):
    return dict(contract=d.VERSION,metric_id=item["metric_id"],metric_version=item["version"],
                metric_sha256=s.digest(item),target_period=target)


def review_inventory(records, *, primary=PRIMARY,denominator=DENOM):
    """An explicit fictional test harness; no production inventory is edited."""
    reviews={}
    for dataset,rows in records.items():
        for i,left in enumerate(rows):
            for right in rows[i+1:]:
                req=d.pair_request(c.endpoint(rows,left["observation_id"]),c.endpoint(rows,right["observation_id"]),"temporal")
                reviews[s.digest(req)]=evidence(req)
    for left in records[primary]:
        for right in records[denominator]:
            if left["period_id"]==right["period_id"]:
                req=d.pair_request(c.endpoint(records[primary],left["observation_id"]),
                    c.endpoint(records[denominator],right["observation_id"]),"join")
                reviews[s.digest(req)]=evidence(req)
    return reviews


def write_bundle(root,sem,registry,blobs,profiles):
    root=Path(root)
    for name,doc in (("semantic.json",sem),("release-registry.json",registry),("profiles.json",profiles)):
        (root/name).write_bytes(f.json_bytes(doc))
    for record in registry["releases"]:
        dest=root/"releases"/record["dataset_id"]/record["version"]
        dest.mkdir(parents=True)
        for uri,blob in blobs.items():
            if uri.startswith(record["base_uri"]):
                (dest/uri[len(record["base_uri"]):]).write_bytes(blob)


def verify_cli():
    """Run the real offline CLI entry point with fixture-only review doubles."""
    sem,registry,blobs,review,batches,records,specs=build_inputs()
    pinned=s.load_json(ROOT/"registry.json")
    assert pinned==metric_registry(specs),"Changed pinned metric definitions or release pins"
    req=s.load_json(ROOT/"request.json")
    assert req==selection(pinned["metrics"][1],"2001"),"Changed reference request"
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        write_bundle(root,sem,registry,blobs,{"primary":batches[PRIMARY].profile})
        output=io.StringIO()
        with patch.object(rights,"REVIEWS",review),patch.object(c,"COMPARISON_REVIEWS",review_inventory(records)),redirect_stdout(output):
            d.main(["compute",str(ROOT/"registry.json"),str(ROOT/"request.json"),str(root)])
        result=f.parse(output.getvalue())
        assert f.json_bytes(result).decode()==output.getvalue()
        assert result["rounded"]["value"]=="20.00" and not result["publication"],"Unexpected reference calculation"
        return result


if __name__=="__main__":
    result=verify_cli()
    print("Verified synthetic metric CLI calculation:",result["rounded"]["value"],
          "percent; exact source/review lineage; no official data or publication.")
