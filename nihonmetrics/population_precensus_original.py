"""Exact original Yearbook 76 Table 2-1A private staging, NOT admission/publication.

The prior rendered-evidence checkpoint is retained unchanged and used only
for independent rendering QA. Only C13:C37 and C54:C76 contribute facts.
"""
import argparse
from copy import deepcopy
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import os
import re

from openpyxl import load_workbook

from . import federation as f, observations as o, population_totals as p, semantic as s
from .rights import require

DATASET = "demographics.estimates.precensus1872"
INDICATOR = DATASET + ".count"
SOURCE = "bureau-yearbook76-table2-1a"
REVISION = "yearbook76-2027-table2-1a"
ADAPTER = "bureau-yearbook76-precensus-1872-1919-xlsx-v1"
URL = "https://www.stat.go.jp/data/nenkan/76nenkan/zuhyou/y760201a00.xlsx"
CATALOG = "https://www.stat.go.jp/data/nenkan/76nenkan/02.html"
PDF = "https://www.stat.go.jp/data/nenkan/76nenkan/pdf/02.pdf"
ANNOUNCEMENT = "https://www.stat.go.jp/info/mail/pdf/20261120_no1918.pdf#page=1"
RELEASED = "2026-11-20"  # confirmed edition availability, not file modification date
RETRIEVED = "2027-01-02T02:31:00Z"  # normalized minute precision, see receipt
SHA = "efffb325dfd0507348834aae16a8599674a94d6cc545635dbbae964b97c8c1de"
SIZE = 26187
TERMS_URL = "https://www.stat.go.jp/info/riyou.html"
TERMS_SHA = "f59364fa0388bae5469e228a3541abdc4695dfe0753434e5c6ec9bd79bdb99bb"
RECEIPT_SHA = "7ff087cd0fdbca2fb6823378ecad54149b3422924caa0251f675a0ef9fe58dc3"
RENDERED_SHA = "c233469284cd17d4c9fc7aa9e8ddcc79bce15745cea6aeaea983aeab563ed06d"
FILE = "y760201a00.xlsx"
SHEET = "y0201a00"
BASE = "https://private.invalid/bureau-yearbook76-precensus-v1/"
GEO = "JP-PROPER-PRECENSUS"
YEARS = tuple(range(1872, 1920))
CAPTURE_YEARS = YEARS + (1920,)
UNIT = "千人"
TOTAL = "総数"
COLUMNS = dict(period="年次(A+B)", geography="adapter_scope", value=TOTAL, state="adapter_cell_state")
SERIES = dict(geography=GEO)
LABELS = {"A1":"2-1 人口の推移","A3":"A 明治5年～大正9年",
          "A42":"2-1 Trends in Total Population","A44":"A 1872 to 1920"}
for offset in (0,41):
    LABELS.update({f"{col}{n+offset}":text for col,n,text in
                   (("C",5,"人口"),("C",6,"Population"),("C",7,"(1,000)"),
                    ("A",8,"年次"),("B",8,"Year"),("C",8,"総数"),("D",8,"男"),("E",8,"女"),
                    ("C",9,"Total"),("D",9,"Male"),("E",9,"Female"),("F",5,"人口増減"))})
# Exact note/attribution strings are verified by hash rather than reproducing prose.
NOTE_SHA = {"A40":"12f45274e41c10089fd47abb5f56d807f8ac9e836c2d5cd9eaff34e831358725",
            "A41":"a3291bc13be9184a4f4db9bc3d6d2a2cd862e285a2c8a0861c55654798b02b43",
            "A81":"36cf8ae8a11b81eef5049ceceb91e9e63fc095557b63fcadb6e39d52b9de3387",
            "A82":"114f4bc05556a6d430b6d76ea349b74a28c97c8b43a2b5a775d282d97b0e4378"}


def era(year):
    require(type(year) is int and year in CAPTURE_YEARS, "Unsupported year")
    if year in (1872, 1897, 1913):
        return {1872:"明治5年",1897:"明治30年",1913:"大正2年"}[year]
    return year - (1867 if year <= 1912 else 1911)


def row_number(year):
    require(type(year) is int and year in CAPTURE_YEARS, "Unsupported year")
    return 13 + year - 1872 if year <= 1896 else 54 + year - 1897


def period(year):
    require(type(year) is int and year in CAPTURE_YEARS, "Unsupported year")
    result = p.period(year)
    result["reference"] = "1872-03-08" if year == 1872 else f"{year}-01-01"
    return result


def token(year, label):
    # Preserve native cell types (integer vs string) and Gregorian year.
    return o.canonical([label, year])


def breaks():
    return [
        dict(period="1872",reason="Lunar month-end reference converted to Gregorian March 8 according to Yearbook overview; distinct from modern total population."),
        dict(period="1873",reason="First January 1 solar-calendar reference; no comparison across calendar reform."),
        dict(period="1899",reason="Yearbook overview: transition from forward to backward reconstruction, agency-adjusted link; no automatic comparability."),
    ]


def extract(sheet):
    """Strict extraction of exact original cells; no formulas, no inferred totals."""
    require(sheet.title == SHEET and sheet.sheet_state == "visible"
            and sheet.max_row == 82 and sheet.max_column == 12, "Wrong worksheet or dimensions")
    for cell, label in LABELS.items():
        p.check_label(sheet,cell,label)
    for cell,digest in NOTE_SHA.items():
        v=sheet[cell].value
        require(type(v) is str and f.digest(v.encode("utf-8"))==digest, "Changed scope/calendar note or attribution at "+cell)
    rows, locators, qa = [], [], []
    for year in CAPTURE_YEARS:
        i = row_number(year)
        original = sheet[f"A{i}"].value
        require(type(original) is type(era(year)) and original == era(year)
                and type(sheet[f"B{i}"].value) is int and sheet[f"B{i}"].value == year,
                "Changed exact year/era or row order")
        values = [p.read_count(sheet[f"{c}{i}"]) for c in "CDE"]
        total, male, female = values
        require(all(v>0 for v in values) and total==male+female, "Invalid integer or adjacent-sex parity")
        record = dict(year=year,era_cell=f"A{i}",era_label=original,year_cell=f"B{i}",
                      total_cell=f"C{i}",male_cell=f"D{i}",female_cell=f"E{i}",
                      total_thousand=total,male_thousand=male,female_thousand=female,
                      reference_date=period(year)["reference"],contributes=year in YEARS,
                      methodology_segment="linked_forward_1872_1898" if year<1899 else "linked_backward_1899_1920")
        qa.append(record)
        if year in YEARS:
            rows.append({COLUMNS["period"]:token(year,original),COLUMNS["geography"]:GEO,
                         TOTAL:str(total),COLUMNS["state"]:"observed"})
            locators.append(f"{SHEET}!C{i}")
    require(len(rows)==48 and len(qa)==49, "Wrong selected/diagnostic inventory")
    return rows, locators, qa


def decode_with_qa(blob):
    require(type(blob) is bytes and len(blob)==SIZE and f.digest(blob)==SHA,
            "Unpinned or changed original XLSX")
    with ZipFile(BytesIO(blob)) as z:
        names=z.namelist()
        require(len(names)==len(set(names)) and not any(re.search(
            r"xl/(?:drawings|media|externalLinks|embeddings|vbaProject)",name,re.I) for name in names),
            "Unexpected embedded, linked or duplicate workbook content")
    # Only cell data from one exact sheet are interpreted; printer settings and
    # custom XML in the pinned file are never copied into normalized records.
    book=load_workbook(BytesIO(blob), data_only=False, keep_links=False)
    try:
        require(book.sheetnames==[SHEET],"Unexpected workbook sheets")
        rows,locators,qa=extract(book.active)
    finally:
        book.close()
    return dict(synthetic=False,revision=REVISION,table_id=SOURCE,
                measures={INDICATOR:dict(original_unit=UNIT,original_denominator=None)},rows=rows),locators,qa


def decode_source(blob):
    payload,locators,_=decode_with_qa(blob)
    return payload,locators


def localized(labels,definitions):
    value=p.localized(labels,definitions)
    for item in value["localized"].values():
        item["provenance"].update(author="NihonMetrics draft Yearbook 2-1A mapping",created_at="2027-01-02")
    return value


def make_plan(terms,receipt):
    from . import multisource as m
    require(f.digest(terms)==TERMS_SHA,"Changed scoped Bureau terms evidence")
    require(f.digest(receipt)==RECEIPT_SHA,"Changed acquisition receipt")
    total=localized(
        ("Pre-census Japanese-national population estimates","国勢調査以前の日本国籍人口推計","人口普查前日本国籍人口推计","인구총조사 이전 일본 국적 인구 추계"),
        ("Yearbook 76 Table 2-1A published estimates of Japanese nationals in historical Japan proper, both sexes, all ages, 1872–1919. Lunar January end in 1872 (Gregorian March 8), then January 1. Agency-linked forward and backward reconstructions; published precision 1,000 persons. Not modern all-person population.",
         "第76回日本統計年鑑表2-1Aに掲載された内地の日本国籍を有する者の推計人口（男女計・全年齢）、1872～1919年。1872年は太陰暦正月末日（太陽暦3月8日）、以後各年1月1日。内閣統計局による順向・遡及推計の接続補正を含む。原表は千人単位。現在の総人口とは異なる。",
         "第76次日本统计年鉴表2-1A所载1872至1919年历史日本内地的日本国籍人口估计（全年龄、男女合计）。1872年为阴历正月末（公历3月8日），其后每年1月1日。包含机构前向与回溯估计的衔接调整，精度千人；不同于现代总人口。",
         "제76회 일본 통계연감 표 2-1A의 1872~1919년 역사적 일본 내지 일본 국적 인구 추계(전 연령·남녀 합계). 1872년 음력 정월 말(양력 3월 8일), 이후 매년 1월 1일. 순방향·소급 추계의 기관 연결 보정 포함. 천 명 단위이며 현대 총인구와 다름."))
    geo=localized(("Historical Japan proper, source-reported scope","歴史的内地・原表の対象範囲","历史日本内地（原表范围）","역사적 일본 내지 원표 범위"),
        ("Assigned source-only scope code for historical Japan proper; no verified row-specific territorial crosswalk to modern JP. No geography or temporal equivalence implied.",
         "歴史的内地の原表範囲に付与した候補コード。現在の全国コードとの年別境界対応は未確認で、地理・時系列の比較可能性を意味しない。",
         "历史日本内地原表范围的候选代码，未验证各年与现代日本边界的对应关系，不表示可比性。",
         "역사적 일본 내지 원표 범위에 부여한 후보 코드. 현대 일본과 연도별 경계 대응 미확인, 비교 가능성을 뜻하지 않음."))
    time_text=localized(("Original year and converted reference date","原表年次・換算基準日","原表年份及换算基准日","원표 연도 및 환산 기준일"),
        ("Preserve native A-cell era label and B-cell year. 1872 lunar January end converted to Gregorian March 8 per agency overview; subsequent January 1 solar. Year ID is not a claim of identical annual intervals.",
         "A列の元号表記とB列の西暦を型も含め保存。1872年は太陰暦正月末日を解説に基づき太陽暦3月8日に換算、以後太陽暦1月1日。年IDは等間隔を意味しない。",
         "保留A列年号和B列年份及原始类型。1872年阴历正月末按说明换算公历3月8日，其后公历1月1日。年标识不表示同等间隔。",
         "A열 연호와 B열 서력 및 원래 자료형 보존. 1872년 음력 정월 말은 해설에 따라 양력 3월 8일로 환산, 이후 양력 1월 1일. 연도 ID가 동일 간격을 뜻하지 않음."))
    entry,_=p.entry_template()
    entry.update(dataset_id=DATASET,revision_note="Separate Yearbook 76 Table 2-1A original-file candidate. No joins or inferred comparability.",**deepcopy(total))
    entry["geography"]=dict(system="nihonmetrics.jp.archive",version="yearbook76-precensus-v1",level="other",codes=[GEO])
    entry["row_grain"]=[DATASET+".period",DATASET+".geography"]
    coverage=dict(earliest="1872",latest="1919",gaps=[],breaks=breaks())
    entry["coverage"]=coverage
    entry["sources"]=[]
    for field in entry["fields"]:
        name=field["name"]
        field["id"]=DATASET+"."+name
        field["source_columns"]=[dict(source_id=SOURCE,original_field=COLUMNS[name],
                    label_ja={"period":"年次（A列・B列）","geography":"原表範囲（変換で付与）",
                              "value":"人口・総数","state":"観測状態（変換で付与）"}[name])]
        if name in ("period","geography","value"):
            field.update(deepcopy({"period":time_text,"geography":geo,"value":total}[name]))
        else:
            for item in field["localized"].values():
                item["provenance"].update(author="NihonMetrics draft Yearbook 2-1A mapping",created_at="2027-01-02")
    ind=entry["indicators"][0]
    ind.update(id=INDICATOR,value_field=DATASET+".value",state_field=DATASET+".state",**deepcopy(total))
    ind["measure"].update(population_id="demographics.population.precensus1872",
        population_definition_ja="日本国籍を有するものの歴史的内地人口、男女計・全年齢。現代の総人口ではない。",
        methodology_id="demographics.method.estimates.precensus1872",
        methodology_ja="統計年鑑第76回解説及び表2-1A。1872～1898年は本籍人口から順向推計、1899年以後は1920年10月1日国勢調査から遡及推計。原典の比例配分による接続補正済み。1920年は寄与しない。")
    inventory=dict(periods=[period(y) for y in YEARS],series=[SERIES],gaps=[])
    profile=dict(contract=o.VERSION,dataset_id=DATASET,semantic_version="1",semantic_sha256="pending",
        source_id=SOURCE,source_revision=REVISION,snapshot_sha256=SHA,columns=COLUMNS,
        periods={token(y,era(y)):period(y) for y in YEARS},geography={GEO:GEO},dimensions={},
        series=[SERIES],measures={INDICATOR:dict(unit="person",denominator=None,original_unit=UNIT,original_denominator=None)},
        statuses={"observed":"observed"},missing_tokens={})
    mapping=dict(contract=m.CONTRACT,adapter=ADAPTER,coverage=deepcopy(coverage),series_gaps=[],
        interpretation=dict(meaning_sha256=s.digest(s.meaning(entry)),canonical_meaning=s.meaning(entry),
            population_scope_ja=ind["measure"]["population_definition_ja"],geography_ja=geo["definition_ja"],
            methodology_ja=ind["measure"]["methodology_ja"]+" 解説・照合: "+PDF+
                "、描画観察SHA-256: "+RENDERED_SHA+"。取得記録SHA-256: "+RECEIPT_SHA+"。",evidence_url=URL),
        units={INDICATOR:dict(source_unit="thousand_person",factor=1000)},profile=profile)
    scope=dict(publisher=p.PUBLISHER,table_id=SOURCE,source_url=URL,revision=REVISION,released=RELEASED,
        retrieved=RETRIEVED,snapshot_sha256=SHA,terms_url=TERMS_URL,
        terms_revision="Bureau PDL1.0 (2025-03-07), numerical facts/simple tables exception; scoped rendered evidence",
        terms_sha256=TERMS_SHA,license="PDL-1.0",
        citation=f"Statistics Bureau of Japan, Japan Statistical Yearbook 2027 (76th), Table 2-1A, {URL}, accessed 2027-01-02 JST. Edition publication announced 2026-11-20.",
        transformation="Processed by NihonMetrics: selected exactly 48 literal total cells y0201a00!C13:C37 and C54:C76, Japanese nationals in historical Japan proper, multiplied integral thousands by 1000 without increasing precision. Original era/year and reference date retained. 1920 and sex columns QA only; exclude workbook/layout/other statistics/custom XML/branding; no government endorsement or comparisons.",
        route="download",api_credit=None,coverage=m.scoped_coverage(mapping),gaps=o.canonical([]))
    entry["sources"]=[dict(id=SOURCE,table_label_ja="人口の推移 A 明治5年～大正9年",rights_scope_sha256=s.digest(scope),
        **{k:scope[k] for k in ("publisher","table_id","source_url","revision","released","retrieved","snapshot_sha256")})]
    profile["semantic_sha256"]=s.digest(entry)
    semantic=dict(schema_version=s.MULTISOURCE_VERSION,binding_profile=s.MULTISOURCE_BINDING,entries=[entry],bindings=[])
    s.validate_multisource_registry(semantic)
    return entry,semantic,inventory,scope,mapping


def corroborate(qa,blob):
    from . import population_precensus as checkpoint
    require(f.digest(blob)==RENDERED_SHA,"Changed rendered checkpoint")
    captured=checkpoint.validate_capture(f.parse(blob))
    require(len(qa)==len(captured)==49,"Rendered inventory mismatch")
    for a,b in zip(qa,captured):
        require(a["year"]==b["year"] and str(a["era_label"])==b["era_cell"]
                and all(a[k]==b[k] for k in ("total_thousand","male_thousand","female_thousand")),
                "Original versus rendered table discrepancy")
    return dict(compared=49,exact=49,rendered_contributed_rows=0,diagnostic_1920_contributed=False)


def build(original,terms,receipt,rendered):
    from . import historical_publication,multisource as m,publication,rights
    entry,semantic,coverage,scope,mapping=make_plan(terms,receipt)
    payload,locators,qa=decode_with_qa(original)
    diag=corroborate(qa,rendered)
    periods,series,expected=m.inventory(entry,coverage)
    rows=m.select_rows(entry,m.replay_source(entry,entry["sources"][0],scope,mapping,original,periods,series,"1"),expected,{})
    require(len(rows)==48 and all(r["period_id"]==str(y) and r["reference_date"]==period(y)["reference"]
        and r["geography_code"]==GEO and r["integer_value"]==1000*int(raw[TOTAL])
        and r["source_locator"]==loc and r["state"]=="observed" and r["source_revision"]==REVISION
        and f.parse(r["raw_json"])==raw for r,y,raw,loc in zip(rows,YEARS,payload["rows"],locators)),
        "Normalized original row/date/scope/value parity failure")
    blobs={FILE:original,"bureau-terms-recheck.json":terms,"mapping.json":f.json_bytes(mapping)}
    artifacts={}
    for fmt,(form,compression) in f.FORMATS.items():
        name="staging."+fmt
        content=m.encode(rows,fmt)
        require(m.decode(content,fmt)==rows and m.encode(rows,fmt)==content,"Pre-census artifact parity failure")
        blobs[name]=content
        artifacts[fmt]=f.descriptor(name,content)|dict(rows=len(rows),format=form,compression=compression,schema=m.CONTRACT)
    manifest=dict(contract=m.CONTRACT,dataset_id=DATASET,version="1",classification="official_candidate",
        domain="demographics",previous_sha256=None,semantic_version="1",semantic_sha256=s.digest(entry),
        dependencies=m.DEPENDENCIES,publication_enabled=False,revision_note=entry["revision_note"],coverage=coverage,
        rights=dict(dataset_id=DATASET,version="1",sources={SOURCE:scope}),
        raw={SOURCE:dict(snapshot=f.descriptor(FILE,original),terms=f.descriptor("bureau-terms-recheck.json",terms),
                         mapping=f.descriptor("mapping.json",blobs["mapping.json"]))},overlaps={},artifacts=artifacts)
    manifest_blob=f.json_bytes(manifest)
    record=dict(dataset_id=DATASET,version="1",base_uri=BASE,manifest_sha256=f.digest(manifest_blob),
        previous_sha256=None,semantic_version="1",semantic_sha256=s.digest(entry))
    registry=dict(contract=m.CONTRACT,semantic=semantic,releases=[record])
    m.check_registry(registry)
    blobs["manifest.json"]=manifest_blob
    denials,passed={},[]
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
            passed.append(name)
    # Staging is determined by the current production inventories, never by this builder.
    # The two older public profiles must continue to reject even the reviewed stage.
    require("public_profile" in denials and "historical_profile" in denials,
            "Unexpected generic or historical public admission")
    require("staging" not in passed or {"rights","plan"} <= set(passed),
            "Unexpected partial staging admission")
    return registry,blobs,dict(purpose="PRIVATE original-byte replay; no publication or comparison approval",records=len(rows),
        manifest_sha256=record["manifest_sha256"],semantic_sha256=s.digest(entry),rights_scope_sha256=s.digest(scope),
        mapping_sha256=s.digest(mapping),receipt=f.parse(receipt),receipt_sha256=RECEIPT_SHA,terms_sha256=TERMS_SHA,
        rendered_sha256=RENDERED_SHA,source_qa=qa,corroboration=diag,methodology_breaks=breaks(),
        sex_parity_exact=49,gate_denials=denials,gate_passes=passed,
        staging_admitted="staging" in passed,proposed_artifacts=artifacts)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("original_workbook","scoped_terms","acquisition_receipt","rendered_checkpoint","private_output"):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    reg,blobs,qa=build(*[getattr(args,name).read_bytes() for name in
                         ("original_workbook","scoped_terms","acquisition_receipt","rendered_checkpoint")])
    os.umask(0o077)
    out=args.private_output
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    dest=out/"releases"/DATASET/"1"
    dest.mkdir(mode=0o700,parents=True)
    for name,blob in blobs.items():
        (dest/name).write_bytes(blob)
    (out/"registry.json").write_bytes(f.json_bytes(reg))
    (out/"review.json").write_bytes(f.json_bytes(qa))
    print("PRIVATE: 48 original-byte replayed rows; 49 exact sex and rendering matches; "
          f"staging admitted={qa['staging_admitted']}; publication not approved.")


if __name__=="__main__":
    main()
