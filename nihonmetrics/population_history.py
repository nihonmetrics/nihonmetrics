"""Private facts-only staging of the Bureau's single 2024 historical table.

The PDF adapter pin is an input identity, not data redistribution approval.
Diagnostic workbook bytes never contribute facts to the candidate.
"""
import argparse
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import os
import re

from openpyxl import load_workbook
from pypdf import PdfReader

from . import federation as f, observations as o, population_totals as p, semantic as s
from .rights import require

DATASET = "demographics.estimates.historical"
INDICATOR = DATASET + ".count"
SOURCE = "bureau-2024np-table2"
TABLE = "2024gaiyou.pdf#page=2/table=2"
URL = "https://www.stat.go.jp/data/jinsui/2024np/pdf/2024gaiyou.pdf#page=2"
CATALOG = "https://www.stat.go.jp/data/jinsui/2024np/index.html"
TERMS = "https://www.stat.go.jp/info/riyou.html"
SHA = "3031cd2d5347371865f2b816ecc1794244a699a90f8007bfe552c689b9014b5d"
SIZE = 742093
RELEASED = "2025-04-14"
RETRIEVED = "2027-01-01T01:58:00Z"
REVISION = "bureau-2024np-2025-04-14-table2"
ADAPTER = "bureau-pop-history-2024np-table2-v1"
YEARS = tuple(range(2000, 2025))
BENCHMARKS = (2000, 2005, 2010, 2015, 2020)
TITLE = "表２ 総人口の推移（2000年～2024年）"
COLUMN = "10月１日現在人口"
HEADER = ("(単位千人)人口増減(前年10月~当年9月)年次10月1日純増減自然動態社会動態1)2)3)"
          "現在人口増減数増減率(%)4)出生児数死亡者数自然増減入国者数出国者数社会増減日本人外国人")
COLUMNS = {"period": "年次", "geography": "全国", "value": COLUMN, "state": "adapter_cell_state"}
# Deliberately not a remote raw URL or public release location.
BASE = "https://private.invalid/bureau-2024np-table2-v1/"
UNIT = "千人"
NUMBER = r"(?:0|[1-9]\d{0,2}(?:,\d{3})*)"
# Ten other numeric columns must be present in their original layout but
# are neither interpreted nor included in the extracted facts.
OTHER = r"-?(?:0|[1-9]\d{0,2}(?:,\d{3})*)(?:\.\d+)?"
ROW = re.compile(r"\s*(20\d{2})(年)?\s+(" + NUMBER + r")\s+(?:(5\))\s+)?"
                 + OTHER + (r"\s+" + OTHER)*9 + r"\s*")


def parse_table2(layout):
    """Strict layout contract. Unit, column, marker, inventory and footnotes.

    Takes synthetic text in tests; production calls only after raw PDF pin.
    The exact original total is selected, never computed from other columns.
    """
    lines = [line for line in layout.splitlines() if line.strip()]
    require(lines and p.normalized_label(lines[0]) == p.normalized_label(TITLE),
            "Wrong historical table")
    start = next((i for i, line in enumerate(lines) if re.match(r"\s*2000年\s",line)), None)
    require(start is not None, "Historical row inventory missing")
    header = p.normalized_label("".join(lines[1:start]))
    require(header==HEADER,
            "Historical scope, column or unit drift")
    end = next((i for i in range(start,len(lines)) if re.match(r"\s*注1\)",lines[i])), None)
    require(end is not None and end-start == len(YEARS),
            "Missing, duplicate or extra historical rows")
    next_table = next((i for i in range(end,len(lines)) if re.match(r"\s*表[３3]\s",lines[i])),len(lines))
    notes = p.normalized_label("".join(lines[end:next_table]))
    require("2020年までの純増減には補間補正数を含む" in notes
            and "2)「人口動態統計」(厚生労働省)による" in notes
            and "3)「出入国管理統計」(出入国在留管理庁)による" in notes
            and "5)国勢調査人口" in notes, "Missing or changed historical footnotes")
    rows, locators = [], []
    for year,line in zip(YEARS,lines[start:end]):
        match=ROW.fullmatch(line)
        require(match and int(match[1])==year and bool(match[2])==(year==YEARS[0]),
                "Historical year/order/column drift")
        require(bool(match[4])==(year in BENCHMARKS), "Census benchmark marker drift")
        count=int(match[3].replace(",",""))
        require(count < 2**63//1000, "Scaled count overflow")
        rows.append({"年次":str(year),"全国":"全国",COLUMN:str(count),"adapter_cell_state":"observed"})
        locators.append(f"PDF page 2 / 表2 / {year} / {COLUMN}" + (" [5)]" if year in BENCHMARKS else ""))
    return rows,locators


def decode_source(blob):
    require(type(blob) is bytes and len(blob)==SIZE and f.digest(blob)==SHA,
            "Unpinned or changed official PDF")
    reader=PdfReader(BytesIO(blob),strict=True)
    require(not reader.is_encrypted and len(reader.pages)==15, "Unexpected PDF structure")
    rows,locators=parse_table2(reader.pages[1].extract_text(extraction_mode="layout"))
    return dict(synthetic=False,revision=REVISION,table_id=TABLE,
                measures={INDICATOR:dict(original_unit=UNIT,original_denominator=None)},rows=rows),locators


def _localized(labels, definitions):
    text=p.localized(labels,definitions)
    for tr in text["localized"].values():
        tr["provenance"]["created_at"]="2027-01-01"
        tr["provenance"]["author"]="NihonMetrics draft historical table mapping"
    return text


def make_plan(terms):
    """Only metadata; no approval, verified translations, or actual figures."""
    from . import multisource as m
    require(f.digest(terms)==p.BUREAU_TERMS_SHA,"Changed Bureau terms evidence")
    total=_localized(("Total population — 2024 historical table","総人口（2024年人口推計の時系列表）",
                      "总人口（2024年人口推计历史表）","총인구(2024년 인구추계 시계열 표)"),
        ("National total population, all ages and both sexes, October 1 annually, in the 2024 Population Estimates historical table published April 2025; includes census benchmarks and corrected intercensal estimates. Not a uniform original annual-edition series.",
         "2025年4月公表の2024年人口推計時系列表における各年10月1日現在の全国総人口（全年齢・男女計）。国勢調査人口と補間補正推計値を含む。各年当初公表版を連結した系列ではない。",
         "2025年4月发布的2024年人口推计历史表中各年10月1日全国总人口（全年龄、男女合计）。包括人口普查基准和普查间修正估计；并非逐年初次发布版本的拼接。",
         "2025년 4월 공표된 2024년 인구추계 시계열 표의 매년 10월 1일 현재 전국 총인구(전 연령·남녀 합계). 인구총조사 기준과 총조사 사이 보정 추계를 포함하며 각 연도 최초 공표판을 연결한 시계열이 아님."))
    # The published historical table distinguishes benchmarks. Conservative
    # breaks at each benchmark AND following estimate prevent automatic
    # comparisons across either transition or the 2020-base annual segment.
    breaks=[]
    for y in BENCHMARKS:
        breaks.extend((dict(period=str(y),reason="Table 2 note 5: Population Census benchmark, not an annual estimate."),
                       dict(period=str(y+1),reason="Transition from census benchmark to estimates; separate base/adjustment regime. No automatic comparison across boundary.")))
    coverage=dict(earliest=str(YEARS[0]),latest=str(YEARS[-1]),gaps=[],breaks=breaks)
    fields=[]
    old,_=p.entry_template()
    for field in old["fields"]:
        name=field["name"]
        field=deepcopy(field)
        field["id"]=DATASET+"."+name
        field["source_columns"]=[dict(source_id=SOURCE,original_field=COLUMNS[name],
             label_ja=COLUMNS[name] if name not in {"state","geography"} else
                 ("観測状態（変換で付与）" if name=="state" else "全国（表の対象範囲、変換で付与）"))]
        if name=="value":
            field.update(deepcopy(total))
        elif name=="geography":
            field.update(_localized(("National geography","全国","全国","전국"),
                ("National scope of this published table; JP is a candidate code assigned during transformation, not a PDF field.",
                 "公表表の全国範囲。JPは変換で付与する候補コードで、PDFの原字段ではない。",
                 "该公发表的全国范围；JP是转换时分配的候选代码，并非PDF原字段。",
                 "공표 표의 전국 범위. JP는 변환 시 부여하는 후보 코드이며 PDF 원래 필드가 아님.")))
        else:
            for tr in field["localized"].values():
                tr["provenance"]["created_at"]="2027-01-01"
                tr["provenance"]["author"]="NihonMetrics draft historical table mapping"
        fields.append(field)
    entry=dict(dataset_id=DATASET,domain="demographics",classification="official_candidate",
        semantic_version="1",previous_sha256=None,revision_note="Separate published historical table; not a replacement or continuation of four original annual editions.",
        **deepcopy(total),sources=[],geography=dict(system="nihonmetrics.jp",version="candidate-2000-2024-v1",
            level="national",codes=[p.GEO]),time=dict(calendar="gregorian",grain="annual",frequency="annual",period_basis="point"),
        coverage=coverage,row_grain=[DATASET+".period",DATASET+".geography"],fields=fields,
        missingness=dict(zero_is_missing=False,states=s.STATES.copy()),
        indicators=[dict(id=INDICATOR,value_field=DATASET+".value",state_field=DATASET+".state",
            measure=dict(kind="count",unit="person",population_id="demographics.population.total",
                population_definition_ja="全国の総人口、全年齢、男女計。",denominator=None,basis=None,
                methodology_id="demographics.method.estimates.historical",
                methodology_ja="2024年人口推計の表2に公表された総数。注5の国勢調査人口、2020年までの補間補正とその後の推計を区別する。"),
            **deepcopy(total))])
    inventory=dict(periods=[p.period(y) for y in YEARS],series=[dict(p.SERIES)],gaps=[])
    profile=dict(contract=o.VERSION,dataset_id=DATASET,semantic_version="1",semantic_sha256="pending",
        source_id=SOURCE,source_revision=REVISION,snapshot_sha256=SHA,columns=COLUMNS,
        periods={str(y):p.period(y) for y in YEARS},geography={"全国":p.GEO},dimensions={},
        series=[dict(p.SERIES)],measures={INDICATOR:dict(unit="person",denominator=None,original_unit=UNIT,original_denominator=None)},
        statuses={"observed":"observed"},missing_tokens={})
    mapping=dict(contract=m.CONTRACT,adapter=ADAPTER,coverage=deepcopy(coverage),series_gaps=[],
        interpretation=dict(meaning_sha256=s.digest(s.meaning(entry)),canonical_meaning=s.meaning(entry),
            population_scope_ja="総人口（全年齢・男女計）",geography_ja="全国（表の対象範囲。JPは変換で付与する候補識別子）。",
            methodology_ja="表2の10月1日現在人口のみ。注5の国勢調査人口と各年の人口推計、2020年までの補間補正を区別。別の年齢別原表、出生・死亡・出入国列を使用しない。",
            evidence_url=URL),units={INDICATOR:dict(source_unit="thousand_person",factor=1000)},profile=profile)
    scope=dict(publisher=p.PUBLISHER,table_id=TABLE,source_url=URL,revision=REVISION,released=RELEASED,retrieved=RETRIEVED,
        snapshot_sha256=SHA,terms_url=TERMS,terms_revision="Bureau PDL 1.0 (2025-03-07); factual numeric/simple-table exception",
        terms_sha256=p.BUREAU_TERMS_SHA,license="PDL-1.0",
        citation=f"Statistics Bureau of Japan, Population Estimates as of October 1, 2024, Summary, Table 2, p. 2, published {RELEASED}, {URL}, accessed 2027-01-01 JST.",
        transformation="Processed by NihonMetrics: selected only factual 10月１日現在人口 totals from Table 2; converted integer thousand persons to persons (precision 1000); preserved census markers and publication vintage. No other columns, PDF, graphics, third-party material, interpolation or added precision. Independent, no government endorsement.",
        route="download",api_credit=None,coverage=m.scoped_coverage(mapping),gaps=o.canonical([]))
    entry["sources"]=[dict(id=SOURCE,table_label_ja=TITLE,rights_scope_sha256=s.digest(scope),
        **{k:scope[k] for k in ("publisher","table_id","source_url","revision","released","retrieved","snapshot_sha256")})]
    profile["semantic_sha256"]=s.digest(entry)
    semantic=dict(schema_version=s.MULTISOURCE_VERSION,binding_profile=s.MULTISOURCE_BINDING,entries=[entry],bindings=[])
    s.validate_multisource_registry(semantic)
    return entry,semantic,inventory,scope,mapping


DIAGNOSTIC = {
    "000013168601": (17023,"1a11c146ef957b516d266965abdb0fb7a07ebec639d3d70b946d1db31d73252c"),
    "000013168604": (129981,"0282cf0edb64d449501072f3b733de4d0e2aea385a279b1c80226d2234b31192"),
}


def compare_diagnostics(root, totals):
    """Verify pinned local workbooks as private QA, never a contribution."""
    qa={}
    for ident,(size,sha) in DIAGNOSTIC.items():
        blob=(root/"raw"/(ident+".xlsx")).read_bytes()
        require(len(blob)==size and f.digest(blob)==sha,"Changed private diagnostic workbook")
        book=load_workbook(BytesIO(blob),data_only=False,keep_links=False)
        occurrences=[]
        try:
            if ident=="000013168601":
                layouts=(("2000年～2015年",2000,2015,"B","D"),("2015年～2020年",2015,2020,"A","C"))
                for name,first,last,ycol,vcol in layouts:
                    ws=book[name]
                    p.check_label(ws,"A5","(単位 千人)")
                    p.check_label(ws,vcol+"8","男女計")
                    for year in range(first,last+1):
                        i=11+year-first
                        require(ws[ycol+str(i)].value==year,"Diagnostic year drift")
                        cell=ws[vcol+str(i)]
                        occurrences.append((year,p.read_count(cell),f"{name}!{cell.coordinate}"))
            else:
                for name,first,last in (("総人口（2000年～2015年）",2000,2015),("総人口（2015年～2020年）",2015,2020)):
                    ws=book[name]
                    p.check_label(ws,"A4","(単位 千人)")
                    p.check_label(ws,"A13","総数")
                    for year in range(first,last+1):
                        col=3+3*(year-first)
                        require(re.findall(r"20\d{2}",p.normalized_label(ws.cell(7,col).value))==[str(year)],"Diagnostic year drift")
                        p.check_label(ws,ws.cell(9,col).coordinate,"男女計")
                        cell=ws.cell(13,col)
                        occurrences.append((year,p.read_count(cell),f"{name}!{cell.coordinate}"))
        finally:
            book.close()
        require(len(occurrences)==22 and {x[0] for x in occurrences}==set(range(2000,2021)),"Diagnostic coverage mismatch")
        differences=[dict(year=y,locator=loc,difference_thousand=v-totals[y]) for y,v,loc in occurrences if v!=totals[y]]
        qa[ident]=dict(sha256=sha,bytes=size,route="viewing-only; internal diagnostic, not a contribution",
                      compared_occurrences=len(occurrences),distinct_years=21,exact=len(occurrences)-len(differences),differences=differences)
    require(not qa["000013168601"]["differences"],"Corrected historical Table 1 parity mismatch")
    for e in p.EDITIONS[1:]:
        payload,loc,_=p.decode_source(e,(root/"raw"/(e.file_id+".xlsx")).read_bytes())
        require(int(payload["rows"][0][p.SCOPE])==totals[e.first],"Annual v1 parity mismatch")
        qa[e.file_id]=dict(sha256=e.sha256,bytes=e.size,year=e.first,locator=loc[0],exact=True,contribution=False)
    archive=p.EDITIONS[0]
    blob=(root/"raw"/(archive.file_id+".xlsx")).read_bytes()
    payload,loc,_=p.decode_source(archive,blob)
    require(int(payload["rows"][-1][p.SCOPE])==totals[2000],"2000 boundary parity mismatch")
    qa[archive.file_id]=dict(sha256=archive.sha256,bytes=archive.size,year=2000,locator=loc[-1],exact=True,contribution=False)
    return qa


def build(root, pdf):
    """Private deterministic candidate only, replayed before admission."""
    from . import multisource as m, publication, rights
    root=Path(root)
    terms=(root/"evidence/bureau-terms.json").read_bytes()
    entry,semantic,coverage,scope,mapping=make_plan(terms)
    blob=Path(pdf).read_bytes()
    payload,locators=decode_source(blob)
    totals={int(r["年次"]):int(r[COLUMN]) for r in payload["rows"]}
    qa=compare_diagnostics(root,totals)
    periods,series,expected=m.inventory(entry,coverage)
    rows=m.select_rows(entry,m.replay_source(entry,entry["sources"][0],scope,mapping,blob,periods,series,"1"),expected,{})
    require(len(rows)==25 and all(row["integer_value"]==1000*totals[int(row["period_id"])]
            and row["reference_date"]==row["period_id"]+"-10-01" and row["source_locator"]==locators[i]
            and row["state"]=="observed" and row["source_revision"]==REVISION for i,row in enumerate(rows)),
            "Historical normalized fact, vintage or locator mismatch")
    blobs={"2024gaiyou.pdf":blob,"bureau-terms.json":terms,"mapping.json":f.json_bytes(mapping)}
    artifacts={}
    for fmt,(form,compression) in f.FORMATS.items():
        name="staging."+fmt
        content=m.encode(rows,fmt)
        require(m.decode(content,fmt)==rows and m.encode(rows,fmt)==content,"Historical artifact parity failure")
        blobs[name]=content
        artifacts[fmt]=f.descriptor(name,content)|dict(rows=len(rows),format=form,compression=compression,schema=m.CONTRACT)
    manifest=dict(contract=m.CONTRACT,dataset_id=DATASET,version="1",classification="official_candidate",domain="demographics",
        previous_sha256=None,semantic_version="1",semantic_sha256=s.digest(entry),dependencies=m.DEPENDENCIES,publication_enabled=False,
        revision_note="Separate 2024 published historical vintage; census benchmarks and corrected estimates explicitly distinguished.",
        coverage=coverage,rights=dict(dataset_id=DATASET,version="1",sources={SOURCE:scope}),
        raw={SOURCE:dict(snapshot=f.descriptor("2024gaiyou.pdf",blob),terms=f.descriptor("bureau-terms.json",terms),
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
                       ("public_profile",lambda:publication.profile(entry,manifest))):
        try:
            check()
        except ValueError as error:
            denials[name]=str(error)
        else:
            raise ValueError("Unexpected approval/profile; stop private preparation: "+name)
    require(denials=={"rights":"No exact audited source inventory","plan":"No trusted exact staging plan review",
                     "staging":"No exact audited source inventory",
                     "public_profile":"Gaps, internal methodology changes or multiple series require a different profile"},
            "Unexpected gate result; investigate")
    return registry,blobs,dict(purpose="PRIVATE staging candidate; not admitted or public",
        source=dict(id=SOURCE,url=URL,catalog=CATALOG,sha256=SHA,bytes=SIZE,retrieved=RETRIEVED,edition=RELEASED),
        terms_evidence=dict(url=TERMS,sha256=p.BUREAU_TERMS_SHA,kind="earlier captured rendered terms text; not HTTP response bytes"),
        manifest_sha256=record["manifest_sha256"],semantic_sha256=s.digest(entry),rights_scope_sha256=s.digest(scope),
        mapping_sha256=s.digest(mapping),benchmark_years=list(BENCHMARKS),records=len(rows),diagnostic_qa=qa,gate_denials=denials,
        proposed_artifacts=artifacts,actual_scope="2000–2024 only; no joins, raw uploads, or public release")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inspection_directory",type=Path)
    parser.add_argument("official_pdf",type=Path)
    parser.add_argument("private_output_directory",type=Path)
    args=parser.parse_args()
    reg,blobs,qa=build(args.inspection_directory,args.official_pdf)
    out=args.private_output_directory
    os.umask(0o077)
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    dest=out/"releases"/DATASET/"1"
    dest.mkdir(mode=0o700,parents=True)
    for name,blob in blobs.items():
        (dest/name).write_bytes(blob)
    (out/"registry.json").write_bytes(f.json_bytes(reg))
    (out/"review.json").write_bytes(f.json_bytes(qa))
    print("PRIVATE: 25 replayed rows; two deterministic round trips; rights, plan, staging and public profile denied. No publication.")


if __name__=="__main__":
    main()
