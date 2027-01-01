"""Synthetic workbook values only. No official facts or review records."""
import unittest
from copy import deepcopy
from dataclasses import replace
from io import BytesIO
from unittest.mock import patch

from openpyxl import Workbook

from nihonmetrics import population_archive1972 as a, population_totals as p
from nihonmetrics import federation as f, historical_publication, multisource as m, publication, rights, semantic as s


def sheet():
    book=Workbook()
    ws=book.active
    ws.title="第1表"
    for cell,label in {"A1":a.TITLE,"A5":"(単位 千人)","I5":"(Thousand persons)",
        "D7":"総人口 Total population","D8":"男女計","E8":"男","F8":"女","D9":"Both sexes",**a.NOTES}.items():
        ws[cell]=label
    for y in (*a.YEARS,2000):
        i=y-1920+11
        ws[f"B{i}"]=y
        if y in (*a.BENCHMARKS,2000):
            ws[f"C{i}"]="1)"
        ws[f"D{i}"]=17
        ws[f"E{i}"]=8
        ws[f"F{i}"]=9
    return ws


def blob_for(ws):
    bf=BytesIO()
    ws.parent.save(bf)
    return bf.getvalue()


class ArchiveTests(unittest.TestCase):
    def test_original_total_and_diagnostic_2000(self):
        ws=sheet()
        ws["D63"]=18 # one published thousand of independent rounding
        rs=a.extract(ws)
        self.assertEqual(len(rs),29)
        self.assertEqual(rs[0],({"年次":"1972","全国":"全国",p.SCOPE:"18","adapter_cell_state":"observed"},"第1表!D63",1))
        self.assertEqual(rs[-1][1],"第1表!D91")
        self.assertEqual([int(r["年次"]) for r,_,_ in rs],list(a.YEARS)+[2000])

    def test_decode_exact_candidate_excludes_overlap(self):
        ws=sheet()
        blob=blob_for(ws)
        ed=replace(a.EDITION,size=len(blob),sha256=f.digest(blob))
        with patch.object(a,"EDITION",ed),patch.object(p,"EDITIONS",(ed,)):
            payload,loc=a.decode_source(blob)
            self.assertEqual(len(payload["rows"]),28)
            self.assertEqual([r["年次"] for r in payload["rows"]],list(map(str,a.YEARS)))
            self.assertEqual(len(set(loc)),28)
            self.assertEqual([y for y,l in zip(a.YEARS,loc) if l.endswith("[1)]")],list(a.BENCHMARKS))
            self.assertNotIn("第1表!D91",loc)
            with self.assertRaisesRegex(ValueError,"Unpinned"):
                a.decode_source(blob+b"tampered")

    def test_changed_scope_unit_notes_labels(self):
        for addr,val in (("A1","Wrong date"),("I5","Persons"),("A5","人"),("D7","Japanese population"),
            ("D8","女"),("D9","Male"),("A94","Original estimates"),("A95","No territory exclusion"),
            ("A97","Adjusted population"),("A101","October 1"),("A102","Ordinary census")):
            with self.subTest(addr=addr):
                ws=sheet()
                ws[addr]=val
                with self.assertRaises(ValueError): a.extract(ws)

    def test_wrong_sheet(self):
        ws=sheet()
        ws.title="Wrong"
        with self.assertRaises(ValueError): a.extract(ws)

    def test_missing_invalid_year_and_marker(self):
        for addr,val in (("B63",None),("B64",1972),("B63","1972"),("B91",2001),("C66",None),("C63","1)")):
            with self.subTest(addr=addr,val=val):
                ws=sheet()
                ws[addr]=val
                with self.assertRaises(ValueError): a.extract(ws)

    def test_missing_invalid_counts_and_parity(self):
        for val in (None,"－","X",True,1.5,"=8+9",-1,20):
            with self.subTest(val=val):
                ws=sheet()
                ws["D63"]=val
                with self.assertRaises(ValueError): a.extract(ws)
        ws=sheet()
        for cell in ("D63","E63","F63"): ws[cell]=0
        self.assertEqual(a.extract(ws)[0][0][p.SCOPE],"0")

    def test_corroboration_and_vintage_overlap(self):
        rs=a.extract(sheet())
        yr=[dict(year=y,thousand_persons=17,census=y in (*a.BENCHMARKS,2000)) for y in (*a.YEARS,2000)]
        prior=dict(period_id="2000",reference_date="2000-10-01",observation_type="census_benchmark",
                   precision_persons=1000,value=17000)
        qa=a.corroborate(rs,yr,16951,prior)
        self.assertEqual(qa["yearbook_identical"],29)
        self.assertEqual(qa["census_rounding_difference_persons"],49)
        self.assertFalse(qa["overlap_contributed"])
        for key,value in (("year",1971),("thousand_persons",18),("census",True)):
            bad=deepcopy(yr);bad[0][key]=value
            with self.assertRaises(ValueError): a.corroborate(rs,bad,16951,prior)
        for key,value in (("period_id","1999"),("reference_date","2000-11-01"),("observation_type","estimate"),
                          ("precision_persons",1),("value",16951)):
            with self.assertRaises(ValueError): a.corroborate(rs,yr,16951,dict(prior,**{key:value}))
        with self.assertRaises(ValueError): a.corroborate(rs,yr,16499,prior)
        with self.assertRaises(ValueError): a.corroborate(rs,yr[:-1],16951,prior)

    def test_distinct_semantics_and_fail_closed(self):
        terms,bureau=b"synthetic terms",b"synthetic bureau terms"
        with patch.object(p,"TERMS_SHA",f.digest(terms)),patch.object(p,"BUREAU_TERMS_SHA",f.digest(bureau)):
            with self.assertRaisesRegex(ValueError,"Changed"):
                a.make_plan(terms,b"wrong")
            entry,semantic,inventory,scope,mapping=a.make_plan(terms,bureau)
        self.assertEqual(entry["dataset_id"],a.DATASET)
        self.assertEqual(entry["coverage"]["gaps"],[])
        self.assertEqual([x["id"] for x in inventory["periods"]],list(map(str,a.YEARS)))
        expected=[1972]+[x for y in a.BENCHMARKS for x in (y,y+1)]
        self.assertEqual([int(x["period"]) for x in entry["coverage"]["breaks"]],expected)
        self.assertEqual(semantic["bindings"],[])
        self.assertTrue(all(t["state"]=="needs_review" and t["review"] is None
            for x in [entry,*entry["fields"],*entry["indicators"]] for t in x["localized"].values()))
        self.assertEqual(mapping["units"][a.INDICATOR]["factor"],1000)
        self.assertEqual(mapping["profile"]["semantic_sha256"],s.digest(entry))
        self.assertEqual(entry["sources"][0]["rights_scope_sha256"],s.digest(scope))
        self.assertEqual(m.OFFICIAL_ADAPTERS[a.ADAPTER],a.decode_source)
        with self.assertRaisesRegex(ValueError,"No exact audited"):
            rights.check_rights(dict(dataset_id=a.DATASET,version="1",sources={a.SOURCE:scope}))
        with self.assertRaisesRegex(ValueError,"No trusted exact"):
            m.plan_review(dict(dataset_id=a.DATASET,version="1"),{},entry)
        with self.assertRaises(ValueError):
            publication.profile(entry,dict(coverage=inventory,version="1",previous_sha256=None,overlaps={}))
        with self.assertRaisesRegex(ValueError,"Unsupported historical identity"):
            historical_publication.profile(entry,dict(version="1"),mapping)

    def test_normalized_synthetic_parity_and_drift(self):
        blob=blob_for(sheet())
        ed=replace(a.EDITION,size=len(blob),sha256=f.digest(blob))
        terms,bureau=b"synthetic terms",b"synthetic bureau terms"
        with patch.object(a,"EDITION",ed),patch.object(p,"EDITIONS",(ed,)),patch.object(p,"TERMS_SHA",f.digest(terms)),patch.object(p,"BUREAU_TERMS_SHA",f.digest(bureau)):
            # entry_template needs only an archive edition; the test-only byte pin
            # never enters the production review inventory.
            entry,_,coverage,scope,mapping=a.make_plan(terms,bureau)
            periods,series,expected=m.inventory(entry,coverage)
            def replay(mapping):
                return m.replay_source(entry,entry["sources"][0],scope,mapping,blob,periods,series,"1")
            rows=m.select_rows(entry,replay(mapping),expected,{})
            self.assertEqual(len(rows),28)
            self.assertTrue(all(r["integer_value"]==17000 and r["reference_date"]==r["period_id"]+"-10-01" for r in rows))
            for fmt in f.FORMATS:
                encoded=m.encode(rows,fmt)
                self.assertEqual(m.decode(encoded,fmt),rows)
                self.assertEqual(m.encode(rows,fmt),encoded)
            for mutated in (dict(mapping,adapter="not-a-registered-adapter"),
                        dict(mapping,units={a.INDICATOR:dict(source_unit="thousand_person",factor=1)}),
                        dict(mapping,profile=dict(mapping["profile"],source_revision="wrong"))):
                with self.assertRaises(ValueError): replay(mutated)
            with self.assertRaises(ValueError): m.select_rows(entry,rows[:-1],expected,{})
            with self.assertRaises(ValueError): m.select_rows(entry,rows+[rows[0]],expected,{})


if __name__=="__main__":
    unittest.main()
