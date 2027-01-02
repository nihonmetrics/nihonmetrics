"""Population pack tests use invented literals and the existing synthetic #21 fixtures."""
from copy import deepcopy
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nihonmetrics import comparability as c, federation as f, metrics as d
from nihonmetrics import population_metrics as p, rights, semantic as s
from tests.metrics_fixture import PRIMARY, build_inputs, metric, review_inventory, selection


class PopulationPackTests(unittest.TestCase):
    def setUp(self):
        self.items = p.catalog()["metrics"]
        self.rows = [dict(period_id=str(y), state="observed", value=v, precision_persons=10, unit="person")
                     for y,v in [(1900,120),(1901,90),(1902,0)]]
        self.coverage = dict(earliest="1900", latest="1902", gaps=[], breaks=[])
        self.policy = dict(automatic_comparisons=False, cross_boundary_comparisons=False,
                           cross_series_comparisons=False, joins=[])

    def availability(self, policy=None, *, period=None, rows=None, coverage=None, tag="invented"):
        target, row, results = p._availability(self.items, self.rows if rows is None else rows,
                        self.coverage if coverage is None else coverage, period, policy, tag)
        return target, row, {r["metric_id"].split(".")[1]:r for r in results}

    def test_catalog_versioned_multilingual_draft(self):
        cat = p.catalog()
        self.assertEqual(cat["contract"],p.CONTRACT)
        self.assertEqual(cat["engine_contract"],d.VERSION)
        self.assertFalse(cat["publication"])
        self.assertEqual(len(cat["metrics"]),len({m["id"] for m in cat["metrics"]}))
        for item in cat["metrics"]:
            self.assertEqual(item["version"],p.VERSION)
            self.assertEqual(set(item["localized"]),set(p.LANGUAGES))
            self.assertTrue(item["prerequisites"])
            for loc in item["localized"].values():
                self.assertEqual(loc["review_state"],"draft")
                self.assertIsNone(loc["human_review"])
                self.assertTrue(loc["label"] and loc["definition"] and loc["provenance"])
        self.assertEqual(f.json_bytes(cat),f.json_bytes(p.catalog()))
        cat["metrics"][0]["localized"]["en"]["label"]="tampered"
        self.assertNotEqual(cat,p.catalog())
        self.assertEqual(len(p.EDITIONS),4)

    def test_latest_is_literal_not_peak_and_preserves_explicit_zero(self):
        target,row,r = self.availability(self.policy)
        self.assertEqual(target,"1902")
        self.assertEqual(row,self.rows[-1])
        self.assertEqual(row["precision_persons"],10)
        self.assertEqual(r["observed"]["value"],0)
        self.assertEqual(r["observed"]["status"],"available_private")
        self.assertEqual(r["coverage_count"]["value"],3)
        self.assertEqual(r["coverage_count"]["unit"],"observation_count")
        self.assertIsNone(r["peak"]["value"])
        self.assertEqual(r["observed"]["definition_sha256"],s.digest(self.items[0]))
        self.assertEqual(self.availability(self.policy,period="1901")[2]["observed"]["value"],90)

    def test_period_absence_suppressed_unknown_are_not_zero(self):
        for state in ("suppressed","unknown","missing"):
            rows=deepcopy(self.rows)
            rows[1].update(state=state,value=None)
            _,row,r=self.availability(self.policy,rows=rows,period="1901")
            self.assertIsNone(row)
            self.assertIsNone(r["observed"]["value"])
            self.assertIn("OBSERVATION_NOT_PRESENT",r["observed"]["reasons"])
            self.assertEqual(r["coverage_count"]["value"],3)
        _,row,r=self.availability(self.policy,period="1903")
        self.assertIsNone(row)
        self.assertIn("PERIOD_NOT_ADMITTED",r["observed"]["reasons"])
        self.assertIsNone(r["annual_growth"]["value"])
        for period in ("latest","1902-01","",2020):
            with self.subTest(period=period), self.assertRaises(ValueError):
                self.availability(self.policy,period=period)

    def test_corrupt_literal_or_duplicate_fail_closed(self):
        for bad in (dict(value=True),dict(value=-1),dict(value=1.5),dict(precision_persons=0),
                    dict(unit="thousand_person")):
            rows=deepcopy(self.rows); rows[-1].update(bad)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.availability(rows=rows)
        with self.assertRaisesRegex(ValueError,"duplicate"):
            self.availability(rows=self.rows+[self.rows[-1]])

    def test_no_policy_positive_policy_and_denied_policy_cannot_admit_derivation(self):
        for policy in (None,self.policy,dict(automatic_comparisons=True),
                        dict(automatic_comparisons=True,display_points_only=True)):
            with self.subTest(policy=policy):
                _,_,r=self.availability(policy)
                for key,item in r.items():
                    if key in {"observed","coverage_count"}:
                        continue
                    self.assertEqual(item["status"],"unavailable")
                    self.assertIsNone(item["value"])
                    self.assertIn("REAL_METRIC_PROFILE_NOT_ADMITTED",item["reasons"])
                if policy is None:
                    self.assertIn("NO_EXPLICIT_COMPARISON_POLICY",r["annual_change"]["reasons"])
                if policy and (not policy["automatic_comparisons"] or policy.get("display_points_only")):
                    self.assertIn("RELEASE_COMPARISON_DENIED",r["peak"]["reasons"])
                self.assertIn("NO_APPROVED_REVISION_ALIGNMENT",r["revision_change"]["reasons"])
                self.assertIn("AGE_DETAIL_NOT_ADMITTED",r["old_age_dependency"]["reasons"])
                self.assertIn("NO_APPROVED_SEMANTIC_RELATIONSHIP_OR_JOIN",r["median_age"]["reasons"])

    def test_singleton_base_break_gaps_and_original_scope(self):
        cov=dict(earliest="1902",latest="1902",gaps=[],breaks=[{"period":"1902","reason":"invented rebase"}])
        _,row,r=self.availability(self.policy,rows=[self.rows[-1]],coverage=cov,
                                  tag="population-censusbase-2025-v1")
        self.assertEqual(row["value"],0)
        self.assertEqual(set(r["annual_growth"]["reasons"]) & {
            "INSUFFICIENT_OBSERVATIONS","NEW_CENSUS_BASE","METHODOLOGY_BOUNDARIES_PRESENT"},
            {"INSUFFICIENT_OBSERVATIONS","NEW_CENSUS_BASE","METHODOLOGY_BOUNDARIES_PRESENT"})
        cov=deepcopy(self.coverage); cov["gaps"]=["1901"]
        _,_,r=self.availability(self.policy,rows=[self.rows[0],self.rows[-1]],coverage=cov)
        self.assertIn("COVERAGE_GAPS_PRESENT",r["rolling_mean"]["reasons"])
        self.assertIsNone(r["population_index"]["value"])

    def test_unknown_edition_and_counterfeit_registry_denied_before_verifier(self):
        with self.assertRaisesRegex(ValueError,"Unregistered"):
            p.inspect_edition("mock.not-approved","/not-a-bundle")
        tag=next(iter(p.EDITIONS))
        with TemporaryDirectory() as tmp:
            root=Path(tmp); (root/"release").mkdir()
            for name in ("manifest.json","facts.json","facts.csv.gz","facts.parquet"):
                (root/"release"/name).write_bytes(b"synthetic")
            (root/"registry.json").write_bytes(f.json_bytes(dict(contract="forged")))
            with patch.object(p.EDITIONS[tag].verifier,"validate",
                              side_effect=AssertionError("should not reach production validator")):
                with self.assertRaisesRegex(ValueError,"registry pin mismatch"):
                    p.inspect_edition(tag,root)
            (root/"raw.xlsx").write_bytes(b"synthetic")
            with self.assertRaisesRegex(ValueError,"Unexpected or missing"):
                p.inspect_edition(tag,root)

    def test_cli_catalog_and_invalid_edition_returns_no_partial_data(self):
        result=subprocess.run([sys.executable,"-m","nihonmetrics.population_metrics","catalog"],
                              capture_output=True,check=True)
        self.assertEqual(result.stdout,f.json_bytes(p.catalog()))
        denied=subprocess.run([sys.executable,"-m","nihonmetrics.population_metrics","inspect",
                               "unknown","/not-a-bundle"],capture_output=True)
        self.assertNotEqual(denied.returncode,0)
        self.assertEqual(denied.stdout,b"")


class SyntheticArithmeticLinkTests(unittest.TestCase):
    """Use #21's original synthetic engine and fictional review doubles, never official data."""
    @classmethod
    def setUpClass(cls):
        cls.fixture=build_inputs()

    def calculate(self,op,target,fixture=None,approved=True):
        sem,registry,blobs,rights_fixture,batches,records,specs = deepcopy(
            self.fixture if fixture is None else fixture)
        item=metric(specs,op,dataset=PRIMARY)
        inputs={role:batches[spec["anchor"]["dataset_id"]] for role,spec in item["inputs"].items()}
        with patch.object(rights,"REVIEWS",rights_fixture), patch.object(c,"COMPARISON_REVIEWS",
                        review_inventory(records) if approved else {}):
            return d.calculate(dict(contract=d.VERSION,metrics=[item]),selection(item,target),sem,inputs,
                               release_registry=registry,reader=blobs.__getitem__)

    def test_catalog_arithmetic_links_invented_positive_negative_and_precision(self):
        for name,period,expected in (("annual_change","2001","20.00"),
                                    ("annual_change","2002","-30.00"),
                                    ("annual_growth","2002","-25.00"),
                                    ("age65_share","2002","50.00"),
                                    ("population_index","2002","90.00"),
                                    ("rolling_mean","2002","103.33")):
            with self.subTest(name=name,period=period):
                item=next(x for x in p.catalog()["metrics"] if x["id"]=="population."+name)
                result=self.calculate(item["engine_operator"],period)
                self.assertEqual(result["rounded"]["value"],expected)
                self.assertEqual(result["classification"],"synthetic_derived")
                self.assertFalse(result["publication"])

    def test_zero_denominator_gap_and_missing_review_deny(self):
        with self.assertRaisesRegex(ValueError,"Zero or negative denominator"):
            self.calculate("ratio","2004")
        with self.assertRaisesRegex(ValueError,"period absent"):
            self.calculate("rebase","2002",fixture=build_inputs(gap="2001"))
        with self.assertRaises(ValueError):
            self.calculate("difference","2002",approved=False)
        with self.assertRaises(ValueError):
            self.calculate("share","2002",fixture=build_inputs(peer_released="2021-01-01"))


if __name__ == "__main__":
    unittest.main()
