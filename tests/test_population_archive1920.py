"""Invented values only: layout/meaning regressions, never rights approval."""
from copy import deepcopy
from dataclasses import replace
from io import BytesIO
from unittest import TestCase, mock

from openpyxl import Workbook

from nihonmetrics import population_archive1920 as a, population_totals as p
from nihonmetrics import federation as f, historical_publication, multisource as m, publication, rights, semantic as s


def sheet():
    ws=Workbook().active
    ws.title="第1表"
    for key,val in {"A1":a.TITLE,"A5":"(単位 千人)","I5":"(Thousand persons)",
        "D7":"総人口 Total population","D8":"男女計","D9":"Both sexes",
        "E8":"男","F8":"女",**a.NOTES}.items():
        ws[key]=val
    for y in a.YEARS:
        i=y-1920+11
        ws[f"A{i}"]=a.era_label(y)
        ws[f"B{i}"]=y
        if y in a.MARKERS:
            ws[f"C{i}"]=a.MARKERS[y]
        ws[f"D{i}"]=17
        ws[f"E{i}"]="－" if y in a.SEX_ABSENT else 8
        ws[f"F{i}"]="－" if y in a.SEX_ABSENT else 9
    return ws


def blob_for(ws):
    buf=BytesIO()
    ws.parent.save(buf)
    return buf.getvalue()


def yearbook():
    return dict(rows=[dict(year=y,thousand_persons=20 if y in a.SCOPE_DIFFERENCES else 17,
                            marker=a.YB_MARKERS.get(y)) for y in a.YEARS],
        notes=dict(census_scope_including_okinawa=list(a.SCOPE_DIFFERENCES[:-1]),
            yearbook_default_excludes_okinawa_through=1970,archive_excludes_okinawa_through=1971,
            adjustments=[dict(year=1940,base_persons=18000,change_persons=-1000),
                         dict(year=1945,base_persons=16000,change_persons=1000,reference_date="1945-11-01"),
                         dict(year=1947,base_persons=16000,change_persons=1000)],
            territory_notes=[dict(year=y) for y in (1952,1954,1968)],
            change_only_1944_base_excluding_okinawa=16000))


class EarlyArchiveTests(TestCase):
    def test_dates_scope_and_originals(self):
        rows,loc,qa=a.extract(sheet())
        self.assertEqual(len(rows),52)
        self.assertEqual(len(set(loc)),52)
        self.assertEqual(loc[0],"第1表!D11 [C11=1)]")
        self.assertEqual(loc[-1],"第1表!D62")
        self.assertEqual(a.era_label(1920),"大正９年")
        self.assertEqual(a.era_label(1926),"　　15年")
        self.assertEqual(a.era_label(1927),"昭和２年")
        self.assertEqual(f.parse(rows[0][a.COLUMNS["period"]]),["大正９年",1920])
        self.assertEqual([r["year"] for r in qa if r["reference_date"]!=str(r["year"])+"-10-01"],[1945])
        self.assertEqual(qa[25]["reference_date"],"1945-11-01")
        self.assertEqual([r["year"] for r in qa if r["sex_detail"]=="not_estimated"],list(range(1941,1947)))
        self.assertEqual([y for y,l in zip(a.YEARS,loc) if "[C" in l],sorted(a.MARKERS))
        self.assertEqual([a.scope_for(y) for y in (1944,1945,1952,1954,1968)],
                         [x[2] for x in a.SCOPES])

    def test_layout_and_scope_fail_closed(self):
        for addr,val in (("A1","wrong"),("A5","人"),("I5","People"),("D7","Japanese population"),
            ("D8","男"),("D9","Male"),("A95","Includes Okinawa"),("A96","Sex values estimated"),
            ("A100","Uncorrected"),("A101","October 1"),("A102","Ordinary census"),
            ("A11","大正9年"),("B11","1920"),("B12",1920),("B62",1972),
            ("C31","1)"),("C36","1)"),("C38",None),("C12","1)"),
            ("E32",0),("F37",None),("E38","－"),("D36",None),("D36","－"),
            ("D11","=8+9"),("D11",True),("D11",17.5),("D11",20)):
            with self.subTest(addr=addr,val=val):
                ws=sheet()
                ws[addr]=val
                with self.assertRaises(ValueError):
                    a.extract(ws)
        for y in (1919,1972,True):
            with self.assertRaises(ValueError):
                a.scope_for(y)

    def test_zero_is_observed_not_dash(self):
        ws=sheet()
        for c in "DEF":
            ws[f"{c}11"]=0
        rows,_,_=a.extract(ws)
        self.assertEqual(rows[0][p.SCOPE],"0")
        self.assertEqual(rows[0][a.COLUMNS["state"]],"observed")
        self.assertTrue(all(r[a.COLUMNS["state"]]=="observed" for r in rows))

    def test_yearbook_scope_and_adjustments(self):
        rows,_,_=a.extract(sheet())
        payload=dict(rows=rows)
        yb=yearbook()
        qa=a.corroborate(payload,yb)
        self.assertEqual((qa["identical"],qa["yearbook_contributed_rows"]),(46,0))
        self.assertEqual([r["year"] for r in qa["scope_differences"]],list(a.SCOPE_DIFFERENCES))
        mutations=[
            lambda j:j["rows"][0].update(thousand_persons=18),
            lambda j:j["rows"][30].update(thousand_persons=17),
            lambda j:j["rows"][20].update(marker=None),
            lambda j:j["rows"][25].update(year=1944),
            lambda j:j["rows"].pop(),
            lambda j:j["notes"].update(archive_excludes_okinawa_through=1970),
            lambda j:j["notes"].update(census_scope_including_okinawa=[]),
            lambda j:j["notes"]["adjustments"][1].update(reference_date="1945-10-01"),
            lambda j:j["notes"]["adjustments"][2].update(change_persons=0),
            lambda j:j["notes"]["territory_notes"].pop(),
            lambda j:j["notes"].update(change_only_1944_base_excluding_okinawa=17000)]
        for mutate in mutations:
            bad=deepcopy(yb)
            mutate(bad)
            with self.assertRaises(ValueError):
                a.corroborate(payload,bad)

    def test_bound_replay_compression_and_gate_denials(self):
        blob=blob_for(sheet())
        ed=replace(a.EDITION,size=len(blob),sha256=f.digest(blob))
        terms,bureau=b"fictional terms",b"fictional bureau terms"
        with mock.patch.object(a,"EDITION",ed),mock.patch.object(p,"EDITIONS",(ed,)),mock.patch.object(p,"TERMS_SHA",f.digest(terms)),mock.patch.object(p,"BUREAU_TERMS_SHA",f.digest(bureau)):
            entry,semantic,coverage,scope,mapping=a.make_plan(terms,bureau)
            self.assertEqual(entry["geography"]["level"],"other")
            self.assertEqual(len(coverage["gaps"]),208)
            self.assertEqual(semantic["bindings"],[])
            self.assertIn(a.YB_SHA,mapping["interpretation"]["methodology_ja"])
            self.assertTrue(all(t["state"]=="needs_review" and t["review"] is None
                for x in [entry,*entry["fields"],*entry["indicators"]] for t in x["localized"].values()))
            periods,series,expected=m.inventory(entry,coverage)
            def replay(mp):
                return m.replay_source(entry,entry["sources"][0],scope,mp,blob,periods,series,"1")
            rows=m.select_rows(entry,replay(mapping),expected,{})
            self.assertEqual(len(rows),52)
            for y,row in zip(a.YEARS,rows):
                self.assertEqual((row["integer_value"],row["reference_date"],row["geography_code"]),
                    (17000,a.period(y)["reference"],a.scope_for(y)))
                self.assertEqual(row["source_locator"],a.source_locator(y))
            for fmt in f.FORMATS:
                encoded=m.encode(rows,fmt)
                self.assertEqual(m.encode(rows,fmt),encoded)
                self.assertEqual(m.decode(encoded,fmt),rows)
            for remove in (rows[:-1],rows+[rows[0]]):
                with self.assertRaises(ValueError):
                    m.select_rows(entry,remove,expected,{})
            for mutation in (
                lambda v:v["profile"]["periods"][a.period_token(1945,a.era_label(1945))].update(reference="1945-10-01"),
                lambda v:v["profile"]["geography"].update({"T1-1945-1951":"T1-1920-1944"}),
                lambda v:v["coverage"]["gaps"].pop(),
                lambda v:v["profile"].update(source_revision="wrong"),
                lambda v:v["units"][a.INDICATOR].update(factor=1)):
                copy=deepcopy(mapping)
                mutation(copy)
                with self.assertRaises(ValueError):
                    replay(copy)
            with self.assertRaisesRegex(ValueError,"Unpinned"):
                a.decode_source(blob+b"tampered")
            with self.assertRaisesRegex(ValueError,"Changed"):
                a.make_plan(terms,b"tampered")
            with self.assertRaisesRegex(ValueError,"scope"):
                rights.check_rights(dict(dataset_id=a.DATASET,version="1",sources={a.SOURCE:scope}))
            with self.assertRaisesRegex(ValueError,"Changed or incomplete staging plan review"):
                m.plan_review(dict(dataset_id=a.DATASET,version="1",manifest_sha256="0"*64,semantic_sha256=s.digest(entry)),{},entry)
            with self.assertRaisesRegex(ValueError,"Unsupported geography"):
                publication.profile(entry,dict(coverage=coverage,version="1",previous_sha256=None,overlaps={}))
            with self.assertRaisesRegex(ValueError,"Unsupported historical identity"):
                historical_publication.profile(entry,dict(version="1"),mapping)
