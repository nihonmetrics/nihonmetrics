"""Invented XLSX cell values only; no government observations, reviews or raw files."""
import unittest
from openpyxl import Workbook

from nihonmetrics import multisource as m, population_totals as p, rights, semantic as s


def archival_fixture():
    sheet=Workbook().active
    sheet.title="第1表"
    for cell,value in {"A5":"(単位 千人)","D7":"総人口 Total population",
                       "D8":"男女計","E8":"男","F8":"女"}.items():
        sheet[cell]=value
    for year in range(1972,2001):
        i=year-1920+11
        sheet[f"B{i}"]=year
        if year%5==0:
            sheet[f"C{i}"]="1)"
        # Arbitrary fictional tiny values, not Japanese population data.
        sheet[f"D{i}"]=17
        sheet[f"E{i}"]=8
        sheet[f"F{i}"]=9
    return sheet


def annual_fixture():
    sheet=Workbook().active
    sheet.title="第１表"
    for cell,value in {"I4":"人口推計","I5":"第１表","I6":"年齢 (各歳) 、男女別人口及び人口性比",
                       "H9":"時間軸コード","I9":"時点","J9":"年齢","J10":"総数",
                       "A10":"00100","D10":"01","H10":2021001010,"I10":"2021年10月1日現在"}.items():
        sheet[cell]=value
    for col,label in zip("KLM",("男女計","男","女")):
        sheet[col+"7"]="総人口"
        sheet[col+"8"]=label
        sheet[col+"9"]="千人"
    sheet["K10"]=25
    sheet["L10"]=12
    sheet["M10"]=13
    return sheet


class PopulationTotalAdapterTests(unittest.TestCase):
    def setUp(self):
        self.old=p.EDITIONS[0]
        self.annual=p.EDITIONS[1]

    def test_archival_layout_selects_only_target_cohort_and_cell(self):
        rows=p.extract_archive(archival_fixture(),self.old)
        self.assertEqual(len(rows),29)
        row,location,delta=rows[0]
        self.assertEqual(row,{"年次":"1972","全国":"全国",p.SCOPE:"17","adapter_cell_state":"observed"})
        self.assertEqual((location,delta),("第1表!D63",0))
        self.assertEqual(rows[-1][1],"第1表!D91")
        self.assertEqual(m.exact_value(row[p.SCOPE],"integer",{"source_unit":"thousand_person","factor":1000},"person"),17000)

    def test_annual_selects_published_total_not_other_columns(self):
        sheet=annual_fixture()
        sheet["N10"]=123  # invented ratio, excluded
        sheet["O10"]=99  # invented different population, excluded
        row,location,delta=p.extract_annual(sheet,self.annual)[0]
        self.assertEqual(row[p.SCOPE],"25")
        self.assertEqual(row["時点"],"2021年10月1日現在")
        self.assertEqual((location,delta),("第１表!K10",0))

    def test_zero_observed_not_missing(self):
        sheet=annual_fixture()
        for col in "KLM":
            sheet[col+"10"]=0
        self.assertEqual(p.extract_annual(sheet,self.annual)[0][0][p.SCOPE],"0")

    def test_missing_unknown_formula_and_noninteger_fail_closed(self):
        for value in (None,"-","…","X","=1+1","25",True,1.5,-1):
            with self.subTest(value=value):
                sheet=annual_fixture()
                sheet["K10"]=value
                with self.assertRaisesRegex(ValueError,"Unsupported/missing"):
                    p.extract_annual(sheet,self.annual)

    def test_arbitrary_new_source_cannot_use_pinned_adapter(self):
        with self.assertRaisesRegex(ValueError,"Unpinned"):
            p.decode_source(self.old,bytes(self.old.size))
        with self.assertRaisesRegex(ValueError,"Changed diagnostic"):
            p.crosscheck_archive_table4(b"fictional",{})

    def test_archive_year_or_census_marker_changes_rejected(self):
        for cell,value in (("B63",1973),("B91",None),("C66",None),("C63","2)")):
            with self.subTest(cell=cell):
                sheet=archival_fixture()
                sheet[cell]=value
                with self.assertRaises(ValueError):
                    p.extract_archive(sheet,self.old)

    def test_unit_scope_grain_and_codes_rejected(self):
        for cell,value in (("K7","日本人人口"),("K8","男"),("K9","人"),("J10","1歳"),
                           ("A10","00101"),("D10","02"),("H10",2021001001),
                           ("I10","2021年1月1日現在"),("I4","国勢調査")):
            with self.subTest(cell=cell):
                sheet=annual_fixture()
                sheet[cell]=value
                with self.assertRaises(ValueError):
                    p.extract_annual(sheet,self.annual)

    def test_wrong_sheet_or_edition_rejected(self):
        sheet=annual_fixture()
        sheet.title="other"
        with self.assertRaises(ValueError):
            p.extract_annual(sheet,self.annual)
        with self.assertRaises(ValueError):
            p.extract_annual(annual_fixture(),p.EDITIONS[2])

    def test_parity_preserves_published_total_and_rejects_large_difference(self):
        sheet=annual_fixture()
        sheet["M10"]=12
        self.assertEqual(p.extract_annual(sheet,self.annual)[0][0][p.SCOPE],"25")
        self.assertEqual(p.extract_annual(sheet,self.annual)[0][2],1)
        sheet["M10"]=10
        with self.assertRaisesRegex(ValueError,"parity"):
            p.extract_annual(sheet,self.annual)

    def test_overlap_diagnostic_never_resolves(self):
        one={"1972":(17,"mock!A1"),"1973":(25,"mock!A2")}
        two={"1972":(17,"mock!B1"),"1973":(28,"mock!B2")}
        result=p.compare_totals(one,two)
        self.assertEqual(result["identical"],1)
        self.assertEqual(result["differences"],[dict(period="1973",primary_locator="mock!A2",
                                                     secondary_locator="mock!B2",within_one_thousand=False)])
        self.assertIn("unresolved",result["resolution"])
        with self.assertRaisesRegex(ValueError,"inventory"):
            p.compare_totals(one,{"1972":two["1972"]})

    def test_receipt_rejects_changed_format_or_hash(self):
        e=self.old
        record=dict(id=e.file_id,href="/stat-search/file-download?statInfId="+e.file_id+"&fileKind=0",
                    completedAt=e.retrieved,sha256=e.sha256,bytes=e.size,local_path="raw/"+e.file_id+".xlsx",
                    catalog=e.source_url)
        p.check_receipt(e,record)
        for key,value in (("href",record["href"][:-1]+"4"),("sha256","0"*64),("completedAt","2020-01-01T00:00:00Z"),
                          ("local_path","other.xlsx"),("bytes",0),("catalog","https://example.invalid/fictional")):
            with self.subTest(key=key):
                with self.assertRaisesRegex(ValueError,"receipt"):
                    p.check_receipt(e,record|{key:value})

    def test_metadata_gap_inventory_and_review_flags(self):
        entry,coverage=p.entry_template()
        _,_,expected=m.inventory(entry,coverage)
        self.assertEqual(len(expected),33)
        self.assertEqual([g["period"] for g in coverage["gaps"]],[str(y) for y in range(2001,2021)])
        self.assertEqual(entry["classification"],"official_candidate")
        for item in [entry,*entry["fields"],*entry["indicators"]]:
            for loc in item["localized"].values():
                self.assertEqual(loc["state"],"needs_review")
                self.assertIsNone(loc["review"])

    def test_changed_terms_denied_and_wider_candidate_not_admitted(self):
        with self.assertRaisesRegex(ValueError,"terms snapshot"):
            p.make_plan(b"fictional terms")
        self.assertEqual({(ds,v,lang) for ds,v,_,lang in s.TRANSLATION_REVIEWS if ds == p.DATASET},
                         {(p.DATASET,"1","en"),(p.DATASET,"1","ja")})
        self.assertEqual(set(m.OFFICIAL_ADAPTERS),{e.adapter for e in p.EDITIONS} | {"bureau-pop-history-2024np-table2-v1",
            "bureau-pop-history-2024np-table2-v1-ja-corrected","estat-pop-archive-1972-1999-v1","estat-pop-archive-1920-1971-v1",
            "estat-pop-2025-census-base-table1-v1","bureau-yearbook76-precensus-1872-1919-xlsx-v1"})
        with self.assertRaisesRegex(ValueError,"No exact audited"):
            rights.check_rights({"dataset_id":p.DATASET,"version":"1","sources":{"fake":{}}})
        with self.assertRaisesRegex(ValueError,"Changed or incomplete staging plan"):
            m.plan_review({"dataset_id":p.DATASET,"version":"1",
                           "manifest_sha256":"0"*64,"semantic_sha256":"0"*64},
                          {},{"classification":"official_candidate"})


if __name__=="__main__":
    unittest.main()
