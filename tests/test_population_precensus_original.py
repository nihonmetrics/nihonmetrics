"""Synthetic workbook values and evidence only; no candidate data or approvals."""
from copy import deepcopy
from io import BytesIO
from unittest import TestCase, mock

from openpyxl import Workbook

from nihonmetrics import federation as f, multisource as m, rights, semantic as s
from nihonmetrics import population_precensus_original as a, population_precensus as checkpoint
from nihonmetrics import population_totals as p

NOTES={c:"invented test note "+c for c in a.NOTE_SHA}
NOTE_SHA={c:f.digest(v.encode()) for c,v in NOTES.items()}


def sheet():
    ws=Workbook().active
    ws.title=a.SHEET
    for c,v in a.LABELS.items():
        ws[c]=v
    for c,v in NOTES.items():
        ws[c]=v
    ws["L82"]=""  # retain the original layout dimensions, not original content
    for i,y in enumerate(a.CAPTURE_YEARS):
        n=a.row_number(y)
        ws[f"A{n}"],ws[f"B{n}"]=a.era(y),y
        ws[f"C{n}"],ws[f"D{n}"],ws[f"E{n}"]=40+i,20,20+i
    return ws


def blob(ws):
    # Formatting cell retains max_column when reloaded.
    ws["L82"].number_format="0"
    buf=BytesIO()
    ws.parent.save(buf)
    return buf.getvalue()


def render():
    return dict(capture_kind="official_pdf_rendered_table_observation",
        capture_time_utc=checkpoint.RETRIEVED,source=deepcopy(checkpoint.SOURCE),qa=deepcopy(checkpoint.QA),
        observed_rows=[dict(year=y,era_cell=str(a.era(y)),pdf_page=8 if y<=1896 else 9,
                            total_thousand=40+i,male_thousand=20,female_thousand=20+i)
                       for i,y in enumerate(a.CAPTURE_YEARS)],
        diagnostic_1920_b=dict(year=1920,pdf_page=10,table="2-1B",reference_date="1920-10-01",
                               total_thousand=99,marker="a)",contributes=False))


class OriginalTests(TestCase):
    def test_exact_selected_cells_and_dates(self):
        with mock.patch.object(a,"NOTE_SHA",NOTE_SHA):
            rows,loc,qa=a.extract(sheet())
        self.assertEqual(len(rows),48)
        self.assertEqual(loc,[f"y0201a00!C{i}" for i in list(range(13,38))+list(range(54,77))])
        self.assertEqual(len(qa),49)
        self.assertFalse(qa[-1]["contributes"])
        self.assertEqual((qa[-1]["total_cell"],qa[-1]["reference_date"]),("C77","1920-01-01"))
        self.assertEqual(f.parse(rows[0][a.COLUMNS["period"]]),["明治5年",1872])
        self.assertEqual(f.parse(rows[1][a.COLUMNS["period"]]),[6,1873])
        self.assertEqual(qa[0]["reference_date"],"1872-03-08")
        self.assertEqual(qa[1]["reference_date"],"1873-01-01")
        self.assertEqual([b["period"] for b in a.breaks()],["1872","1873","1899"])
        self.assertEqual(qa[26]["methodology_segment"],"linked_forward_1872_1898")
        self.assertEqual(qa[27]["methodology_segment"],"linked_backward_1899_1920")

    def test_layout_notes_types_and_numeric_drift_denied(self):
        mutations=[("A1","other table"),("C7","person"),("C49","男"),("A40","changed"),
                   ("A81","modern all persons"),("A82","unknown source"),("A13","明治５年"),("A14","6"),
                   ("B14",1872),("B77","1920"),("C13",True),("C13","40"),
                   ("C13",None),("C13","=20+20"),("C13",0),("C13",40.5),("C13",2**63),
                   ("C13",41),("D77",None),("E54","-"),("C76",-1)]
        with mock.patch.object(a,"NOTE_SHA",NOTE_SHA):
            for addr,val in mutations:
                with self.subTest(addr=addr,val=val):
                    ws=sheet()
                    ws[addr]=val
                    with self.assertRaises(ValueError):
                        a.extract(ws)
            ws=sheet()
            ws.sheet_state="hidden"
            with self.assertRaises(ValueError):
                a.extract(ws)
            ws=sheet()
            ws.title="2-1B"
            with self.assertRaises(ValueError):
                a.extract(ws)

    def test_original_bytes_and_note_pins(self):
        b=blob(sheet())
        with self.assertRaisesRegex(ValueError,"Unpinned"):
            a.decode_source(b)
        with mock.patch.multiple(a,SHA=f.digest(b),SIZE=len(b),NOTE_SHA=NOTE_SHA):
            payload,loc=a.decode_source(b)
            self.assertEqual(len(payload["rows"]),len(loc))
            changed=b[:-1]+bytes([b[-1]^1])
            with self.assertRaisesRegex(ValueError,"Unpinned"):
                a.decode_source(changed)

    def test_rendered_exact_gate_and_qa_only(self):
        with mock.patch.object(a,"NOTE_SHA",NOTE_SHA):
            _,_,qa=a.extract(sheet())
        bb=f.json_bytes(render())
        with self.assertRaisesRegex(ValueError,"Changed rendered"):
            a.corroborate(qa,bb)
        with mock.patch.object(a,"RENDERED_SHA",f.digest(bb)):
            result=a.corroborate(qa,bb)
            self.assertEqual(result["exact"],49)
            self.assertEqual(result["rendered_contributed_rows"],0)
            self.assertFalse(result["diagnostic_1920_contributed"])
        changed=render()
        changed["observed_rows"][0].update(total_thousand=41,male_thousand=21)
        cc=f.json_bytes(changed)
        with mock.patch.object(a,"RENDERED_SHA",f.digest(cc)):
            with self.assertRaisesRegex(ValueError,"discrepancy"):
                a.corroborate(qa,cc)

    def test_build_replay_and_real_gates_stay_closed(self):
        original=blob(sheet())
        terms,receipt,rendered=b"fictional terms",f.json_bytes({"fictional_receipt":True}),f.json_bytes(render())
        with mock.patch.multiple(a,SHA=f.digest(original),SIZE=len(original),NOTE_SHA=NOTE_SHA,
                     TERMS_SHA=f.digest(terms),RECEIPT_SHA=f.digest(receipt),RENDERED_SHA=f.digest(rendered)):
            entry,semantic,coverage,scope,mapping=a.make_plan(terms,receipt)
            self.assertEqual(semantic["bindings"],[])
            self.assertEqual(entry["geography"]["level"],"other")
            self.assertEqual(entry["geography"]["codes"],[a.GEO])
            self.assertEqual(coverage["periods"][0]["reference"],"1872-03-08")
            self.assertEqual(coverage["periods"][-1]["id"],"1919")
            self.assertEqual(coverage["gaps"],[])
            self.assertTrue(all(t["state"]=="needs_review" and t["review"] is None
                for x in [entry,*entry["fields"],*entry["indicators"]] for t in x["localized"].values()))
            with self.assertRaisesRegex(ValueError,"Changed scoped"):
                a.make_plan(terms+b"x",receipt)
            with self.assertRaisesRegex(ValueError,"Changed acquisition"):
                a.make_plan(terms,receipt+b"x")
            invalid=deepcopy(entry)
            invalid["coverage"]["breaks"]=[b for b in a.breaks() if b["period"]!="1873"]
            with self.assertRaisesRegex(ValueError,"Reference convention change"):
                m.inventory(invalid,coverage)
            # Claims of compatibility with modern totals are denied by real semantic gate.
            modern,_=p.entry_template()
            with self.assertRaisesRegex(ValueError,"Incompatible measure"):
                s.require_compatible_join(entry,entry["indicators"][0],modern,modern["indicators"][0])
            reg,blobs,qa=a.build(original,terms,receipt,rendered)
            self.assertEqual(a.build(original,terms,receipt,rendered),(reg,blobs,qa))
            csv=m.decode(blobs["staging.csv.gz"],"csv.gz")
            self.assertEqual(csv,m.decode(blobs["staging.parquet"],"parquet"))
            self.assertEqual(len(csv),48)
            self.assertEqual([r["period_id"] for r in csv],list(map(str,a.YEARS)))
            self.assertEqual([r["integer_value"] for r in csv],[1000*(40+i) for i in range(48)])
            self.assertEqual({r["source_locator"] for r in csv},{f"y0201a00!C{a.row_number(y)}" for y in a.YEARS})
            self.assertEqual(qa["gate_denials"]["rights"],"Source differs from audited scope")
            self.assertEqual(qa["gate_denials"]["plan"],"Changed or incomplete staging plan review")
            self.assertFalse(qa["staging_admitted"])
            manifest=f.parse(blobs["manifest.json"])
            self.assertFalse(manifest["publication_enabled"])
            self.assertEqual(manifest["dependencies"]["joins"],[])
        self.assertIn((a.DATASET,"1"),rights.REVIEWS)
        self.assertIn((a.DATASET,"1"),m.PLAN_REVIEWS)
        self.assertIs(m.OFFICIAL_ADAPTERS[a.ADAPTER],a.decode_source)
