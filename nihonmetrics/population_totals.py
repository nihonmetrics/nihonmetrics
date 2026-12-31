"""Private, pre-admission Population Estimates total-only staging.

No acquisition, publication or review authority. Only five exact ordinary
Excel downloads from the controlled inspection are candidate input. Never
use a new edition merely because its sheet layout matches.
"""
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import argparse
import functools
import re
import unicodedata
from urllib.parse import parse_qs, urlsplit

from openpyxl import load_workbook

from . import federation as f, observations as o, semantic as s
from .rights import require

DATASET = "demographics.estimates.total"
INDICATOR = DATASET + ".count"
PUBLISHER = "Statistics Bureau, Ministry of Internal Affairs and Communications"
TERMS_URL = "https://www.e-stat.go.jp/en/terms-of-use"
TERMS_SHA = "1c2398fe2ca621e1354ea374fefd7120ffaa312ccf804f0d5d245023f430e337"
BUREAU_TERMS_SHA = "603a2e0e74acfffd0e0b7587f8179069be15e384af19386fb7e4d4b4c3fee83b"
CROSSCHECK_ID = "000000090264"
CROSSCHECK_SHA = "cc2d3c0c0ce7ec160b1b145442a070b613407bcc7e1ddbc25d1a94aae788f559"
GEO = "JP"  # NihonMetrics candidate code, not a workbook geography code.
SERIES = {"geography": GEO}
SCOPE = "総人口・男女計"
UNIT = "千人"
HOLD_REASON = "Not staged: 2000–2020 viewing-format archive needs exact route/scope review; no imputation."


@dataclass(frozen=True)
class Edition:
    file_id: str
    sha256: str
    size: int
    released: str
    retrieved: str
    first: int
    last: int

    @property
    def archive(self):
        return self.first != self.last

    @property
    def adapter(self):
        return "estat-pop-total-" + self.file_id + "-v1"

    @property
    def revision(self):
        # Catalog release date, NOT a guessed census base or agency revision number.
        return "estat-" + self.file_id + "-" + self.released

    @property
    def source_url(self):
        if self.file_id == "000032191042":
            return ("https://www.e-stat.go.jp/stat-search/files?page=1&layout=dataset&toukei=00200524"
                    "&tstat=000000090001&cycle=7&tclass1=000001011679&stat_infid=000032191042"
                    "&toukei_kind=6&tclass2val=0")
        return "https://www.e-stat.go.jp/stat-search/files?page=1&stat_infid=" + self.file_id

    @property
    def table_label(self):
        return ("男女別人口（各年10月1日現在）" if self.archive else
                "年齢（各歳）、男女別人口及び人口性比")

    @property
    def time_column(self):
        return "年次" if self.archive else "時点"

    @property
    def columns(self):
        return {"period":self.time_column, "geography":"全国", "value":SCOPE,
                "state":"adapter_cell_state"}

    def time_token(self, year):
        return str(year) if self.archive else f"{year}年10月1日現在"


# Only source IDs, dates, byte lengths and digests; no population values.
EDITIONS = (
    Edition("000000090261", "ae796bc30f543f883bae2420a1a0070db6352eb2914c056e988a773818132cc0",
            18283, "2007-12-18", "2026-12-30T23:03:33Z", 1972, 2000),
    Edition("000032191042", "e9c6b78e11e9977da04b488a9ff0bd779aee85fefcb66c288d5a6ecf2e9459d7",
            21534, "2022-04-15", "2026-12-30T23:05:24Z", 2021, 2021),
    Edition("000040045487", "a534c0468e3ea6f337c844fa6aa516ffaf355dc51e763a5b1c49f5aca48cda6c",
            20341, "2023-04-12", "2026-12-30T23:05:30Z", 2022, 2022),
    Edition("000040166025", "41ebfd9d982e9a3598fe476411fb54da8ded5c9a49cc540f866d9e10a71a42fe",
            20369, "2024-04-12", "2026-12-30T23:05:37Z", 2023, 2023),
    Edition("000040268910", "56b725e4c6c139bba15241a1654c2ebaf83728095be24d1b2cf45c367a1fa50e",
            20353, "2025-04-14", "2026-12-30T23:05:52Z", 2024, 2024),
)


def normalized_label(value):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(value)))


def check_label(sheet, cell, expected):
    require(normalized_label(sheet[cell].value) == normalized_label(expected),
            "Unexpected source label at " + cell)


def read_count(cell):
    # All five pinned target total cells (and parity cells) are published
    # integral thousands. 0 is observed. No guessing the meaning of blanks,
    # dash, suppression, formula, cached formula value or decimal/float.
    require(cell.data_type != "f" and type(cell.value) is int and cell.value >= 0,
            "Unsupported/missing population count at " + cell.coordinate)
    require(cell.value < 2**63 // 1000, "Scaled count overflow")
    return cell.value


def _record(sheet, cells, edition, year):
    both, male, female = (read_count(sheet[cell]) for cell in cells)
    # Independent rounding of published thousand-person aggregates can
    # differ. Never substitute male+female for the published both-sex count.
    difference = abs(both - male - female)
    require(difference <= 1, "Sex total parity outside one published thousand at " + cells[0])
    row = {edition.time_column:edition.time_token(year), "全国":"全国",
           SCOPE:str(both), "adapter_cell_state":"observed"}
    return row, f"{sheet.title}!{cells[0]}", difference


def extract_archive(sheet, edition):
    """Layout-only extraction; exact byte pin is enforced by decode_source."""
    require(edition.archive and sheet.title == "第1表", "Wrong archive sheet")
    check_label(sheet, "A5", "(単位 千人)")
    check_label(sheet, "D7", "総人口 Total population")
    for col, label in zip("DEF", ("男女計","男","女")):
        check_label(sheet, col+"8", label)
    require(edition.first == 1972 and edition.last == 2000, "Unsupported archive cohort")
    rows = []
    for year in range(edition.first,edition.last+1):
        i = year - 1920 + 11
        require(type(sheet[f"B{i}"].value) is int and sheet[f"B{i}"].value == year,
                "Archive year/row drift")
        # Census base rows marked explicitly; all other markers need review.
        require(sheet[f"C{i}"].value == ("1)" if year % 5 == 0 else None),
                "Archive census marker drift")
        rows.append(_record(sheet, tuple(f"{col}{i}" for col in "DEF"),edition,year))
    return rows


def extract_annual(sheet, edition):
    require(not edition.archive and sheet.title == "第１表", "Wrong annual sheet")
    for cell,label in {"I4":"人口推計","I5":"第１表","I6":"年齢 (各歳) 、男女別人口及び人口性比",
                       "H9":"時間軸コード","I9":"時点","J9":"年齢",
                       "J10":"総数"}.items():
        check_label(sheet,cell,label)
    for col,label in zip("KLM",("男女計","男","女")):
        check_label(sheet,col+"7","総人口")
        check_label(sheet,col+"8",label)
        check_label(sheet,col+"9",UNIT)
    # Codes are literal source metadata; not a claimed external geography code.
    require(sheet["A10"].value == "00100" and sheet["D10"].value == "01",
            "Annual all-age / classification code drift")
    year=edition.first
    require(type(sheet["H10"].value) is int and sheet["H10"].value == int(f"{year}001010"),
            "Annual time-axis code drift")
    require(sheet["I10"].value == edition.time_token(year), "Annual reference-date drift")
    return [_record(sheet, ("K10","L10","M10"),edition,year)]


def decode_source(edition, blob):
    """Return the v2 adapter envelope + source locators and private parity QA."""
    require(edition in EDITIONS and type(blob) is bytes and len(blob) == edition.size
            and f.digest(blob) == edition.sha256, "Unpinned or changed official workbook")
    with ZipFile(BytesIO(blob)) as zipfile:
        names = zipfile.namelist()
        require(len(names) == len(set(names)) and not any(re.search(
            r"xl/(?:drawings|media|externalLinks|embeddings|vbaProject)",name,re.I) for name in names),
            "Unexpected embedded, linked or duplicate workbook content")
    book = load_workbook(BytesIO(blob),data_only=False,keep_links=False)
    try:
        require(len(book.sheetnames) == 1, "Unexpected workbook sheets")
        sheet = book.active
        require(sheet.sheet_state == "visible", "Unexpected hidden sheet")
        rows = (extract_archive if edition.archive else extract_annual)(sheet,edition)
    finally:
        book.close()
    payload = dict(synthetic=False,revision=edition.revision,table_id=edition.file_id,
                   measures={INDICATOR:dict(original_unit=UNIT,original_denominator=None)},
                   rows=[row for row,_,_ in rows])
    qa = dict(total_cells=len(rows),sex_parity_exact=sum(delta==0 for _,_,delta in rows),
              sex_parity_within_one=sum(delta==1 for _,_,delta in rows))
    return payload,[loc for _,loc,_ in rows],qa


def compare_totals(primary, secondary):
    """Diagnostic only. Preserve every difference; never select a winner."""
    require(primary.keys() == secondary.keys() and primary,"Crosscheck year inventory mismatch")
    differences=[]
    for year in sorted(primary):
        first,first_loc=primary[year]
        second,second_loc=secondary[year]
        if first != second:
            differences.append(dict(period=year,primary_locator=first_loc,secondary_locator=second_loc,
                                    within_one_thousand=abs(first-second)<=1))
    return dict(compared=len(primary),identical=len(primary)-len(differences),
                differences=differences,
                resolution="unresolved; exclude diagnostic source from staged values; no revision selection")


def crosscheck_archive_table4(blob, primary):
    """Only literal all-age both-sex cells; no age series or output values.

    Table 4 is an independently published overlapping vintage. It has no
    embedded material in the pinned bytes. Its numeric differences do not
    authorize a reconciliation or a latest-wins substitution.
    """
    require(type(blob) is bytes and len(blob)==169278 and f.digest(blob)==CROSSCHECK_SHA,
            "Changed diagnostic Table 4 workbook")
    book=load_workbook(BytesIO(blob),data_only=False,keep_links=False)
    secondary={}
    try:
        for sheet_name,first,last in (("昭和47年～54年",1972,1979),("昭和55年～平成12年",1980,2000)):
            sheet=book[sheet_name]
            require(sheet.sheet_state=="visible","Unexpected hidden diagnostic worksheet")
            check_label(sheet,"A4","(単位 千人)")
            check_label(sheet,"A12","総数")
            for i,year in enumerate(range(first,last+1)):
                col=3+3*i
                header=normalized_label(sheet.cell(6,col).value)
                require(re.findall(r"(?:19|20)\d{2}",header)==[str(year)],
                        "Diagnostic year drift")
                check_label(sheet,sheet.cell(8,col).coordinate,"男女計")
                cell=sheet.cell(12,col)
                secondary[str(year)]=(read_count(cell),f"{sheet.title}!{cell.coordinate}")
    finally:
        book.close()
    return compare_totals(primary,secondary)


def replay_adapter(edition, blob):
    payload, locators, _ = decode_source(edition,blob)
    return payload,locators


def adapters():
    # Register decoders, not rights/plan reviews. The enclosing validator
    # still denies every unreviewed candidate before calling a decoder.
    return {e.adapter:functools.partial(replay_adapter,e) for e in EDITIONS}


def period(year):
    return dict(id=str(year),start=f"{year}-01-01",end=f"{year}-12-31",reference=f"{year}-10-01")


def localized(labels, definitions):
    ja = definitions[1]
    return dict(definition_ja=ja,localized={
        lang:dict(label=label,definition=definition,provenance=dict(method="machine",
                  author="NihonMetrics draft mapping",created_at="2026-12-31",
                  source_definition_sha256=s.digest(ja)),state="needs_review",
                  flags=["Candidate mapping; no human semantic or translation review"],review=None)
        for lang,label,definition in zip(("en","ja","zh","ko"),labels,definitions)})


TOTAL_TEXT = localized(("Total population (all ages, both sexes)","総人口（全年齢・男女計）",
                        "总人口（全年龄、男女合计）","총인구(전 연령·남녀 합계)"),
                       ("Published national total population, all ages and both sexes, on October 1, in the selected source editions.",
                        "選択された公表版における10月1日現在の全国の総人口（全年齢・男女計）。",
                        "所选发布版本中10月1日的全国总人口（全年龄、男女合计）。",
                        "선택한 공표판의 10월 1일 기준 전국 총인구(전 연령·남녀 합계)."))


def entry_template():
    from copy import deepcopy
    periods = [period(y) for y in range(1972,2025)]
    gaps = [dict(period=str(y),geography=GEO,reason=HOLD_REASON) for y in range(2001,2021)]
    # Census-based benchmark/source-method breaks are explicit. No join or
    # temporal-comparison approval is asserted by a common stable ID.
    breaks = [dict(period=str(y),reason="Archive marks this year as Population Census; retain benchmark vintage.")
              for y in range(1975,2001,5)]
    breaks.append(dict(period="2021",reason="Separate annual 2020-census-base edition after held archive gap."))
    texts = {
        "period": localized(("Reference period","基準年","基准年","기준 연도"),
                            ("Calendar year, October 1 reference date.","暦年・10月1日現在。","日历年，10月1日基准日。","역년, 10월 1일 기준.")),
        "geography": localized(("National geography","全国","全国","전국"),
                            ("National scope, candidate code; source catalog labels it national.",
                             "全国（候補コード、原典目録の全国区分）。","全国（候选代码，来源目录标为全国）。","전국(후보 코드, 출처 목록의 전국 구분).")),
        "value": TOTAL_TEXT,
        "state": localized(("Observation state","観測状態","观测状态","관측 상태"),
                            ("Observed numeric cell; other states require explicit source evidence.",
                             "数値セルを観測。他の状態には原典根拠が必要。","已观测数值；其他状态需要来源依据。","수치 셀 관측. 기타 상태는 출처 근거 필요.")),
    }
    fields = [dict(id=DATASET+"."+name,name=name,role=name,datatype=dtype,unit=unit,
                   source_columns=[dict(source_id=e.file_id,original_field=e.columns[name],
                                        label_ja=e.columns[name] if name!="state" else "観測状態（変換で付与）")
                                   for e in EDITIONS],**deepcopy(texts[name]))
              for name,dtype,unit in (("period","string","period"),("geography","string","code"),
                                     ("value","integer","person"),("state","string","code"))]
    entry = dict(dataset_id=DATASET,domain="demographics",classification="official_candidate",
                 semantic_version="1",previous_sha256=None,revision_note="Draft total-only staging, not admission.",
                 **deepcopy(TOTAL_TEXT),sources=[],geography=dict(system="nihonmetrics.jp",
                 version="candidate-post1972-v1",level="national",codes=[GEO]),
                 time=dict(calendar="gregorian",grain="annual",frequency="annual",period_basis="point"),
                 coverage=dict(earliest="1972",latest="2024",gaps=gaps,breaks=breaks),
                 row_grain=[DATASET+".period",DATASET+".geography"],fields=fields,
                 missingness=dict(zero_is_missing=False,states=s.STATES.copy()),
                 indicators=[dict(id=INDICATOR,value_field=DATASET+".value",state_field=DATASET+".state",
                     measure=dict(kind="count",unit="person",population_id="demographics.population.total",
                        population_definition_ja="全国の総人口、全年齢、男女計。",denominator=None,basis=None,
                        methodology_id="demographics.method.estimates.candidate",
                        methodology_ja="人口推計の公表総数。国勢調査基準と補間補正を含む。版と境界は別途記録。"),
                     **deepcopy(TOTAL_TEXT))])
    coverage = dict(periods=periods,series=[SERIES],gaps=[
        dict(period=g["period"],series=SERIES,reason=g["reason"]) for g in gaps])
    return entry,coverage


def make_plan(terms):
    """Exact metadata only, never an approval or publication registry."""
    from . import multisource as m
    require(f.digest(terms)==TERMS_SHA,"Changed e-Stat terms snapshot")
    entry, coverage = entry_template()
    scopes, mappings = {}, {}
    for e in EDITIONS:
        local_periods = range(e.first,e.last+1)
        profile = dict(contract=o.VERSION,dataset_id=DATASET,semantic_version="1",semantic_sha256="pending",
            source_id=e.file_id,source_revision=e.revision,snapshot_sha256=e.sha256,columns=e.columns,
            periods={e.time_token(y):period(y) for y in local_periods},geography={"全国":GEO},dimensions={},
            series=[SERIES],measures={INDICATOR:dict(unit="person",denominator=None,original_unit=UNIT,
                                                     original_denominator=None)},
            statuses={"observed":"observed"},missing_tokens={})
        mapping = dict(contract=m.CONTRACT,adapter=e.adapter,
            coverage=dict(earliest=str(e.first),latest=str(e.last),gaps=[],breaks=[
                b for b in entry["coverage"]["breaks"] if e.first<=int(b["period"])<=e.last]),
            series_gaps=[],interpretation=dict(meaning_sha256=s.digest(s.meaning(entry)),canonical_meaning=s.meaning(entry),
                population_scope_ja=SCOPE+"・全年齢",geography_ja="全国（1972年以降の候補範囲）",
                methodology_ja=("長期時系列表1、国勢調査・補間補正を含む。旧地域範囲を除外。" if e.archive else
                                "各年10月1日現在の表1、2020年国勢調査基準の公表版。"),
                evidence_url=e.source_url),units={INDICATOR:dict(source_unit="thousand_person",factor=1000)},profile=profile)
        scope = dict(publisher=PUBLISHER,table_id=e.file_id,source_url=e.source_url,revision=e.revision,
            released=e.released,retrieved=e.retrieved,snapshot_sha256=e.sha256,terms_url=TERMS_URL,
            terms_revision="e-Stat GJSTU 2.0 (2016-01-29), factual data exception; Bureau PDL1.0 (2025-03-07)",
            terms_sha256=TERMS_SHA,license="e-Stat-GJSTU-2.0",
            citation=f"Statistics Bureau of Japan, Population Estimates, Table 1, e-Stat file {e.file_id}, "
                     f"catalog edition {e.released}, {e.source_url}, accessed 2026-12-31 JST.",
            transformation="Processed by NihonMetrics: selected published all-age both-sex total; "
                           "converted published thousand persons to persons without changing source precision. "
                           "Independent project; no government endorsement.",
            route="download",api_credit=None,coverage=m.scoped_coverage(mapping),gaps=o.canonical([]))
        scopes[e.file_id]=scope
        mappings[e.file_id]=mapping
        entry["sources"].append(dict(id=e.file_id,table_label_ja=e.table_label,rights_scope_sha256=s.digest(scope),
            **{k:scope[k] for k in ("publisher","table_id","source_url","revision","released","retrieved","snapshot_sha256")}))
    for mapping in mappings.values():
        mapping["profile"]["semantic_sha256"]=s.digest(entry)
    semantic=dict(schema_version=s.MULTISOURCE_VERSION,binding_profile=s.MULTISOURCE_BINDING,entries=[entry],bindings=[])
    s.validate_multisource_registry(semantic)
    return entry,semantic,coverage,scopes,mappings


def check_receipt(edition, receipt):
    url=urlsplit(receipt["catalog"])
    require(url.scheme=="https" and url.netloc=="www.e-stat.go.jp" and url.path=="/stat-search/files"
            and parse_qs(url.query).get("stat_infid")==[edition.file_id], "Inspection receipt catalog mismatch")
    require(receipt["id"] == edition.file_id and receipt["sha256"] == edition.sha256
            and receipt["bytes"] == edition.size and receipt["local_path"] == "raw/"+edition.file_id+".xlsx"
            and receipt["href"] == "/stat-search/file-download?statInfId="+edition.file_id+"&fileKind=0"
            and re.fullmatch(re.escape(edition.retrieved[:-1])+r"(?:\.\d{3})?Z",receipt["completedAt"]),
            "Inspection receipt differs from pinned ordinary download")
    return {key:receipt[key] for key in ("id","href","completedAt","sha256","bytes","catalog")}


def build_checkpoint(root):
    """Privately replay original pinned candidate bytes. Return metadata only.

    This is explicitly not validate_release: that interface must reject the
    resulting metadata until independent rights and plan reviews are recorded.
    No output values or source assets leave this function.
    """
    from . import multisource as m
    root=Path(root)
    terms=(root/"evidence/estat-en-terms.json").read_bytes()
    require(f.digest((root/"evidence/bureau-terms.json").read_bytes())==BUREAU_TERMS_SHA,
            "Changed Bureau terms snapshot")
    receipt_data=s.load_json(root/"review/sanitized-manifest.json")
    receipts=s.index_unique(receipt_data["receipts"],"id","inspection receipt")
    selected_receipts=[check_receipt(e,receipts[e.file_id]) for e in EDITIONS]
    entry,semantic,coverage,scopes,mappings=make_plan(terms)
    periods,series,expected=m.inventory(entry,coverage)
    all_rows, qa, raw={}, {}, {}
    primary={}
    for e in EDITIONS:
        blob=(root/"raw"/(e.file_id+".xlsx")).read_bytes()
        payload,locators,qa[e.file_id]=decode_source(e,blob)
        if e.archive:
            primary={row[e.time_column]:(int(row[SCOPE]),loc)
                     for row,loc in zip(payload["rows"],locators)}
        source=next(x for x in entry["sources"] if x["id"]==e.file_id)
        mapping=mappings[e.file_id]
        all_rows[e.file_id]=m.replay_source(entry,source,scopes[e.file_id],mapping,blob,periods,series,"1")
        raw[e.file_id]=dict(snapshot=f.descriptor(e.file_id+".xlsx",blob),
            terms=f.descriptor("estat-en-terms.json",terms),
            mapping=f.descriptor(e.file_id+"-mapping.json",f.json_bytes(mapping)))
    # The independent age-table totals are diagnostic only. They must never
    # be substituted into the primary Table 1 facts.
    diagnostic=receipts[CROSSCHECK_ID]
    require(diagnostic["sha256"]==CROSSCHECK_SHA and diagnostic["bytes"]==169278
            and diagnostic["href"]=="/stat-search/file-download?statInfId="+CROSSCHECK_ID+"&fileKind=0",
            "Diagnostic receipt mismatch")
    overlap_qa=crosscheck_archive_table4((root/"raw"/(CROSSCHECK_ID+".xlsx")).read_bytes(),primary)
    rows=m.select_rows(entry,[r for batch in all_rows.values() for r in batch],expected,{})
    artifacts={}
    for fmt,(format_,compression) in f.FORMATS.items():
        blob=m.encode(rows,fmt)
        require(m.decode(blob,fmt)==rows and m.encode(rows,fmt)==blob,"Private encoding round-trip mismatch")
        artifacts[fmt]=f.descriptor("staging."+fmt,blob)|dict(rows=len(rows),format=format_,
                                                           compression=compression,schema=m.CONTRACT)
    manifest=dict(contract=m.CONTRACT,dataset_id=DATASET,version="1",classification="official_candidate",
        domain="demographics",previous_sha256=None,semantic_version="1",semantic_sha256=s.digest(entry),
        dependencies=m.DEPENDENCIES,publication_enabled=False,revision_note="Private partial candidate; no approved release.",
        coverage=coverage,rights=dict(dataset_id=DATASET,version="1",sources=scopes),raw=raw,overlaps={},artifacts=artifacts)
    # Verify the exact candidate is still denied. Never create dummy reviews
    # or call the full admission gate with injected authority.
    from . import rights
    try:
        rights.check_rights(manifest["rights"])
    except ValueError as error:
        admission_error=str(error)
        require(admission_error=="No exact audited source inventory",
                "Unexpected rights result; contact maintainers")
    else:
        raise ValueError("Unexpected rights approval; this tool is for pre-review only")
    try:
        m.plan_review({"dataset_id":DATASET,"version":"1",
                       "manifest_sha256":f.digest(f.json_bytes(manifest)),
                       "semantic_sha256":s.digest(entry)},manifest,entry)
    except ValueError as error:
        plan_error=str(error)
        require(plan_error in {"No trusted exact staging plan review",
                               "Changed or incomplete staging plan review"},
                "Unexpected plan review state")
    else:
        raise ValueError("Unexpected plan approval; use reviewed entry point")
    # Deliberately no registry / public location. Checkpoint only binds a draft
    # plan; no claims of a valid public release or admission.
    return dict(purpose="PRIVATE metadata-only candidate checkpoint; not admission",publication_enabled=False,
                rights_review="pending",semantic_review="pending",processedBy="NihonMetrics",
                source_precision="Published integer thousands of persons; scaling does not increase precision.",
                semantic=semantic,mappings=mappings,
                manifest=manifest,manifest_sha256=f.digest(f.json_bytes(manifest)),
                terms_evidence=dict(e_stat_sha256=TERMS_SHA,bureau_sha256=BUREAU_TERMS_SHA),
                source_receipts=selected_receipts,admission_denials=[admission_error,plan_error],
                source_qa=qa,crosscheck_table4=overlap_qa,
                diagnostic_source=dict(file_id=CROSSCHECK_ID,sha256=CROSSCHECK_SHA,
                    receipt={k:diagnostic[k] for k in ("id","href","completedAt","sha256","bytes","catalog")}),
                quality_admission="pending; unresolved archive comparison, no official joins or admission",
                staged_rows=len(rows),explicit_gap_years=[x["period"] for x in coverage["gaps"]])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inspection_directory",type=Path)
    parser.add_argument("metadata_checkpoint",type=Path)
    args=parser.parse_args()
    result=build_checkpoint(args.inspection_directory)
    # Exclusive creation, never overwrite evidence; no sensitive/raw bytes.
    with args.metadata_checkpoint.open("xb") as handle:
        handle.write(f.json_bytes(result))
    print(f"Private candidate replay: {result['staged_rows']} rows, "
          f"{len(result['explicit_gap_years'])} held years; both encodings verified. "
          "No published observations or review approval.")


if __name__=="__main__":
    main()
