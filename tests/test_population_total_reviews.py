"""Metadata-only tests of the exact actual #16 reviews; no source values or raw data.

Clock control tests historical validity reproducibly after expiry. The actual
validator uses the unchanged real UTC clock; no test approves new evidence.
"""
from copy import deepcopy
from datetime import date, datetime, timezone
import unittest
from unittest.mock import patch

from nihonmetrics import federation as f, multisource as m, population_totals as p, rights, semantic as s
from nihonmetrics import population_total_reviews as reviewed

KEY = ("demographics.estimates.total", "1")
SCOPE_HASHES = {
    "000032191042": "a19c5f2893d0938059bf924ac42d46dbc8ca5c1b79b110ccfbcd4cedbd3f5136",
    "000040045487": "69e10ec6e9a38260d2b0aaf658be6b061e8f3fbcd8da90a41fc0f545a8b38967",
    "000040166025": "c53f85fa10c584e857f3591433402264788143c7beb0b2d935deac6c525a228a",
    "000040268910": "c2ed90426eeb99b316b45d29cbddff10c948a363b0e0b537648bfd5fddf96a23",
}
MANIFEST_SHA = "c6e2374e564288373e572028bbdc1a4bd443805802640f6396d376be05eba8fe"
SEMANTIC_SHA = "3cf9146e88c3b0dec66ad3de7462ecf7056b9b37595ee8dac7b43c9915ce0c5e"
REVIEW_DATE = date(2026, 12, 31)
EXPIRY = date(2027, 3, 31)


class ReviewClock(datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, 31, 23, 16, 24, tzinfo=timezone.utc).astimezone(tz)


class ExactPopulationReviewTests(unittest.TestCase):
    def setUp(self):
        self.scopes = deepcopy(reviewed.RIGHTS_SCOPES)
        self.request = {"dataset_id": KEY[0], "version": KEY[1], "sources": self.scopes}
        self.entry = {"classification": "official_candidate", "sources": [
            {"id": ident, "rights_scope_sha256": SCOPE_HASHES[ident], **{
                k: scope[k] for k in ("publisher", "table_id", "source_url", "revision",
                                        "released", "retrieved", "snapshot_sha256")
            }}
            for ident, scope in self.scopes.items()
        ]}
        self.manifest = {"dataset_id": KEY[0], "version": KEY[1], "rights": self.request,
                         "raw": {i: {} for i in SCOPE_HASHES}}
        self.record = {"dataset_id": KEY[0], "version": KEY[1], "manifest_sha256": MANIFEST_SHA,
                       "semantic_sha256": SEMANTIC_SHA}

    def test_exact_four_scopes_and_two_decisions_remain_unchanged(self):
        self.assertEqual(set(rights.REVIEWS), {KEY, ("demographics.estimates.historical", "1"), ("demographics.estimates.historical.jacorrected", "1"), ("demographics.estimates.archive1920", "1"), ("demographics.estimates.censusbase2025", "1"), ("demographics.estimates.precensus1872", "1")})
        self.assertEqual(set(m.PLAN_REVIEWS), {KEY, ("demographics.estimates.historical", "1"), ("demographics.estimates.historical.jacorrected", "1"), ("demographics.estimates.archive1920", "1"), ("demographics.estimates.censusbase2025", "1"), ("demographics.estimates.precensus1872", "1")})
        self.assertEqual(set(rights.REVIEWS[KEY]), set(SCOPE_HASHES))
        for ident, decision in rights.REVIEWS[KEY].items():
            with self.subTest(source=ident):
                self.assertEqual(s.digest(decision["scope"]), SCOPE_HASHES[ident])
                self.assertEqual(decision["scope"], self.scopes[ident])
                self.assertEqual(decision["reviewer"], reviewed.REVIEWER)
                self.assertEqual(decision["evidence_url"], reviewed.EVIDENCE_URL)
                self.assertEqual((decision["reviewed"], decision["expires"]),
                                 (str(REVIEW_DATE), str(EXPIRY)))
                rights.check_source(self.scopes[ident], decision, REVIEW_DATE)
        self.assertEqual(m.PLAN_REVIEWS[KEY]["manifest_sha256"], MANIFEST_SHA)
        self.assertEqual(m.PLAN_REVIEWS[KEY]["semantic_sha256"], SEMANTIC_SHA)
        self.assertEqual(m.PLAN_REVIEWS[KEY]["reviewer"], reviewed.REVIEWER)
        self.assertEqual(m.PLAN_REVIEWS[KEY]["evidence_url"], reviewed.EVIDENCE_URL)
        self.assertEqual((m.PLAN_REVIEWS[KEY]["reviewed"], m.PLAN_REVIEWS[KEY]["expires"]),
                         (str(REVIEW_DATE), str(EXPIRY)))

    def test_exact_scoped_rights_preflight(self):
        # Clock only is frozen; actual checked-in decisions are untouched.
        with patch.object(rights, "datetime", ReviewClock):
            rights.check_rights(self.request)
            self.assertEqual(set(m.source_rights(self.manifest, self.entry)), set(SCOPE_HASHES))

    def test_every_scope_bound_to_pinned_decoder_and_single_period(self):
        pinned = {e.file_id: e for e in p.EDITIONS if e.file_id in SCOPE_HASHES}
        for ident, scope in self.scopes.items():
            edition = pinned[ident]
            coverage = f.parse(scope["coverage"])
            self.assertEqual(scope["snapshot_sha256"], edition.sha256)
            self.assertEqual(scope["terms_sha256"], p.TERMS_SHA)
            self.assertEqual(scope["revision"], edition.revision)
            self.assertEqual(scope["retrieved"], edition.retrieved)
            self.assertEqual(scope["released"], edition.released)
            self.assertEqual(coverage["coverage"]["earliest"], str(edition.first))
            self.assertEqual(coverage["coverage"]["latest"], str(edition.last))
            self.assertEqual(coverage["adapter"], edition.adapter)
            self.assertEqual(scope["route"], "download")
            self.assertIsNone(scope["api_credit"])
            self.assertIn("第１表!K10", scope["transformation"])
            self.assertEqual(coverage["units"][p.INDICATOR],
                             {"source_unit": "thousand_person", "factor": 1000})
        self.assertEqual(set(pinned), set(SCOPE_HASHES))

    def test_changed_scope_at_any_source_denied(self):
        with patch.object(rights, "datetime", ReviewClock):
            for ident in self.scopes:
                for key, changed in (("snapshot_sha256", "0"*64), ("terms_sha256", "0"*64),
                                     ("coverage", "{}"), ("revision", "other"),
                                     ("citation", "changed"), ("transformation", "whole workbook")):
                    with self.subTest(ident=ident, key=key):
                        request = deepcopy(self.request)
                        request["sources"][ident][key] = changed
                        with self.assertRaisesRegex(ValueError, "audited scope"):
                            rights.check_rights(request)

    def test_missing_added_historical_or_different_version_denied(self):
        for req in (
            dict(self.request, sources={}),
            dict(self.request, version="2"),
            dict(self.request, dataset_id="demographics.population-estimates"),
            dict(self.request, sources={i: v for i, v in self.scopes.items() if i != "000032191042"}),
            dict(self.request, sources=dict(self.scopes, **{"000000090261": {}})),
        ):
            with self.assertRaisesRegex(ValueError, "No exact audited source inventory"):
                rights.check_rights(req)

    def test_semantic_rights_scope_pin_denied(self):
        entry = deepcopy(self.entry)
        entry["sources"][0]["rights_scope_sha256"] = "0"*64
        with patch.object(rights, "datetime", ReviewClock):
            with self.assertRaisesRegex(ValueError, "Semantic source/rights scope mismatch"):
                m.source_rights(self.manifest, entry)

    def test_actual_plan_record_at_review_date(self):
        with patch.object(s, "date_today", return_value=REVIEW_DATE):
            self.assertEqual(m.plan_review(self.record, {}, self.entry), s.digest(m.PLAN_REVIEWS[KEY]))

    def test_plan_repin_or_other_release_denied(self):
        with patch.object(s, "date_today", return_value=REVIEW_DATE):
            for changed in ({"manifest_sha256": "0"*64}, {"semantic_sha256": "0"*64}):
                with self.assertRaisesRegex(ValueError, "Changed or incomplete staging plan review"):
                    m.plan_review(self.record | changed, {}, self.entry)
            with self.assertRaisesRegex(ValueError, "No trusted exact staging plan review"):
                m.plan_review(self.record | {"version": "2"}, {}, self.entry)
            with self.assertRaisesRegex(ValueError, "Changed or incomplete staging plan review"):
                m.plan_review(self.record, {}, dict(self.entry, classification="synthetic"))

    def test_expiry_utc_and_early_review_fail_closed(self):
        self.assertEqual((EXPIRY-REVIEW_DATE).days, 90)
        for when in (date(2026, 12, 30), EXPIRY, date(2027, 4, 1)):
            for ident, scope in self.scopes.items():
                with self.assertRaisesRegex(ValueError, "Stale or inconsistent review dates"):
                    rights.check_source(scope, rights.REVIEWS[KEY][ident], when)
            with patch.object(s, "date_today", return_value=when):
                with self.assertRaisesRegex(ValueError, "Expired or inconsistent staging plan review"):
                    m.plan_review(self.record, {}, self.entry)

    def test_no_other_translation_or_join_review_granted(self):
        self.assertEqual(sum(k[:2] == KEY for k in s.TRANSLATION_REVIEWS), 12)
        self.assertEqual({(ds,v) for ds,v,_,_ in s.TRANSLATION_REVIEWS if ds == KEY[0]}, {KEY})
        self.assertEqual({lang for _,_,_,lang in s.TRANSLATION_REVIEWS}, {"en", "ja"})
        self.assertEqual(s.JOIN_REVIEWS, {})
        self.assertEqual(m.DEPENDENCIES["joins"], [])
        self.assertFalse(m.VerifiedStaging.__dataclass_fields__["publication"].default)


if __name__ == "__main__":
    unittest.main()
