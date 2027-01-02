"""Exact private Table 1 historical archive 1920–1971; no admission/publication.

As-published totals only. Geography partitions are source-specific temporal
scope identifiers, NOT modern polygons or a harmonized historical series.
"""
import argparse
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import os
import re
from zipfile import ZipFile

from openpyxl import load_workbook

from . import federation as f, observations as o, population_totals as p, semantic as s
from .rights import require
from .population_archive1972 import TITLE, NOTES, URL

EDITION=next(e for e in p.EDITIONS if e.file_id=="000000090261")
SOURCE=EDITION.file_id
DATASET="demographics.estimates.archive1920"
INDICATOR=DATASET+".count"
ADAPTER="estat-pop-archive-1920-1971-v1"
BASE="https://private.invalid/estat-archive1920-v1/"
YEARS=tuple(range(1920,1972))
CENSUS=tuple(range(1920,1940,5))+tuple(range(1950,1971,5))
MARKERS={**{y:"1)" for y in CENSUS},1940:"2)",1945:"3)",1947:"4)"}
SEX_ABSENT=tuple(range(1941,1947))
# Split at known territory context changes. These codes mean only the
# selected archive's reported geographic scope for the given period.
SCOPES=((1920,1944,"T1-1920-1944"),(1945,1951,"T1-1945-1951"),
        (1952,1953,"T1-1952-1953"),(1954,1967,"T1-1954-1967"),
        (1968,1971,"T1-1968-1971"))
YB_URL="https://www.stat.go.jp/data/nenkan/76nenkan/pdf/02.pdf"
YB_SHA="5ed9e2e4f632bba0b5add274d7ca05e4b59088ec6557e3f900dd1b84d677adc3"
YB_MARKERS={**{y:"a" for y in CENSUS if y<1940},**{y:"f" for y in CENSUS if y>=1950},
            1940:"b",1945:"c",1947:"e",1952:"g",1954:"h",1968:"i"}
SCOPE_DIFFERENCES=tuple(range(1950,1971,5))+(1971,)
COLUMNS={"period":"年次(A+B)","geography":"adapter_scope",
         "value":p.SCOPE,"state":"adapter_cell_state"}


def scope_for(year):
    require(type(year) is int and year in YEARS,"Unsupported archive year")
    return next(code for lo,hi,code in SCOPES if lo<=year<=hi)


def era_label(year):
    """Exact source A-cell labels, including ideographic spaces/digit width.

    These are year labels, not population data; no inference from column B.
    """
    require(type(year) is int and year in YEARS,"Unsupported archive year")
    n=year-1911 if year<=1926 else year-1925
    digit=str(n).translate(str.maketrans("0123456789","０１２３４５６７８９")) if n<10 else str(n)
    prefix="大正" if year==1920 else "昭和" if year==1927 else "　　"
    return prefix+digit+"年"


def period_token(year, label):
    # A and B jointly constitute the original year. JSON preserves exact
    # source label spaces and width without adding a normalization column.
    return o.canonical([label,year])


def period(year):
    result=p.period(year)
    if year==1945:
        result["reference"]="1945-11-01"
    return result


def source_locator(year):
    row=year-1920+11
    return f"第1表!D{row}"+(f" [C{row}={MARKERS[year]}]" if year in MARKERS else "")


def extract(sheet):
    require(sheet.title=="第1表" and sheet.sheet_state=="visible","Wrong archive worksheet")
    for cell,label in {"A1":TITLE,"A5":"(単位 千人)","I5":"(Thousand persons)",
                      "D7":"総人口 Total population","D8":"男女計","D9":"Both sexes",
                      "E8":"男","F8":"女",**NOTES}.items():
        p.check_label(sheet,cell,label)
    payload,locators,qa=[],[],[]
    for year in YEARS:
        i=year-1920+11
        era=sheet[f"A{i}"].value
        require(type(era) is str and era==era_label(year)
                and type(sheet[f"B{i}"].value) is int and sheet[f"B{i}"].value==year,
                "Archive original year/era drift")
        require(sheet[f"C{i}"].value==MARKERS.get(year),"Archive census/adjustment marker drift")
        total=p.read_count(sheet[f"D{i}"])
        if year in SEX_ABSENT:
            # Source note: sex detail not estimated; literal dash cells are
            # not zero or a missing total. Inspect, but do not contribute.
            require(all(type(sheet[f"{c}{i}"].value) is str
                        and p.normalized_label(sheet[f"{c}{i}"].value)=="-"
                        for c in "EF"),"Unexpected sex-detail token")
            # NFKC of fullwidth hyphen is ASCII hyphen.
            delta=None
        else:
            delta=abs(total-sum(p.read_count(sheet[f"{c}{i}"]) for c in "EF"))
            require(delta<=1,"Sex total parity outside one published thousand")
        payload.append({COLUMNS["period"]:period_token(year,era),
                        COLUMNS["geography"]:scope_for(year),p.SCOPE:str(total),
                        COLUMNS["state"]:"observed"})
        locators.append(source_locator(year))
        qa.append(dict(year=year,era_cell=f"A{i}",era_label=era,year_cell=f"B{i}",
                       marker_cell=f"C{i}",marker=MARKERS.get(year),total_cell=f"D{i}",
                       reference_date=period(year)["reference"],scope_code=scope_for(year),
                       sex_detail="not_estimated" if delta is None else "present_diagnostic_only",
                       sex_parity_delta_thousand=delta))
    return payload,locators,qa


def decode_with_qa(blob):
    require(EDITION in p.EDITIONS and type(blob) is bytes and len(blob)==EDITION.size
            and f.digest(blob)==EDITION.sha256,"Unpinned or changed official workbook")
    with ZipFile(BytesIO(blob)) as z:
        names=z.namelist()
        require(len(names)==len(set(names)) and not any(re.search(
            r"xl/(?:drawings|media|externalLinks|embeddings|vbaProject)",name,re.I) for name in names),
            "Unexpected embedded, linked or duplicate workbook content")
    book=load_workbook(BytesIO(blob),data_only=False,keep_links=False)
    try:
        require(len(book.sheetnames)==1,"Unexpected workbook sheets")
        rows,locators,qa=extract(book.active)
    finally:
        book.close()
    return dict(synthetic=False,revision=EDITION.revision,table_id=SOURCE,
                measures={INDICATOR:dict(original_unit=p.UNIT,original_denominator=None)},rows=rows),locators,qa


def decode_source(blob):
    payload,locators,_=decode_with_qa(blob)
    return payload,locators


def localized(labels,definitions):
    out=p.localized(labels,definitions)
    for text in out["localized"].values():
        text["provenance"]["created_at"]="2027-01-02"
        text["provenance"]["author"]="NihonMetrics draft earlier archive mapping"
    return out


def breaks():
    reasons={}
    def mark(year,reason):
        reasons.setdefault(year,[]).append(reason)
    mark(1920,"Start of source-specific historical archive, not modern national scope.")
    for year in CENSUS:
        mark(year,"Table 1 note 1 census population, not intercensal estimate.")
        if year+1 in YEARS:
            mark(year+1,"Transition from census benchmark to estimate.")
    mark(1940,"Table 1 note 2 corrected census population; Yearbook note b documents overseas personnel adjustment.")
    mark(1941,"Transition from corrected census; sex estimates absent 1941–1946, totals observed.")
    mark(1944,"Archive October 1 estimate, distinct from separately dated population survey and Yearbook change-only exclusion baseline.")
    mark(1945,"Table 1 note 3 corrected November 1 survey; territory exclusion of Okinawa begins.")
    mark(1946,"Return to October 1 archive reference; not April standalone survey.")
    mark(1947,"Table 1 note 4 extraordinary census; sex detail resumes; Yearbook note e describes flood omission adjustment, not separately claimed by workbook.")
    mark(1948,"Transition to October 1 estimate, not August standalone survey.")
    mark(1950,"Census residence methodology changes per Bureau overview; archive excludes Okinawa while Yearbook census total includes it.")
    mark(1952,"Yearbook note g Toshima territory context change; distinct source-scope partition, not geographic harmonization.")
    mark(1954,"Yearbook note h Amami territory context change; distinct source-scope partition.")
    mark(1968,"Yearbook note i Ogasawara territory context change; distinct source-scope partition.")
    mark(1971,"End of archive exclusion scope; Yearbook total has different Okinawa coverage. No splice into 1972 or any other edition.")
    return [dict(period=str(y),reason=" ".join(reasons[y])) for y in sorted(reasons)]


def make_plan(terms,bureau):
    from . import multisource as m
    require(f.digest(terms)==p.TERMS_SHA and f.digest(bureau)==p.BUREAU_TERMS_SHA,"Changed captured terms evidence")
    total=localized(
        ("Total population — early 2007 historical archive","総人口（2007年公表の長期時系列表・前期）",
         "总人口（2007年公布历史时序表前期）","총인구(2007년 공표 장기 시계열표 전기)"),
        ("Published both-sex all-age totals from December 2007 Table 1, 1920–1971. Reference October 1 except corrected survey November 1, 1945. Includes census and corrected benchmarks and estimates. Published precision thousands of persons. Geography and population methodology vary; not today's national boundaries or a spliced annual series.",
         "2007年12月公表の第1表から選んだ1920～1971年の総人口（全年齢・男女計）。各年10月1日現在、ただし1945年は11月1日現在の補正人口。国勢調査人口、補正人口、推計人口を含む。原表は千人単位。地域範囲・人口の定義が変わり、現在の全国範囲や各年当初公表版の連結系列とは異なる。",
         "选自2007年12月公布的第1表1920至1971年总人口（全年龄、男女合计），各年10月1日，1945年为11月1日修正人口。包括普查、修正与估计人口。原表千人精度；地域范围和人口定义变化，并非现今国界或逐年初版拼接。",
         "2007년 12월 공표 제1표의 1920~1971년 총인구(전 연령·남녀 합계). 매년 10월 1일, 1945년은 11월 1일 보정인구. 총조사·보정·추계 인구 포함. 원표 천 명 단위. 지역 범위와 인구 정의가 달라 현재 전국 범위나 연도별 최초 공표판을 연결한 시계열이 아님."))
    geo=localized(("Archive-reported scope partition","原表の対象範囲区分","原表范围分段","원표 범위 구분"),
        ("Archive-reported geography only, with Okinawa excluded in 1945–1971 per Table 1. The five codes partition dates at territory context changes documented by the Yearbook; these are assigned candidate identifiers, not precise polygon boundaries, not source columns, and not modern JP. No cross-partition comparability.",
         "原表の対象地域のみ。第1表の注記で1945～1971年は沖縄県を除く。統計年鑑が示す地域変更時期に基づく5区分は変換時の候補コードであり、厳密な境界や原表の項目、現在の全国コードではない。区分間の比較は認めない。",
         "仅原表报告范围，第1表注记1945至1971年不含冲绳县。依据年鉴所述地域变化时点分为五段，代码为转换时赋予，不是精确边界、原表栏目或现代全国代码；不允许跨段比较。",
         "원표 보고 범위만 해당. 제1표 주석상 1945~1971년 오키나와현 제외. 연감 지역 변화 시점에 따른 다섯 구분 코드는 변환 시 부여한 후보 식별자이며 정확한 경계나 원표 항목, 현대 전국 코드가 아님. 구분 간 비교 불가."))
    time_text=localized(("Original year / reference date","原表年次・基準日","原表年份及基准日","원표 연도·기준일"),
        ("Source A and B cells serialized as [exact era label, Gregorian year]. October 1 for each selected year except 1945 November 1, not dates of separate special surveys.",
         "原表A列の元号表記とB列の西暦を組で保存。基準日は各年10月1日、1945年のみ11月1日。別の人口調査の調査日ではない。",
         "原表A列年号及B列公历年份成对保留；每年10月1日，1945年11月1日，不是其他调查日期。",
         "원표 A열 연호 표기와 B열 서력 연도를 함께 보존. 매년 10월 1일, 1945년만 11월 1일. 별도 인구조사일 아님."))
    entry,_=p.entry_template()
    entry.update(dataset_id=DATASET,revision_note="Separate December 2007 Table 1 early archive, source-only partitions; no cross-edition joins.",**deepcopy(total))
    codes=[code for _,_,code in SCOPES]
    entry["geography"]=dict(system="nihonmetrics.jp.archive",version="estat-table1-1920-1971-v1",level="other",codes=codes)
    entry["row_grain"]=[DATASET+".period",DATASET+".geography"]
    # The contract inventories periods x explicitly supported series. Gaps
    # stand for nonapplicable scope partitions, not missing population cells.
    gaps=[dict(period=str(y),geography=code,reason="Not applicable: this scope partition does not cover the year.")
          for y in YEARS for code in codes if code!=scope_for(y)]
    coverage=dict(earliest="1920",latest="1971",gaps=gaps,breaks=breaks())
    entry["coverage"]=coverage
    entry["sources"]=[]
    for field in entry["fields"]:
        name=field["name"]
        field["id"]=DATASET+"."+name
        field["source_columns"]=[dict(source_id=SOURCE,original_field=COLUMNS[name],
            label_ja={"period":"年次（A列元号表記とB列西暦を組で保存）",
                      "geography":"対象範囲区分（変換で付与）",
                      "state":"観測状態（変換で付与）"}.get(name,p.SCOPE))]
        if name in {"period","geography","value"}:
            field.update(deepcopy({"period":time_text,"geography":geo,"value":total}[name]))
        else:
            for text in field["localized"].values():
                text["provenance"]["created_at"]="2027-01-02"
                text["provenance"]["author"]="NihonMetrics draft earlier archive mapping"
    ind=entry["indicators"][0]
    ind.update(id=INDICATOR,value_field=DATASET+".value",state_field=DATASET+".state",**deepcopy(total))
    ind["measure"].update(population_id="demographics.population.archive1920",
        population_definition_ja="原表の対象範囲における総人口（全年齢・男女計）。1945～1971年は沖縄県を除き、地域・人口定義の変更を含む。",
        methodology_id="demographics.method.estimates.archive1920",
        methodology_ja="2007年公表の第1表。注1国勢調査、注2補正国勢調査、注3補正人口調査、注4臨時国勢調査、補間補正人口を区別。年別範囲と基準日を保持。")
    series=[dict(geography=code) for code in codes]
    series_gaps=[dict(period=g["period"],series=dict(geography=g["geography"]),reason=g["reason"]) for g in gaps]
    inventory=dict(periods=[period(y) for y in YEARS],series=series,gaps=series_gaps)
    profile=dict(contract=o.VERSION,dataset_id=DATASET,semantic_version="1",semantic_sha256="pending",
        source_id=SOURCE,source_revision=EDITION.revision,snapshot_sha256=EDITION.sha256,columns=COLUMNS,
        periods={period_token(y,era_label(y)):period(y) for y in YEARS},geography={c:c for c in codes},
        dimensions={},series=series,measures={INDICATOR:dict(unit="person",denominator=None,original_unit=p.UNIT,original_denominator=None)},
        statuses={"observed":"observed"},missing_tokens={})
    mapping=dict(contract=m.CONTRACT,adapter=ADAPTER,coverage=deepcopy(coverage),series_gaps=deepcopy(series_gaps),
        interpretation=dict(meaning_sha256=s.digest(s.meaning(entry)),canonical_meaning=s.meaning(entry),
            population_scope_ja=ind["measure"]["population_definition_ja"],geography_ja=geo["definition_ja"],
            methodology_ja=(ind["measure"]["methodology_ja"]+" 参考：統計年鑑第76回表2-1B（PDF 10～11頁、原表との照合用、データ源ではない）。観察記録SHA-256: "+YB_SHA+"。 "+YB_URL),evidence_url=URL),
        units={INDICATOR:dict(source_unit="thousand_person",factor=1000)},profile=profile)
    scope=dict(publisher=p.PUBLISHER,table_id=SOURCE,source_url=URL,revision=EDITION.revision,released=EDITION.released,
        retrieved=EDITION.retrieved,snapshot_sha256=EDITION.sha256,terms_url=p.TERMS_URL,
        terms_revision="e-Stat GJSTU 2.0 (2016-01-29), factual data exception; Bureau PDL1.0 (2025-03-07)",
        terms_sha256=p.TERMS_SHA,license="e-Stat-GJSTU-2.0",
        citation=f"Statistics Bureau of Japan, Population Estimates, Table 1, e-Stat file {SOURCE}, catalog edition {EDITION.released}, {URL}, accessed 2026-12-31 JST.",
        transformation="Processed by NihonMetrics: selected only 52 numeric facts, 第1表!D11:D62, both-sex all-age total, 1920–1971. Multiplied published integer thousands by 1000 without adding precision; retained original year/era, markers and archive reference date and scope partitions. No workbook layout, other numeric columns, raw file, interpolation, comparability or government endorsement.",
        route="download",api_credit=None,coverage=m.scoped_coverage(mapping),gaps=o.canonical(mapping["coverage"]["gaps"]))
    entry["sources"]=[dict(id=SOURCE,table_label_ja=EDITION.table_label,rights_scope_sha256=s.digest(scope),
        **{k:scope[k] for k in ("publisher","table_id","source_url","revision","released","retrieved","snapshot_sha256")})]
    profile["semantic_sha256"]=s.digest(entry)
    semantic=dict(schema_version=s.MULTISOURCE_VERSION,binding_profile=s.MULTISOURCE_BINDING,entries=[entry],bindings=[])
    s.validate_multisource_registry(semantic)
    return entry,semantic,inventory,scope,mapping


def corroborate(payload,yearbook):
    """Independent rendering, same underlying official series; QA only."""
    records=yearbook["rows"]
    require(len(payload["rows"])==len(records)==52,"Yearbook inventory mismatch")
    differences=[]
    totals={}
    for y,raw,yr in zip(YEARS,payload["rows"],records):
        require(f.parse(raw[COLUMNS["period"]])==[era_label(y),y] and yr["year"]==y
            and type(yr["thousand_persons"]) is int and yr["marker"]==YB_MARKERS.get(y),"Yearbook row or marker drift")
        first=int(raw[p.SCOPE])
        second=yr["thousand_persons"]
        totals[y]=first
        if y in SCOPE_DIFFERENCES:
            require(second>first+1,"Expected scope discrepancy absent or reversed; investigate")
            differences.append(dict(year=y,archive_thousands=first,yearbook_thousands=second,
                reason="Different documented Okinawa scope; not a rounding error or measured Okinawa-only difference.",
                yearbook_marker=yr["marker"]))
        else:
            require(first==second,"Unexpected Yearbook total discrepancy")
    notes=yearbook["notes"]
    require(notes["census_scope_including_okinawa"]==list(SCOPE_DIFFERENCES[:-1])
            and notes["yearbook_default_excludes_okinawa_through"]==1970
            and notes["archive_excludes_okinawa_through"]==1971,"Changed corroborated scope notes")
    adj=notes["adjustments"]
    require([x["year"] for x in adj]==[1940,1945,1947],"Missing adjustment evidence")
    for x in adj:
        require(type(x["base_persons"]) is int and type(x["change_persons"]) is int
                and (x["base_persons"]+x["change_persons"]+500)//1000==totals[x["year"]],
                "Adjusted benchmark does not corroborate archive")
    require(adj[1]["reference_date"]=="1945-11-01","Wrong special reference date")
    require([x["year"] for x in notes["territory_notes"]]==[1952,1954,1968],"Missing territory note")
    require(notes["change_only_1944_base_excluding_okinawa"]!=1000*totals[1944],"Change-only baseline not distinguished")
    return dict(compared=52,identical=len(YEARS)-len(differences),scope_differences=differences,
                adjustments=adj,territory_notes=notes["territory_notes"],
                change_only_1944_base_excluding_okinawa=notes["change_only_1944_base_excluding_okinawa"],
                yearbook_contributed_rows=0)


def build(root,evidence_dir):
    from . import historical_publication,multisource as m,publication,rights
    root,evidence_dir=map(Path,(root,evidence_dir))
    terms=(root/"evidence/estat-en-terms.json").read_bytes()
    bureau=(root/"evidence/bureau-terms.json").read_bytes()
    entry,semantic,coverage,scope,mapping=make_plan(terms,bureau)
    receipts=f.parse((root/"review/sanitized-manifest.json").read_bytes())["receipts"]
    receipt=p.check_receipt(EDITION,next(r for r in receipts if r["id"]==SOURCE))
    blob=(root/"raw"/(SOURCE+".xlsx")).read_bytes()
    payload,locators,meta=decode_with_qa(blob)
    observation=(evidence_dir/"yearbook-observation.json").read_bytes()
    require(f.digest(observation)==YB_SHA,"Changed Yearbook corroboration evidence")
    diag=corroborate(payload,f.parse(observation))
    periods,series,expected=m.inventory(entry,coverage)
    rows=m.select_rows(entry,m.replay_source(entry,entry["sources"][0],scope,mapping,blob,periods,series,"1"),expected,{})
    require(len(rows)==52 and all(r["period_id"]==str(y) and r["reference_date"]==period(y)["reference"]
        and r["geography_code"]==scope_for(y) and r["integer_value"]==1000*int(raw[p.SCOPE])
        and r["source_locator"]==loc and r["state"]=="observed" and r["source_revision"]==EDITION.revision
        and f.parse(r["raw_json"])==raw for r,y,raw,loc in zip(rows,YEARS,payload["rows"],locators)),
        "Normalized original row, scope, reference or value parity failure")
    blobs={SOURCE+".xlsx":blob,"estat-en-terms.json":terms,"mapping.json":f.json_bytes(mapping)}
    artifacts={}
    for fmt,(form,compression) in f.FORMATS.items():
        name="staging."+fmt
        content=m.encode(rows,fmt)
        require(m.decode(content,fmt)==rows and m.encode(rows,fmt)==content,"Archive artifact parity failure")
        blobs[name]=content
        artifacts[fmt]=f.descriptor(name,content)|dict(rows=len(rows),format=form,compression=compression,schema=m.CONTRACT)
    manifest=dict(contract=m.CONTRACT,dataset_id=DATASET,version="1",classification="official_candidate",
        domain="demographics",previous_sha256=None,semantic_version="1",semantic_sha256=s.digest(entry),
        dependencies=m.DEPENDENCIES,publication_enabled=False,revision_note=entry["revision_note"],coverage=coverage,
        rights=dict(dataset_id=DATASET,version="1",sources={SOURCE:scope}),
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
            raise ValueError("Unexpected admission/profile; stop private preparation: "+name)
    require(denials["rights"]=="No exact audited source inventory"
        and denials["plan"]=="No trusted exact staging plan review"
        and denials["staging"]=="No exact audited source inventory"
        and denials["public_profile"]=="Unsupported geography, time or series profile"
        and denials["historical_profile"]=="Unsupported historical identity",
        "Unexpected denial reason; investigate")
    return registry,blobs,dict(purpose="PRIVATE draft; not admitted or public",records=len(rows),
        manifest_sha256=record["manifest_sha256"],semantic_sha256=s.digest(entry),rights_scope_sha256=s.digest(scope),
        mapping_sha256=s.digest(mapping),receipt=receipt,original_year_metadata=meta,methodology_breaks=breaks(),
        scope_partitions=[dict(first=lo,last=hi,code=code) for lo,hi,code in SCOPES],
        nonapplicable_scope_gaps=len(coverage["gaps"]),
        parity=dict(exact=sum(r["sex_parity_delta_thousand"]==0 for r in meta),
            within_one=sum(r["sex_parity_delta_thousand"]==1 for r in meta),sex_not_estimated=len(SEX_ABSENT)),
        corroboration=diag,evidence=dict(yearbook_sha256=YB_SHA,bureau_terms_sha256=p.BUREAU_TERMS_SHA),
        gate_denials=denials,proposed_artifacts=artifacts)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inspection_directory",type=Path)
    parser.add_argument("corroboration_directory",type=Path)
    parser.add_argument("private_output_directory",type=Path)
    args=parser.parse_args()
    reg,blobs,qa=build(args.inspection_directory,args.corroboration_directory)
    os.umask(0o077)
    out=args.private_output_directory
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    dest=out/"releases"/DATASET/"1"
    dest.mkdir(mode=0o700,parents=True)
    for name,blob in blobs.items():
        (dest/name).write_bytes(blob)
    (out/"registry.json").write_bytes(f.json_bytes(reg))
    (out/"review.json").write_bytes(f.json_bytes(qa))
    print("PRIVATE: 52 replayed rows; exact dates and source partitions; deterministic round trips; all admission/public profiles denied.")


if __name__=="__main__":
    main()
