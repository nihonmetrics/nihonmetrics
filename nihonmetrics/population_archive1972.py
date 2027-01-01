"""Private, exact 1972–1999 historical Table 1 staging; not admission/publication."""
import argparse
from copy import deepcopy
from pathlib import Path
from io import BytesIO
import os

from openpyxl import load_workbook

from . import federation as f, observations as o, population_totals as p, semantic as s
from .rights import require

EDITION = next(e for e in p.EDITIONS if e.file_id == "000000090261")  # Immutable ordinary file 000000090261, includes 2000 for QA.
SOURCE = EDITION.file_id
DATASET = "demographics.estimates.archive1972"
INDICATOR = DATASET + ".count"
ADAPTER = "estat-pop-archive-1972-1999-v1"
BASE = "https://private.invalid/estat-archive1972-v1/"
YEARS = tuple(range(1972, 2000))
BENCHMARKS = tuple(range(1975, 2000, 5))
URL = "https://www.e-stat.go.jp/en/stat-search/files?stat_infid=000000090261"
TITLE = "第１表 男女別人口 (各年10月1日現在) - 総人口（大正9年～平成12年）,日本人人口（昭和25年～平成12年）"
NOTES = {
    "A94": "* 補間補正人口である。",
    "A95": "* 昭和20年～46年は沖縄県を含まない。",
    "A96": "* 昭和16年～21年は男女別の推計は行っていない。",
    "A97": "注 1） 国勢調査による人口",
    "A100": "2) 昭和15年国勢調査結果を補正した人口",
    "A101": "3) 昭和20年人口調査結果を補正した人口（11月1日現在）",
    "A102": "4) 昭和22年臨時国勢調査による人口",
}
YEARBOOK = "https://www.stat.go.jp/data/nenkan/76nenkan/pdf/02.pdf"
YEARBOOK_SHA = "652217a8cf3c797fddeca4e14ab1fc1ba1ce770f05471e1f8885958a6518d97c"
CENSUS = "https://www.stat.go.jp/english/data/kokusei/2000/kihon1/00/01.html"
CENSUS_SHA = "fd8860fe407990be18ee08af6f8db135fd62581d0a691af0ace871c741b2c806"
HIST_MANIFEST_SHA = "e4574a805903e5a25989a135787528cf68d3a0c5abd1b3ff7cf246cd02d888fc"
HIST_FACTS_SHA = "681e2e1702f200517c6d30b13984a8ef1574fa6566ad6dbb4c20166046aba393"


def extract(sheet):
    """Strict layout checks on a test sheet or previously byte-pinned source."""
    p.check_label(sheet, "A1", TITLE)
    p.check_label(sheet, "I5", "(Thousand persons)")
    p.check_label(sheet, "D9", "Both sexes")
    for cell, note in NOTES.items():
        p.check_label(sheet, cell, note)
    # Existing helper verifies 29 sequential year cells, census marker and
    # integer total + sex parity. 2000 is only a diagnostic, never contributed.
    records = p.extract_archive(sheet, EDITION)
    require(len(records) == len(YEARS)+1, "Unexpected archive inventory")
    return records


def decode_with_qa(blob):
    # The old decoder verifies immutable bytes, no embedded content, one
    # visible sheet and row/column scope. Recheck notes and exact archive title.
    p.decode_source(EDITION, blob)
    book = load_workbook(BytesIO(blob), data_only=False, keep_links=False)
    try:
        records = extract(book.active)
    finally:
        book.close()
    selected = records[:-1]
    return (dict(synthetic=False, revision=EDITION.revision, table_id=SOURCE,
                 measures={INDICATOR:dict(original_unit=p.UNIT, original_denominator=None)},
                 rows=[r for r, _, _ in selected]),
            [loc + (" [1)]" if y in BENCHMARKS else "")
             for y, (_,loc,_) in zip(YEARS, selected)], records)


def decode_source(blob):
    payload, locators, _ = decode_with_qa(blob)
    return payload, locators


def localized(labels, definitions):
    out = p.localized(labels, definitions)
    for text in out["localized"].values():
        text["provenance"]["created_at"] = "2027-01-01"
        text["provenance"]["author"] = "NihonMetrics draft 1972–1999 archive mapping"
    return out


def make_plan(terms, bureau_terms):
    from . import multisource as m
    require(f.digest(terms)==p.TERMS_SHA and f.digest(bureau_terms)==p.BUREAU_TERMS_SHA,
            "Changed captured terms evidence")
    total = localized(
        ("Total population — 2007 historical archive", "総人口（2007年公表の長期時系列表）",
         "总人口（2007年公布的历史时序表）", "총인구(2007년 공표 장기 시계열표)"),
        ("National total population, all ages and both sexes, October 1 annually, 1972–1999, selected from Table 1 published in December 2007. Includes census benchmarks and intercensally adjusted estimates. Original precision: thousands of persons. Not a series of original annual releases.",
         "2007年12月公表の長期時系列表第1表から選んだ1972～1999年の各年10月1日現在の全国総人口（全年齢・男女計）。国勢調査人口と補間補正人口を含む。原表の精度は千人単位。各年の当初公表版を連結した系列ではない。",
         "选自2007年12月公布的历史时序表第1表，1972至1999年各年10月1日全国总人口（全年龄、男女合计），包括人口普查基准和普查间修正估计。原表精度为千人，并非逐年初次发布版本的拼接。",
         "2007년 12월 공표 장기 시계열표 제1표에서 선택한 1972~1999년 매년 10월 1일 현재 전국 총인구(전 연령·남녀 합계). 인구총조사 기준과 총조사 사이 보정 추계 포함. 원표 정밀도는 천 명 단위이며 각 연도 최초 공표판을 연결한 시계열이 아님."))
    geo = localized(("National geography", "全国", "全国", "전국"),
        ("National scope in the selected 1972–1999 archive; no Okinawa exclusion in these rows (the source note limits that exclusion to 1945–1971). JP is a candidate code assigned during transformation, not a workbook column.",
         "選択した1972～1999年の原表の対象範囲は全国。沖縄県を除くとの注記は1945～1971年に限られる。JPは変換時に付与した候補コードで、原表にある項目ではない。",
         "所选1972至1999年原表范围为全国；不含冲绳县的注记仅限1945至1971年。JP为转换时赋予的候选代码，并非原表栏目。",
         "선택한 1972~1999년 원표의 대상 범위는 전국. 오키나와현 제외 주석은 1945~1971년에 한정됨. JP는 변환 시 부여한 후보 코드이며 원표의 항목이 아님."))
    entry, _ = p.entry_template()
    entry.update(dataset_id=DATASET, revision_note="Distinct December 2007 archive slice; no cross-edition joins.",
                 **deepcopy(total))
    entry["geography"]["version"] = "candidate-1972-1999-v1"
    entry["row_grain"] = [DATASET+".period",DATASET+".geography"]
    breaks = [dict(period="1972",reason="Start of selected archive scope; source excludes Okinawa in 1945–1971. No comparison with preceding territory or separate editions.")]
    for y in BENCHMARKS:
        breaks += [dict(period=str(y),reason="Table 1 note 1: census population, not an intercensal estimate."),
                   dict(period=str(y+1),reason="Transition from census benchmark to the intercensally adjusted series; no automatic comparison across the boundary.")]
    coverage = dict(earliest="1972",latest="1999",gaps=[],breaks=breaks)
    entry["coverage"] = coverage
    entry["sources"] = []
    for field in entry["fields"]:
        name=field["name"]
        field["id"]=DATASET+"."+name
        field["source_columns"]=[dict(source_id=SOURCE,original_field=EDITION.columns[name],
            label_ja={"state":"観測状態（変換で付与）","geography":"全国（表の対象範囲、変換で付与）"}.get(name,EDITION.columns[name]))]
        if name=="value":
            field.update(deepcopy(total))
        elif name=="geography":
            field.update(deepcopy(geo))
        else:
            for text in field["localized"].values():
                text["provenance"]["created_at"]="2027-01-01"
                text["provenance"]["author"]="NihonMetrics draft 1972–1999 archive mapping"
    ind=entry["indicators"][0]
    ind.update(id=INDICATOR,value_field=DATASET+".value",state_field=DATASET+".state",**deepcopy(total))
    ind["measure"].update(methodology_id="demographics.method.estimates.archive1972",
        methodology_ja="2007年公表の長期時系列表第1表。国勢調査人口（注1）及び補間補正人口。1972～1999年のみ。")
    inventory=dict(periods=[p.period(y) for y in YEARS],series=[dict(p.SERIES)],gaps=[])
    profile=dict(contract=o.VERSION,dataset_id=DATASET,semantic_version="1",semantic_sha256="pending",
        source_id=SOURCE,source_revision=EDITION.revision,snapshot_sha256=EDITION.sha256,columns=EDITION.columns,
        periods={str(y):p.period(y) for y in YEARS},geography={"全国":p.GEO},dimensions={},series=[dict(p.SERIES)],
        measures={INDICATOR:dict(unit="person",denominator=None,original_unit=p.UNIT,original_denominator=None)},
        statuses={"observed":"observed"},missing_tokens={})
    mapping=dict(contract=m.CONTRACT,adapter=ADAPTER,coverage=deepcopy(coverage),series_gaps=[],
        interpretation=dict(meaning_sha256=s.digest(s.meaning(entry)),canonical_meaning=s.meaning(entry),
            population_scope_ja="総人口（全年齢・男女計）",geography_ja=geo["definition_ja"],
            methodology_ja=ind["measure"]["methodology_ja"],evidence_url=URL),
        units={INDICATOR:dict(source_unit="thousand_person",factor=1000)},profile=profile)
    scope=dict(publisher=p.PUBLISHER,table_id=SOURCE,source_url=URL,revision=EDITION.revision,
        released=EDITION.released,retrieved=EDITION.retrieved,snapshot_sha256=EDITION.sha256,
        terms_url=p.TERMS_URL,terms_revision="e-Stat GJSTU 2.0 (2016-01-29), factual data exception; Bureau PDL1.0 (2025-03-07)",
        terms_sha256=p.TERMS_SHA,license="e-Stat-GJSTU-2.0",
        citation=f"Statistics Bureau of Japan, Population Estimates, Table 1, e-Stat file {SOURCE}, catalog edition {EDITION.released}, {URL}, accessed 2026-12-31 JST.",
        transformation="Processed by NihonMetrics: selected only 28 numeric facts, 第1表!D63:D90, both-sex all-age total, 1972–1999; multiplied published integer thousands by 1000 without adding precision. Preserved census markers; no workbook layout, other columns, raw file, interpolation or government endorsement.",
        route="download",api_credit=None,coverage=m.scoped_coverage(mapping),gaps=o.canonical([]))
    entry["sources"]=[dict(id=SOURCE,table_label_ja=EDITION.table_label,rights_scope_sha256=s.digest(scope),
         **{k:scope[k] for k in ("publisher","table_id","source_url","revision","released","retrieved","snapshot_sha256")})]
    profile["semantic_sha256"]=s.digest(entry)
    semantic=dict(schema_version=s.MULTISOURCE_VERSION,binding_profile=s.MULTISOURCE_BINDING,entries=[entry],bindings=[])
    s.validate_multisource_registry(semantic)
    return entry,semantic,inventory,scope,mapping


def corroborate(records, yearbook_rows, census_persons, historical_row):
    """Diagnostics only; no contributed observations, no claim of an independent survey."""
    require(len(records)==29 and len(yearbook_rows)==29, "Corroboration inventory mismatch")
    for y,(r,_,_),yr in zip((*YEARS,2000),records,yearbook_rows):
        require(int(r["年次"])==y and yr["year"]==y and type(yr["thousand_persons"]) is int
                and yr["thousand_persons"]==int(r[p.SCOPE])
                and yr["census"] is (y in (*BENCHMARKS,2000)), "Yearbook total or marker mismatch")
    target=int(records[-1][0][p.SCOPE])
    require(type(census_persons) is int and census_persons>0 and (census_persons+500)//1000==target,
            "Census does not round to archive overlap")
    require(historical_row["period_id"]=="2000" and historical_row["reference_date"]=="2000-10-01"
            and historical_row["observation_type"]=="census_benchmark" and historical_row["precision_persons"]==1000
            and historical_row["value"]==target*1000, "Published 2000 overlap mismatch")
    return dict(yearbook_identical=29,census_rounding_difference_persons=target*1000-census_persons,
                archive_2000_loc=records[-1][1],historical_2000_match=True,overlap_contributed=False)


def build(root, evidence_dir, historic_release):
    from . import historical_publication, multisource as m, publication, rights
    root, evidence_dir, historic_release=map(Path,(root,evidence_dir,historic_release))
    terms=(root/"evidence/estat-en-terms.json").read_bytes()
    bureau=(root/"evidence/bureau-terms.json").read_bytes()
    entry,semantic,coverage,scope,mapping=make_plan(terms,bureau)
    receipts=f.parse((root/"review/sanitized-manifest.json").read_bytes())["receipts"]
    receipt=p.check_receipt(EDITION,next(r for r in receipts if r["id"]==SOURCE))
    blob=(root/"raw"/(SOURCE+".xlsx")).read_bytes()
    payload,locators,records=decode_with_qa(blob)
    primary={r["年次"]:(int(r[p.SCOPE]),loc) for r,loc,_ in records}
    table4=p.crosscheck_archive_table4((root/"raw"/(p.CROSSCHECK_ID+".xlsx")).read_bytes(),primary)
    yearbook=(evidence_dir/"yearbook-observation.json").read_bytes()
    census=(evidence_dir/"census-observation.json").read_bytes()
    hist=(historic_release/"facts.json").read_bytes()
    require(f.digest(yearbook)==YEARBOOK_SHA and f.digest(census)==CENSUS_SHA
            and f.digest(hist)==HIST_FACTS_SHA and f.digest((historic_release/"manifest.json").read_bytes())==HIST_MANIFEST_SHA,
            "Changed corroboration evidence")
    diag=corroborate(records,f.parse(yearbook)["rows"],f.parse(census)["persons"],f.parse(hist)[0])
    periods,series,expected=m.inventory(entry,coverage)
    rows=m.select_rows(entry,m.replay_source(entry,entry["sources"][0],scope,mapping,blob,periods,series,"1"),expected,{})
    require(len(rows)==len(YEARS) and all(row["period_id"]==str(y) and row["reference_date"]==f"{y}-10-01"
           and row["integer_value"]==1000*int(src[p.SCOPE]) and row["source_locator"]==loc
           and row["state"]=="observed" and row["source_revision"]==EDITION.revision
           for row,y,src,loc in zip(rows,YEARS,payload["rows"],locators)), "Normalized archive parity failure")
    blobs={SOURCE+".xlsx":blob,"estat-en-terms.json":terms,"mapping.json":f.json_bytes(mapping)}
    artifacts={}
    for fmt,(form,compression) in f.FORMATS.items():
        name="staging."+fmt
        content=m.encode(rows,fmt)
        require(m.decode(content,fmt)==rows and m.encode(rows,fmt)==content,"Archive artifact parity failure")
        blobs[name]=content
        artifacts[fmt]=f.descriptor(name,content)|dict(rows=len(rows),format=form,compression=compression,schema=m.CONTRACT)
    manifest=dict(contract=m.CONTRACT,dataset_id=DATASET,version="1",classification="official_candidate",domain="demographics",
        previous_sha256=None,semantic_version="1",semantic_sha256=s.digest(entry),dependencies=m.DEPENDENCIES,
        publication_enabled=False,revision_note=entry["revision_note"],coverage=coverage,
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
            raise ValueError("Unexpected approval/profile; stop private preparation: "+name)
    require(denials=={"rights":"No exact audited source inventory","plan":"No trusted exact staging plan review",
                     "staging":"No exact audited source inventory",
                     "public_profile":"Gaps, internal methodology changes or multiple series require a different profile",
                     "historical_profile":"Unsupported historical identity"},
            "Unexpected gate result; investigate")
    return registry,blobs,dict(purpose="PRIVATE draft; not admitted or public",records=len(rows),
        manifest_sha256=record["manifest_sha256"],semantic_sha256=s.digest(entry),
        rights_scope_sha256=s.digest(scope),mapping_sha256=s.digest(mapping),
        receipt=receipt,benchmark_years=list(BENCHMARKS),methodology_breaks=entry["coverage"]["breaks"],
        parity=dict(exact=sum(delta==0 for _,_,delta in records[:-1]),within_one=sum(delta==1 for _,_,delta in records[:-1])),
        diagnostic_table4=table4,corroboration=diag,
        evidence=dict(yearbook_sha256=YEARBOOK_SHA,census_sha256=CENSUS_SHA,bureau_terms_sha256=p.BUREAU_TERMS_SHA,
            historic_manifest_sha256=HIST_MANIFEST_SHA,historic_facts_sha256=HIST_FACTS_SHA),
        scope_timeline=[dict(years="1920–1971",state="held",reason="Row-specific territory/date/census survey scope; separate review."),
            dict(years="1972–1999",state="candidate",reason="All 28 numeric totals retained; no internal gaps."),
            dict(years="2000",state="diagnostic_only",reason="Rounded census overlap; excluded from new candidate."),
            dict(years="2000–2024",state="separate_published_edition",reason="April 2025 historical vintage; no splice."),
            dict(years="2025 onward",state="held",reason="New census base; ordinary route and source rights/edition pending.")],
        gate_denials=denials,proposed_artifacts=artifacts)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inspection_directory",type=Path)
    parser.add_argument("corroboration_directory",type=Path)
    parser.add_argument("prior_historical_release",type=Path)
    parser.add_argument("private_output_directory",type=Path)
    args=parser.parse_args()
    reg,blobs,qa=build(args.inspection_directory,args.corroboration_directory,args.prior_historical_release)
    os.umask(0o077)
    out=args.private_output_directory
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    dest=out/"releases"/DATASET/"1"
    dest.mkdir(mode=0o700,parents=True)
    for name,blob in blobs.items():
        (dest/name).write_bytes(blob)
    (out/"registry.json").write_bytes(f.json_bytes(reg))
    (out/"review.json").write_bytes(f.json_bytes(qa))
    print("PRIVATE: 28 replayed rows; 29 corroborations; deterministic round trips; rights, plan, staging and both public profiles denied.")


if __name__=="__main__":
    main()
