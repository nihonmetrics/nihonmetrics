"""Synthetic invented counts only, no actual source values or human reviews."""
from copy import deepcopy
from dataclasses import replace
from io import BytesIO
from unittest import TestCase, mock

from openpyxl import Workbook

from nihonmetrics import federation as f, multisource as m, population_totals as p
from nihonmetrics import population_censusbase2025 as a, publication, historical_publication, rights, semantic as s


def sheet():
    ws=Workbook().active
    ws.title="第１表"
    for c,v in {"O4":"第１表 年齢（各歳）、男女別人口","P4":a.DATE_TOKEN,
        "O5":"Table 1. Population by Age (Single Years) and Sex",
        "P5":"‐ Total population, Japanese population, Foreign population, October 1, 2025",
        "H8":"（単位 千人）","R8":"(Thousand persons)",
        "J11":"総人口 Total population","M11":"日本人人口 Japanese population","P11":"外国人人口 Foreign population",
        "H13":"年齢","H15":"Age","J14":"男女計","K14":"男","L14":"女","J16":"Both sexes","K16":"Male","L16":"Female",
        "H19":"総数","I19":"Total","H145":"注) "+a.NOTE,
        "P145":"Note) The 2025 Population Census (Result with Imputation; unknown age and nationality population is included",
        "P146":"after being further prorated to each age and nationality population.)",
        "A19":"00100","D19":"01","J19":17,"K19":8,"L19":8,
        "M19":9,"P19":6}.items():
        ws[c]=v
    return ws


def blob_for(ws):
    stream=BytesIO()
    ws.parent.save(stream)
    return stream.getvalue()


def evidence():
    return dict(census=dict(url=a.CENSUS_URL,release="2026-09-29",reference_date="2025-10-01",
        status="final",unit="person",persons=16550,male_persons=8250,female_persons=8300),
        catalog=dict(file_id=a.SOURCE,published_jst="2026-11-20 14:00",statistics_code="00200524",
            table_number=1,frequency="Yearly",survey_year=2025),
        format=dict(url=a.FORMAT_URL,receipt_route="fileKind=4"),
        availability=dict(latest_annual_year=2025,annual_index_url=a.INDEX_URL),
        excluded=[dict(reference_date="2025-10-01",unit="thousand_person",total=18),
                  dict(reference_date="2025-10-01",unit="thousand_person",total=19)])


def receipt():
    return dict(id=a.SOURCE,sha256=a.EDITION.sha256,bytes=a.EDITION.size,local_path="raw/"+a.SOURCE+".xlsx",
        catalog="https://www.e-stat.go.jp/stat-search/files?stat_infid="+a.SOURCE,href=a.DOWNLOAD,
        listedVariants=[dict(href=a.DOWNLOAD,text="EXCEL\n閲覧用")],completedAt="2026-12-30T23:05:56.417Z")


class CensusBase2025Tests(TestCase):
    def test_original_cell_and_precision(self):
        row,qa=a.extract(sheet())
        self.assertEqual(row,{a.COLUMNS["period"]:a.DATE_TOKEN,a.COLUMNS["geography"]:"全国",
                              p.SCOPE:"17",a.COLUMNS["state"]:"observed"})
        self.assertEqual(qa["total_cell"],"J19")
        self.assertEqual(qa["reference_date"],"2025-10-01")
        self.assertEqual(qa["sex_parity_delta_thousand"],1)
        self.assertEqual(qa["codes"],{"A19":"00100","D19":"01"})
        self.assertNotIn(a.EDITION,p.EDITIONS)
        ws=sheet()
        ws["J19"]=ws["K19"]=ws["L19"]=0
        self.assertEqual(a.extract(ws)[0][p.SCOPE],"0")

    def test_layout_drift_missing_and_wrong_dates(self):
        for addr,value in (("P4","2024年10月1日現在"),("P5","October 1, 2026"),("H8","人"),
            ("R8","Persons"),("J11","日本人人口 Japanese population"),("J14","男"),("J16","Male"),
            ("H19","0歳"),("I19","Unknown age"),("H145","2020年国勢調査"),("P146","No imputation"),
            ("A19","01000"),("D19",1),("J19",None),("J19","-"),("J19",True),
            ("J19",17.5),("J19","=K19+L19"),("J19",30),("K19",None)):
            with self.subTest(addr=addr,value=value):
                ws=sheet()
                ws[addr]=value
                with self.assertRaises(ValueError): a.extract(ws)
        for mutate in (lambda w:setattr(w,"title","Sheet1"),lambda w:setattr(w.protection,"sheet",True),
                        lambda w:setattr(w.row_dimensions[19],"hidden",True),lambda w:setattr(w.column_dimensions["J"],"hidden",True)):
            ws=sheet();mutate(ws)
            with self.assertRaises(ValueError): a.extract(ws)

    def test_exact_viewing_format_receipt_not_ordinary(self):
        r=receipt()
        self.assertEqual(a.check_receipt(r)["href"],a.DOWNLOAD)
        for key,value in (("href",a.DOWNLOAD.replace("fileKind=4","fileKind=0")),("listedVariants",[]),
                          ("sha256","0"*64),("catalog","https://www.e-stat.go.jp/stat-search/files?stat_infid=other"),
                          ("completedAt","2027-01-02T00:00:00Z"),("bytes",a.EDITION.size+1)):
            with self.subTest(key=key):
                with self.assertRaises(ValueError): a.check_receipt(dict(r,**{key:value}))

    def test_final_census_rounding_and_excluded_editions(self):
        raw,qa=a.extract(sheet())
        ev=evidence()
        diag=a.corroborate(dict(rows=[raw]),qa,ev)
        self.assertEqual(diag["rounding_difference_persons"],450)
        self.assertEqual(diag["census_rows_contributed"],0)
        for mutate in (
            lambda v:v["census"].update(status="preliminary"),
            lambda v:v["census"].update(reference_date="2025-09-01"),
            lambda v:v["census"].update(unit="thousand_person"),
            lambda v:v["census"].update(persons=16499,male_persons=8199),
            lambda v:v["census"].update(persons=16551),
            lambda v:v["catalog"].update(published_jst="2025-11-20 14:00"),
            lambda v:v["catalog"].update(frequency="Monthly"),
            lambda v:v["format"].update(receipt_route="fileKind=0"),
            lambda v:v["availability"].update(latest_annual_year=2026),
            lambda v:v["excluded"][0].update(total=17)):
            bad=deepcopy(ev);mutate(bad)
            with self.assertRaises(ValueError): a.corroborate(dict(rows=[raw]),qa,bad)

    def test_bound_replay_and_strict_gates(self):
        blob=blob_for(sheet())
        edition=replace(a.EDITION,size=len(blob),sha256=f.digest(blob))
        terms,bureau=b"synthetic terms",b"synthetic bureau"
        with mock.patch.object(a,"EDITION",edition),mock.patch.object(p,"TERMS_SHA",f.digest(terms)),mock.patch.object(p,"BUREAU_TERMS_SHA",f.digest(bureau)):
            entry,semantic,coverage,scope,mapping=a.make_plan(terms,bureau)
            self.assertEqual(coverage["periods"],[p.period(2025)])
            self.assertEqual(semantic["bindings"],[])
            self.assertIn("fileKind=4",scope["transformation"])
            self.assertEqual(entry["geography"]["version"],"candidate-2025-census-base-v1")
            self.assertEqual(entry["coverage"]["breaks"][0]["period"],"2025")
            self.assertEqual(entry["sources"][0]["rights_scope_sha256"],s.digest(scope))
            self.assertTrue(all(v["state"]=="needs_review" and v["review"] is None
                for item in (entry,*entry["indicators"],*entry["fields"]) for v in item["localized"].values()))
            periods,series,expected=m.inventory(entry,coverage)
            def replay(mp): return m.replay_source(entry,entry["sources"][0],scope,mp,blob,periods,series,"1")
            rows=m.select_rows(entry,replay(mapping),expected,{})
            self.assertEqual(len(rows),1)
            row=rows[0]
            self.assertEqual((row["integer_value"],row["reference_date"],row["source_locator"]),(17000,"2025-10-01",a.LOCATOR))
            self.assertEqual(f.parse(row["raw_json"])[a.COLUMNS["period"]],a.DATE_TOKEN)
            for fmt in f.FORMATS:
                encoded=m.encode(rows,fmt)
                self.assertEqual(m.decode(encoded,fmt),rows)
                self.assertEqual(m.encode(rows,fmt),encoded)
            with self.assertRaises(ValueError): m.select_rows(entry,[],expected,{})
            with self.assertRaises(ValueError): m.select_rows(entry,rows*2,expected,{})
            for mutate in (
                lambda v:v["profile"].update(source_revision="old-monthly"),
                lambda v:v["profile"]["periods"][a.DATE_TOKEN].update(reference="2025-09-01"),
                lambda v:v["units"][a.INDICATOR].update(factor=1),
                lambda v:v["profile"]["geography"].update({"全国":"unknown"})):
                bad=deepcopy(mapping);mutate(bad)
                with self.assertRaises(ValueError): replay(bad)
            with self.assertRaisesRegex(ValueError,"Unpinned"):
                a.decode_source(blob+b"wrong")
            with self.assertRaisesRegex(ValueError,"Changed"):
                a.make_plan(terms,b"wrong")
            with self.assertRaisesRegex(ValueError,"differs from audited scope"):
                rights.check_rights(dict(dataset_id=a.DATASET,version="1",sources={a.SOURCE:scope}))
            with self.assertRaisesRegex(ValueError,"Changed or incomplete staging plan review"):
                m.plan_review(dict(dataset_id=a.DATASET,version="1",manifest_sha256="0"*64,semantic_sha256=s.digest(entry)),{},entry)
            with self.assertRaisesRegex(ValueError,"requires its own public profile"):
                publication.profile(entry,dict(coverage=coverage,version="1",previous_sha256=None,overlaps={}))
            with self.assertRaisesRegex(ValueError,"Unsupported historical identity"):
                historical_publication.profile(entry,dict(version="1"),mapping)
