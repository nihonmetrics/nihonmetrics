"""Fictional layout values only; never include official observations or reviews."""
import unittest
from copy import deepcopy
from unittest.mock import patch

from nihonmetrics import federation as f, multisource as m, population_history as h, publication, rights, semantic as s


def layout():
    # Deliberately tiny invented numbers. The title, years, column labels and
    # note structure mimic the source layout, but NO fixture values are official.
    lines=[h.TITLE, h.HEADER]
    for y in h.YEARS:
        lines.append(f"{y}{'年' if y==2000 else ''}   17   {'5) ' if y in h.BENCHMARKS else ''}"
                     "1 0.01 2 3 -1 4 5 -1 -1 0")
    return "\n".join(lines+[
        "注1) 2020年までの純増減には補間補正数を含む。",
        "2)「人口動態統計」(厚生労働省)による。",
        "3)「出入国管理統計」(出入国在留管理庁)による。",
        "5) 国勢調査人口",
        "表３ 男女別総人口の推移 (fictional ignored table)",
        "2000   999  1 0.01 2 3 -1 4 5 -1 -1 0"])


class HistoricalTableTests(unittest.TestCase):
    def test_exact_total_and_census_locators(self):
        rows,loc=h.parse_table2(layout())
        self.assertEqual(len(rows),25)
        self.assertEqual([int(x["年次"]) for x in rows],list(h.YEARS))
        self.assertTrue(all(x[h.COLUMN]=="17" and x["adapter_cell_state"]=="observed" for x in rows))
        self.assertEqual(len(set(loc)),25)
        self.assertEqual([int(r["年次"]) for r,l in zip(rows,loc) if "[5)]" in l],list(h.BENCHMARKS))
        self.assertNotIn("999",[r[h.COLUMN] for r in rows])

    def test_explicit_zero_and_comma(self):
        for original,expected in (("0","0"),("1,234","1234")):
            rows,_=h.parse_table2(layout().replace("2000年   17",f"2000年   {original}"))
            self.assertEqual(rows[0][h.COLUMN],expected)

    def test_wrong_table_scope_unit_or_column(self):
        for old,new in ((h.TITLE,"表3 男女別総人口"),("千人","人"),("10月1日","10月31日"),
                        ("現在人口増減数","増減数現在人口"),("出生児数","別の列")):
            with self.subTest(new=new):
                with self.assertRaises(ValueError):
                    h.parse_table2(layout().replace(old,new,1))

    def test_invalid_count_or_column_count(self):
        for value in ("-","…","X","1.2","True","01","-17","1,23","1 234",""):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    h.parse_table2(layout().replace("2000年   17",f"2000年   {value}"))
        with self.assertRaises(ValueError):
            h.parse_table2(layout().replace("2000年   17","2000年   17  99"))

    def test_missing_duplicate_reordered_years(self):
        lines=layout().splitlines()
        for changed in (lines[:3]+lines[4:],lines[:3]+[lines[2]]+lines[3:],
                        lines[:2]+[lines[3],lines[2]]+lines[4:],
                        lines[:26]+[lines[26].replace("2024","2025")]+lines[27:]):
            with self.assertRaises(ValueError):
                h.parse_table2("\n".join(changed))

    def test_benchmark_drift(self):
        for old,new in (("2000年   17   5)","2000年   17   "),("2001   17   ","2001   17   5) "),("5) 国勢調査人口","5) 推計人口")):
            with self.subTest(new=new):
                with self.assertRaises(ValueError):
                    h.parse_table2(layout().replace(old,new,1))

    def test_required_exception_and_revision_notes(self):
        for old,new in (("補間補正数","推計数"),("厚生労働省","別機関"),("出入国在留管理庁","別機関")):
            with self.assertRaises(ValueError):
                h.parse_table2(layout().replace(old,new,1))

    def test_pin_rejects_changed_pdf(self):
        with self.assertRaisesRegex(ValueError,"Unpinned"):
            h.decode_source(b"%PDF-1.6\nfictional")
        self.assertIs(m.OFFICIAL_ADAPTERS[h.ADAPTER],h.decode_source)

    def test_terms_pin_and_changed_metadata_denied(self):
        with self.assertRaisesRegex(ValueError,"Changed Bureau"):
            h.make_plan(b"fictional terms")
        terms=b"synthetic terms stand-in, not evidence or approval"
        # Pure metadata construction in test; no review inventory is patched.
        with patch.object(h.p,"BUREAU_TERMS_SHA",f.digest(terms)):
            entry,registry,inventory,scope,mapping=h.make_plan(terms)
        self.assertEqual(entry["dataset_id"],h.DATASET)
        self.assertNotEqual(entry["dataset_id"],h.p.DATASET)
        self.assertEqual(entry["coverage"]["earliest"],"2000")
        self.assertEqual(entry["coverage"]["latest"],"2024")
        self.assertEqual(len(entry["coverage"]["breaks"]),10)
        self.assertEqual(len(inventory["periods"]),25)
        self.assertEqual(len(registry["bindings"]),0)
        self.assertTrue(all(x["review"] is None and x["state"]=="needs_review"
                            for x in entry["localized"].values()))
        self.assertEqual(scope["coverage"],m.scoped_coverage(mapping))
        self.assertEqual(entry["sources"][0]["rights_scope_sha256"],s.digest(scope))
        self.assertEqual(mapping["profile"]["semantic_sha256"],s.digest(entry))
        modified=deepcopy(mapping)
        modified["coverage"]["breaks"].pop()
        self.assertNotEqual(scope["coverage"],m.scoped_coverage(modified))
        with self.assertRaisesRegex(ValueError,"differs from audited scope"):
            rights.check_rights(dict(dataset_id=h.DATASET,version="1",sources={h.SOURCE:scope}))
        with self.assertRaisesRegex(ValueError,"Changed or incomplete staging plan"):
            m.plan_review(dict(dataset_id=h.DATASET,version="1",manifest_sha256="0"*64,semantic_sha256=s.digest(entry)),{},entry)
        with self.assertRaisesRegex(ValueError,"internal methodology"):
            publication.profile(entry,dict(version="1",previous_sha256=None,overlaps={},coverage=inventory))

    def test_distinct_review_keys_and_no_release_profile_bypass(self):
        self.assertIn((h.DATASET,"1"),rights.REVIEWS)
        self.assertIn((h.DATASET,"1"),m.PLAN_REVIEWS)
        self.assertEqual(set(rights.REVIEWS[(h.DATASET,"1")]), {h.SOURCE})
        self.assertNotIn((h.DATASET,"1"),publication.QUALITY_REVIEWS)
        self.assertFalse(any(k[:2]==(h.DATASET,"1") for k in s.TRANSLATION_REVIEWS))
        self.assertIn((h.p.DATASET,"1"),rights.REVIEWS)
        self.assertIn((h.p.DATASET,"1"),m.PLAN_REVIEWS)


if __name__=="__main__":
    unittest.main()
