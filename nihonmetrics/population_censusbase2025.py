"""Private single-observation annual 2025 Census-base candidate; no admission."""
import argparse
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import os
import re
from urllib.parse import urlsplit, parse_qs
from zipfile import ZipFile

from openpyxl import load_workbook

from . import federation as f, observations as o, population_totals as p, semantic as s
from .rights import require

# Deliberately not in the ordinary-format adapter's EDITIONS allowlist.
EDITION=p.Edition("000040526742","aa173024c2aec00d91892fef0fdb4ab2ead8cd2bba66f69939ef8b57155a1038",
                  24710,"2026-11-20","2026-12-30T23:05:56Z",2025,2025)
SOURCE=EDITION.file_id
DATASET="demographics.estimates.censusbase2025"
INDICATOR=DATASET+".count"
ADAPTER="estat-pop-2025-census-base-table1-v1"
BASE="https://private.invalid/estat-censusbase2025-v1/"
URL="https://www.e-stat.go.jp/en/stat-search/files?stat_infid=000040526742"
FORMAT_URL="https://www.e-stat.go.jp/news/20201225"
CENSUS_URL="https://www.stat.go.jp/data/kokusei/2025/kekka/pdf/summary_01.pdf#page=1"
METHOD_URL="https://www.stat.go.jp/data/jinsui/11.html"
INDEX_URL="https://www.stat.go.jp/data/jinsui/2.html"
EVIDENCE_SHA="1cde8468238f33bda82afd3876448275bc35b6f94a7bf28ec76542d04013231c"
DOWNLOAD="/stat-search/file-download?statInfId="+SOURCE+"&fileKind=4"
DATE_TOKEN="－総人口、日本人人口、外国人人口（2025年10月１日現在）"
NOTE="令和７年国勢調査（不詳補完値）の年齢・国籍不詳を更にあん分した人口"
COLUMNS={"period":"表題(P4)","geography":"adapter_scope","value":p.SCOPE,"state":"adapter_cell_state"}
LOCATOR="第１表!J19"


def check_receipt(r):
    url=urlsplit(r["catalog"])
    require(url.scheme=="https" and url.netloc=="www.e-stat.go.jp" and url.path=="/stat-search/files"
            and parse_qs(url.query).get("stat_infid")==[SOURCE],"Inspection receipt catalog mismatch")
    require(r["id"]==SOURCE and r["sha256"]==EDITION.sha256 and r["bytes"]==EDITION.size
            and r["local_path"]=="raw/"+SOURCE+".xlsx" and r["href"]==DOWNLOAD
            and r["listedVariants"]==[{"href":DOWNLOAD,"text":"EXCEL\n閲覧用"}]
            and re.fullmatch(re.escape(EDITION.retrieved[:-1])+r"(?:\.\d{3})?Z",r["completedAt"]),
            "Inspection receipt differs from exact viewing-format download")
    return {key:r[key] for key in ("id","href","completedAt","sha256","bytes","catalog","listedVariants")}


def extract(sheet):
    require(sheet.title=="第１表" and sheet.sheet_state=="visible" and not sheet.protection.sheet
            and not sheet.row_dimensions[19].hidden and not any(sheet.column_dimensions[c].hidden for c in "HIJKL"),
            "Wrong, hidden or protected annual worksheet")
    labels={"O4":"第１表 年齢（各歳）、男女別人口","P4":DATE_TOKEN,
            "O5":"Table 1. Population by Age (Single Years) and Sex",
            "P5":"‐ Total population, Japanese population, Foreign population, October 1, 2025",
            "H8":"（単位 千人）","R8":"(Thousand persons)",
            "J11":"総人口 Total population","M11":"日本人人口 Japanese population",
            "P11":"外国人人口 Foreign population","H13":"年齢","H15":"Age",
            "J14":"男女計","K14":"男","L14":"女","J16":"Both sexes","K16":"Male","L16":"Female",
            "H19":"総数","I19":"Total","H145":"注) "+NOTE,
            "P145":"Note) The 2025 Population Census (Result with Imputation; unknown age and nationality population is included",
            "P146":"after being further prorated to each age and nationality population.)"}
    for cell,label in labels.items():
        p.check_label(sheet,cell,label)
    require(sheet["P4"].value==DATE_TOKEN and sheet["A19"].value=="00100"
            and sheet["D19"].value=="01","Changed literal reference label or source classification codes")
    total,male,female=(p.read_count(sheet[c]) for c in ("J19","K19","L19"))
    require(abs(total-male-female)<=1,"Sex total parity outside one published thousand")
    row={COLUMNS["period"]:sheet["P4"].value,COLUMNS["geography"]:"全国",p.SCOPE:str(total),
         COLUMNS["state"]:"observed"}
    qa=dict(original_title=sheet["O4"].value,original_scope_date=sheet["P4"].value,
        original_age_label=sheet["H19"].value,original_age_label_en=sheet["I19"].value,
        original_scope_label=sheet["J11"].value,original_sex_label=sheet["J14"].value,
        original_unit=sheet["H8"].value,original_note=sheet["H145"].value,
        codes={c:sheet[c].value for c in ("A19","D19")},total_cell="J19",
        male_cell="K19",female_cell="L19",male_thousands=male,female_thousands=female,
        sex_parity_delta_thousand=total-male-female,reference_date="2025-10-01")
    return row,qa


def decode_with_qa(blob):
    require(type(blob) is bytes and len(blob)==EDITION.size and f.digest(blob)==EDITION.sha256,
            "Unpinned or changed official workbook")
    with ZipFile(BytesIO(blob)) as z:
        names=z.namelist()
        require(len(names)==len(set(names)) and not any(re.search(
            r"xl/(?:drawings|media|externalLinks|embeddings|vbaProject)",name,re.I) for name in names),
            "Unexpected embedded, linked or duplicate workbook content")
    book=load_workbook(BytesIO(blob),data_only=False,keep_links=False)
    try:
        require(book.sheetnames==["第１表"],"Unexpected workbook sheets")
        row,qa=extract(book.active)
    finally:
        book.close()
    return dict(synthetic=False,revision=EDITION.revision,table_id=SOURCE,
        measures={INDICATOR:dict(original_unit=p.UNIT,original_denominator=None)},rows=[row]),[LOCATOR],qa


def decode_source(blob):
    payload,loc,_=decode_with_qa(blob)
    return payload,loc


def localized(labels,definitions):
    result=p.localized(labels,definitions)
    for v in result["localized"].values():
        v["provenance"]["created_at"]="2027-01-02"
        v["provenance"]["author"]="NihonMetrics draft 2025 Census-base mapping"
    return result


def make_plan(terms,bureau):
    from . import multisource as m
    require(f.digest(terms)==p.TERMS_SHA and f.digest(bureau)==p.BUREAU_TERMS_SHA,
            "Changed rendered terms observation")
    total=localized(
        ("2025 Census-base national total population","2025年国勢調査基準の全国総人口",
         "2025年人口普查基准的全国总人口","2025년 인구총조사 기준 전국 총인구"),
        ("October 1, 2025 national total population, all ages and both sexes, annual Table 1 released November 20, 2026. Based on the final 2025 Population Census result with imputation, with remaining unknown age and nationality apportioned by the Bureau. Published to the nearest thousand persons, not exact enumeration or the earlier 2020-base monthly estimate. No cross-edition comparison.",
         "2025年10月1日現在の全国の総人口（全年齢・男女計）。2026年11月20日公表の年次第1表。2025年国勢調査確定人口（不詳補完値）の年齢・国籍不詳を統計局が更にあん分した基準人口を千人単位で四捨五入した値。国勢調査の実数や2020年基準の月次推計値ではない。異なる版との比較は行わない。",
         "2025年10月1日全国总人口（全年龄、男女合计），2026年11月20日发布的年度第1表。以2025年最终人口普查不详补全结果为基准，统计局进一步分配年龄及国籍不详人口；按千人四舍五入，非普查精确人数或2020年基准月度估计。不进行跨版本比较。",
         "2025년 10월 1일 전국 총인구(전 연령·남녀 합계), 2026년 11월 20일 공표 연차 제1표. 2025년 확정 인구총조사 불상 보완 결과를 기준으로 통계국이 연령·국적 불상 인구를 추가 배분하고 천 명 단위로 반올림한 값. 총조사 실수나 2020년 기준 월별 추계치가 아니며 판본 간 비교는 하지 않음."))
    geo=localized(("National scope, assigned code","全国（変換時の付与コード）","全国（转换时赋码）","전국(변환 시 부여 코드)"),
        ("National total according to Bureau annual index; JP is an assigned candidate code, not a source geography column.",
         "統計局の年次結果案内に基づく全国。JPは変換時に付与した候補コードであり、原表の地理項目ではない。",
         "统计局年度结果所示全国；JP为转换时赋予的候选代码，并非原表的地理字段。",
         "통계국 연차 결과 안내의 전국 범위. JP는 변환 시 부여한 후보 코드이며 원표의 지리 항목은 아님."))
    time=localized(("Reference date","基準日","基准日期","기준일"),
        ("October 1, 2025 point in calendar year, from original P4 table title, not publication date.",
         "原表P4の表題にある2025年10月1日現在。公表日ではない。","原表P4标题所示2025年10月1日，不是发布日期。",
         "원표 P4 제목의 2025년 10월 1일 기준, 공표일이 아님."))
    entry,_=p.entry_template()
    entry.update(dataset_id=DATASET,revision_note="Distinct 2025 final Census-base annual Table 1 benchmark; no overlap or cross-edition splicing.",**deepcopy(total))
    entry["geography"]=dict(system="nihonmetrics.jp",version="candidate-2025-census-base-v1",level="national",codes=[p.GEO])
    entry["row_grain"]=[DATASET+".period",DATASET+".geography"]
    entry["coverage"]=dict(earliest="2025",latest="2025",gaps=[],breaks=[
        dict(period="2025",reason="New 2025 final Census-base benchmark, rounded and further apportioned unknown age/nationality; no temporal comparison to 2020-base editions.")])
    entry["sources"]=[]
    for field in entry["fields"]:
        name=field["name"]
        field["id"]=DATASET+"."+name
        field["source_columns"]=[dict(source_id=SOURCE,original_field=COLUMNS[name],
            label_ja={"period":"表題P4の基準日","geography":"全国（変換で付与）",
                      "state":"観測状態（変換で付与）"}.get(name,p.SCOPE))]
        if name in {"period","geography","value"}:
            field.update(deepcopy({"period":time,"geography":geo,"value":total}[name]))
        else:
            for v in field["localized"].values():
                v["provenance"].update(created_at="2027-01-02",author="NihonMetrics draft 2025 Census-base mapping")
    ind=entry["indicators"][0]
    ind.update(id=INDICATOR,value_field=DATASET+".value",state_field=DATASET+".state",**deepcopy(total))
    ind["measure"].update(population_id="demographics.population.censusbase2025",
        population_definition_ja="全国総人口（全年齢、男女計）。2025年国勢調査基準。",
        methodology_id="demographics.method.estimates.censusbase2025",
        methodology_ja="2025年国勢調査確定人口（不詳補完値）の年齢・国籍不詳を更にあん分した基準人口を千人単位で四捨五入した年次第1表。2020年基準から独立した基準人口。")
    inventory=dict(periods=[p.period(2025)],series=[p.SERIES],gaps=[])
    profile=dict(contract=o.VERSION,dataset_id=DATASET,semantic_version="1",semantic_sha256="pending",
        source_id=SOURCE,source_revision=EDITION.revision,snapshot_sha256=EDITION.sha256,columns=COLUMNS,
        periods={DATE_TOKEN:p.period(2025)},geography={"全国":p.GEO},dimensions={},series=[p.SERIES],
        measures={INDICATOR:dict(unit="person",denominator=None,original_unit=p.UNIT,original_denominator=None)},
        statuses={"observed":"observed"},missing_tokens={})
    mapping=dict(contract=m.CONTRACT,adapter=ADAPTER,coverage=deepcopy(entry["coverage"]),series_gaps=[],
        interpretation=dict(meaning_sha256=s.digest(s.meaning(entry)),canonical_meaning=s.meaning(entry),
            population_scope_ja=ind["measure"]["population_definition_ja"],geography_ja=geo["definition_ja"],
            methodology_ja=ind["measure"]["methodology_ja"]+" 照合・版根拠："+METHOD_URL+" "+INDEX_URL+
                " "+CENSUS_URL+" 観察記録SHA-256: "+EVIDENCE_SHA,evidence_url=URL),
        units={INDICATOR:dict(source_unit="thousand_person",factor=1000)},profile=profile)
    scope=dict(publisher=p.PUBLISHER,table_id=SOURCE,source_url=URL,revision=EDITION.revision,
        released=EDITION.released,retrieved=EDITION.retrieved,snapshot_sha256=EDITION.sha256,terms_url=p.TERMS_URL,
        terms_revision="e-Stat GJSTU 2.0 (2016-01-29), factual data exception; Bureau PDL1.0 (2025-03-07)",
        terms_sha256=p.TERMS_SHA,license="e-Stat-GJSTU-2.0",
        citation=f"Statistics Bureau of Japan, Population Estimates, annual Table 1, file {SOURCE}, published {EDITION.released}, {URL}, accessed 2026-12-31 JST.",
        transformation="Processed by NihonMetrics: only literal numeric fact "+LOCATOR+
            ", both sexes/all ages; scale published thousands by 1000 without added precision. "+
            "Legacy presentation-format download fileKind=4 (agency format notice "+FORMAT_URL+
            "); no API, layout, other values, raw workbook, census enumeration substitution, joins or endorsement. Evidence observation SHA-256 "+EVIDENCE_SHA+".",
        route="download",api_credit=None,coverage=m.scoped_coverage(mapping),gaps=o.canonical([]))
    entry["sources"]=[dict(id=SOURCE,table_label_ja="年齢（各歳）、男女別人口－総人口、日本人人口、外国人人口（2025年10月1日現在）",
        rights_scope_sha256=s.digest(scope),**{k:scope[k] for k in ("publisher","table_id","source_url","revision","released","retrieved","snapshot_sha256")})]
    profile["semantic_sha256"]=s.digest(entry)
    semantic=dict(schema_version=s.MULTISOURCE_VERSION,binding_profile=s.MULTISOURCE_BINDING,entries=[entry],bindings=[])
    s.validate_multisource_registry(semantic)
    return entry,semantic,inventory,scope,mapping


def corroborate(payload,qa,observation):
    """Final Census is independent rendering and precision check, not a replacement."""
    c=observation["census"]
    require(c["url"]==CENSUS_URL and c["release"]=="2026-09-29" and c["reference_date"]=="2025-10-01"
            and c["status"]=="final" and c["unit"]=="person","Wrong final Census reference or vintage")
    nums=[c[x] for x in ("persons","male_persons","female_persons")]
    require(all(type(n) is int and n>0 for n in nums) and nums[0]==sum(nums[1:]),
            "Invalid final Census integer/sex parity")
    total=int(payload["rows"][0][p.SCOPE])
    require([(n+500)//1000 for n in nums]==[total,qa["male_thousands"],qa["female_thousands"]],
            "Workbook totals do not reconcile to rounded final Census")
    cat=observation["catalog"]
    require(cat["file_id"]==SOURCE and cat["published_jst"]=="2026-11-20 14:00"
            and cat["statistics_code"]=="00200524" and cat["table_number"]==1 and cat["frequency"]=="Yearly"
            and cat["survey_year"]==2025,"Catalog evidence mismatch")
    require(observation["format"]["url"]==FORMAT_URL and observation["format"]["receipt_route"]=="fileKind=4",
            "Viewing-format evidence mismatch")
    require(observation["availability"]["latest_annual_year"]==2025 and observation["availability"]["annual_index_url"]==INDEX_URL,
            "Annual availability evidence mismatch")
    excluded=observation["excluded"]
    require(len(excluded)==2 and all(x["reference_date"]=="2025-10-01" and x["unit"]=="thousand_person"
            and type(x["total"]) is int and x["total"]!=total for x in excluded),"Conflicting or ambiguous editions")
    return dict(final_census=c,rounded_census_total_matches=True,rounding_difference_persons=1000*total-nums[0],
        rounded_sex_counts_match=True,census_rows_contributed=0,excluded=excluded,
        availability=observation["availability"],format=observation["format"])


def build(root,evidence_dir):
    from . import historical_publication, multisource as m, publication, rights
    root,evidence_dir=map(Path,(root,evidence_dir))
    terms=(root/"evidence/estat-en-terms.json").read_bytes()
    bureau=(root/"evidence/bureau-terms.json").read_bytes()
    entry,semantic,coverage,scope,mapping=make_plan(terms,bureau)
    receipts=f.parse((root/"review/sanitized-manifest.json").read_bytes())["receipts"]
    matched=[r for r in receipts if r["id"]==SOURCE]
    require(len(matched)==1,"Missing or repeated inspection receipt")
    receipt=check_receipt(matched[0])
    blob=(root/"raw"/(SOURCE+".xlsx")).read_bytes()
    payload,locators,qa=decode_with_qa(blob)
    evidence=(evidence_dir/"official-observation.json").read_bytes()
    require(f.digest(evidence)==EVIDENCE_SHA,"Changed official source observations")
    diag=corroborate(payload,qa,f.parse(evidence))
    periods,series,expected=m.inventory(entry,coverage)
    rows=m.select_rows(entry,m.replay_source(entry,entry["sources"][0],scope,mapping,blob,periods,series,"1"),expected,{})
    require(len(rows)==1 and rows[0]["period_id"]=="2025" and rows[0]["reference_date"]=="2025-10-01"
        and rows[0]["geography_code"]==p.GEO and rows[0]["integer_value"]==1000*int(payload["rows"][0][p.SCOPE])
        and rows[0]["source_locator"]==LOCATOR and rows[0]["source_revision"]==EDITION.revision
        and rows[0]["state"]=="observed" and f.parse(rows[0]["raw_json"])==payload["rows"][0],
        "Normalized source row/date/precision mismatch")
    blobs={SOURCE+".xlsx":blob,"estat-en-terms.json":terms,"mapping.json":f.json_bytes(mapping)}
    artifacts={}
    for fmt,(form,compression) in f.FORMATS.items():
        name="staging."+fmt
        content=m.encode(rows,fmt)
        require(m.decode(content,fmt)==rows and m.encode(rows,fmt)==content,"Artifact round-trip/encoding mismatch")
        blobs[name]=content
        artifacts[fmt]=f.descriptor(name,content)|dict(rows=1,format=form,compression=compression,schema=m.CONTRACT)
    manifest=dict(contract=m.CONTRACT,dataset_id=DATASET,version="1",classification="official_candidate",domain="demographics",
        previous_sha256=None,semantic_version="1",semantic_sha256=s.digest(entry),dependencies=m.DEPENDENCIES,
        publication_enabled=False,revision_note=entry["revision_note"],coverage=coverage,rights=dict(dataset_id=DATASET,version="1",sources={SOURCE:scope}),
        raw={SOURCE:dict(snapshot=f.descriptor(SOURCE+".xlsx",blob),terms=f.descriptor("estat-en-terms.json",terms),
                         mapping=f.descriptor("mapping.json",blobs["mapping.json"]))},overlaps={},artifacts=artifacts)
    manifest_blob=f.json_bytes(manifest)
    record=dict(dataset_id=DATASET,version="1",base_uri=BASE,manifest_sha256=f.digest(manifest_blob),
        previous_sha256=None,semantic_version="1",semantic_sha256=s.digest(entry))
    registry=dict(contract=m.CONTRACT,semantic=semantic,releases=[record])
    m.check_registry(registry)
    blobs["manifest.json"]=manifest_blob
    denials={}
    for name,check in (("rights",lambda:rights.check_rights(manifest["rights"])),
                       ("plan",lambda:m.plan_review(record,manifest,entry)),
                       ("staging",lambda:m.validate_release(registry,DATASET,"1",lambda uri:blobs[uri.removeprefix(BASE)])),
                       ("public_profile",lambda:publication.profile(entry,manifest)),
                       ("historical_profile",lambda:historical_publication.profile(entry,manifest,mapping))):
        try:
            check()
        except ValueError as error:
            denials[name]=str(error)
        else:
            raise ValueError("Unexpected admission/profile; stop: "+name)
    require(denials=={"rights":"No exact audited source inventory","plan":"No trusted exact staging plan review",
        "staging":"No exact audited source inventory","public_profile":"2025 Census-base requires its own public profile",
        "historical_profile":"Unsupported historical identity"},"Unexpected denial reason")
    return registry,blobs,dict(purpose="PRIVATE draft; not admitted or public",records=1,
        manifest_sha256=record["manifest_sha256"],semantic_sha256=s.digest(entry),rights_scope_sha256=s.digest(scope),
        mapping_sha256=s.digest(mapping),receipt=receipt,source_cell_qa=qa,corroboration=diag,
        evidence=dict(official_observation_sha256=EVIDENCE_SHA,bureau_terms_sha256=p.BUREAU_TERMS_SHA),
        gate_denials=denials,proposed_artifacts=artifacts)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inspection_directory",type=Path)
    parser.add_argument("evidence_directory",type=Path)
    parser.add_argument("private_output_directory",type=Path)
    args=parser.parse_args()
    registry,blobs,qa=build(args.inspection_directory,args.evidence_directory)
    os.umask(0o077)
    out=args.private_output_directory
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    dest=out/"releases"/DATASET/"1"
    dest.mkdir(mode=0o700,parents=True)
    for name,blob in blobs.items():
        (dest/name).write_bytes(blob)
    (out/"registry.json").write_bytes(f.json_bytes(registry))
    (out/"review.json").write_bytes(f.json_bytes(qa))
    print("PRIVATE: exact 2025 annual workbook cell, final Census rounded parity, deterministic artifacts; all admission/public profiles denied.")


if __name__=="__main__":
    main()
