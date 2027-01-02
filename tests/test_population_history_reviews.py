"""Exact historical A/B scope tests; metadata only, no population values.

Only clocks are frozen for date-sensitive contract tests. The actual private
bundle is replayed separately with the actual UTC clock and immutable bytes.
"""
from copy import deepcopy
from datetime import date, datetime, timezone
import unittest
from unittest.mock import patch

from nihonmetrics import federation as f, multisource as m, population_history as h
from nihonmetrics import population_history_reviews as reviewed, publication, rights, semantic as s

KEY = ("demographics.estimates.historical", "1")
V1 = ("demographics.estimates.total", "1")
SOURCE = "bureau-2024np-table2"
SCOPE_SHA = "ec53fe56407afca61f5edb6165c2083b64f5c5980b5ae6d40bbfa990ffe7bbf1"
MANIFEST_SHA = "e787b60f49db42241bbd84ab7bc00d2a04e0bfd0dc809581ea7d9d136a4315f2"
SEMANTIC_SHA = "6f6db1e1a6bad0185099c96a073a75f5fb50c8ab69ff30c1aa2670d484975bcf"
REVIEW_DATE = date(2027, 1, 1)
EXPIRY = date(2027, 3, 31)


class ReviewClock(datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2027, 1, 1, 2, 25, 2, tzinfo=timezone.utc).astimezone(tz)


class ExactHistoricalReviews(unittest.TestCase):
    def setUp(self):
        self.scope = deepcopy(reviewed.RIGHTS_SCOPE)
        self.request = dict(dataset_id=KEY[0], version=KEY[1], sources={SOURCE: self.scope})
        self.entry = dict(classification="official_candidate", sources=[
            dict(id=SOURCE, rights_scope_sha256=SCOPE_SHA, **{
                k: self.scope[k] for k in ("publisher", "table_id", "source_url", "revision",
                                           "released", "retrieved", "snapshot_sha256")})])
        self.manifest = dict(dataset_id=KEY[0], version=KEY[1], rights=self.request, raw={SOURCE: {}})
        self.record = dict(dataset_id=KEY[0], version=KEY[1],
                           manifest_sha256=MANIFEST_SHA, semantic_sha256=SEMANTIC_SHA)

    def test_distinct_exact_named_review_records(self):
        self.assertEqual(set(rights.REVIEWS), {KEY, V1, ("demographics.estimates.historical.jacorrected", "1"), ("demographics.estimates.archive1920", "1"), ("demographics.estimates.censusbase2025", "1"), ("demographics.estimates.precensus1872", "1")})
        self.assertEqual(set(m.PLAN_REVIEWS), {KEY, V1, ("demographics.estimates.historical.jacorrected", "1"), ("demographics.estimates.archive1920", "1"), ("demographics.estimates.censusbase2025", "1"), ("demographics.estimates.precensus1872", "1")})
        self.assertEqual(set(rights.REVIEWS[KEY]), {SOURCE})
        decision = rights.REVIEWS[KEY][SOURCE]
        self.assertEqual(s.digest(decision["scope"]), SCOPE_SHA)
        self.assertEqual(decision["scope"], self.scope)
        plan = m.PLAN_REVIEWS[KEY]
        self.assertEqual((plan["manifest_sha256"], plan["semantic_sha256"]), (MANIFEST_SHA, SEMANTIC_SHA))
        for item in (decision, plan):
            self.assertEqual(item["reviewer"], "Amir Hossein Alikhah Mishamandani")
            self.assertEqual(item["evidence_url"],
                             "https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8271125244")
            self.assertEqual((item["reviewed"], item["expires"]), (str(REVIEW_DATE), str(EXPIRY)))
        self.assertNotEqual(m.PLAN_REVIEWS[V1]["manifest_sha256"], MANIFEST_SHA)

    def test_actual_metadata_at_review_date(self):
        with patch.object(rights, "datetime", ReviewClock), patch.object(s, "date_today", return_value=REVIEW_DATE):
            rights.check_rights(self.request)
            self.assertEqual(set(m.source_rights(self.manifest, self.entry)), {SOURCE})
            self.assertEqual(m.plan_review(self.record, self.manifest, self.entry), s.digest(m.PLAN_REVIEWS[KEY]))

    def test_historical_scope_pins_and_explicit_boundaries(self):
        self.assertEqual(self.scope["source_url"], h.URL)
        self.assertEqual(self.scope["snapshot_sha256"], h.SHA)
        self.assertEqual(self.scope["terms_sha256"], h.p.BUREAU_TERMS_SHA)
        self.assertEqual(self.scope["released"], h.RELEASED)
        self.assertEqual(self.scope["retrieved"], h.RETRIEVED)
        self.assertEqual(self.scope["revision"], h.REVISION)
        self.assertEqual(self.scope["license"], "PDL-1.0")
        self.assertEqual(self.scope["route"], "download")
        self.assertIsNone(self.scope["api_credit"])
        coverage = f.parse(self.scope["coverage"])
        self.assertEqual(coverage["adapter"], h.ADAPTER)
        self.assertEqual(coverage["coverage"]["earliest"], "2000")
        self.assertEqual(coverage["coverage"]["latest"], "2024")
        self.assertEqual(coverage["coverage"]["gaps"], [])
        self.assertEqual(coverage["series_gaps"], [])
        self.assertEqual([b["period"] for b in coverage["coverage"]["breaks"]],
                         [str(y) for b in h.BENCHMARKS for y in (b, b+1)])
        self.assertEqual(coverage["units"][h.INDICATOR], {"source_unit": "thousand_person", "factor": 1000})

    def test_exact_scope_changes_denied(self):
        with patch.object(rights, "datetime", ReviewClock):
            for field in rights.SCOPE:
                with self.subTest(field=field):
                    candidate = deepcopy(self.request)
                    candidate["sources"][SOURCE][field] = "different"
                    with self.assertRaises(ValueError):
                        rights.check_rights(candidate)
            for mutation in (lambda cov: cov["coverage"]["breaks"].pop(),
                             lambda cov: cov["coverage"].update(earliest="1999"),
                             lambda cov: cov["coverage"].update(latest="2025"),
                             lambda cov: cov["units"][h.INDICATOR].update(factor=1)):
                cov = f.parse(self.scope["coverage"])
                mutation(cov)
                candidate = deepcopy(self.request)
                candidate["sources"][SOURCE]["coverage"] = f.json_bytes(cov).decode().rstrip("\n")
                with self.assertRaisesRegex(ValueError, "audited scope"):
                    rights.check_rights(candidate)

    def test_missing_extra_other_source_or_version_denied(self):
        for request in (self.request | {"sources": {}},
                        self.request | {"version": "2"},
                        self.request | {"dataset_id": V1[0]},
                        self.request | {"sources": {SOURCE: self.scope, "another-source": self.scope}},
                        self.request | {"sources": {"different-source": self.scope}}):
            with self.assertRaisesRegex(ValueError, "No exact audited source inventory"):
                rights.check_rights(request)
        changed = deepcopy(self.entry)
        changed["sources"][0]["rights_scope_sha256"] = "0"*64
        with patch.object(rights, "datetime", ReviewClock):
            with self.assertRaisesRegex(ValueError, "Semantic source/rights scope mismatch"):
                m.source_rights(self.manifest, changed)

    def test_exact_plan_pins_not_reusable(self):
        with patch.object(s, "date_today", return_value=REVIEW_DATE):
            for patch_record in ({"manifest_sha256": "0"*64}, {"semantic_sha256": "0"*64},
                                 {"dataset_id": V1[0]}):
                with self.assertRaisesRegex(ValueError, "Changed or incomplete staging plan"):
                    m.plan_review(self.record | patch_record, self.manifest, self.entry)
            with self.assertRaisesRegex(ValueError, "No trusted exact"):
                m.plan_review(self.record | {"version": "2"}, self.manifest, self.entry)
            with self.assertRaisesRegex(ValueError, "Changed or incomplete"):
                m.plan_review(self.record, self.manifest, self.entry | {"classification": "synthetic"})

    def test_expiry_and_early_date_fail_closed(self):
        decision = rights.REVIEWS[KEY][SOURCE]
        for when in (date(2026, 12, 31), EXPIRY, date(2027, 4, 1)):
            with self.subTest(when=when):
                with self.assertRaisesRegex(ValueError, "Stale or inconsistent"):
                    rights.check_source(self.scope, decision, when)
                with patch.object(s, "date_today", return_value=when):
                    with self.assertRaisesRegex(ValueError, "Expired or inconsistent"):
                        m.plan_review(self.record, self.manifest, self.entry)

    def test_no_historical_public_quality_display_or_join_authority(self):
        self.assertNotIn(KEY, publication.QUALITY_REVIEWS)
        self.assertIn(V1, publication.QUALITY_REVIEWS)
        self.assertFalse(any(key[:2] == KEY for key in s.TRANSLATION_REVIEWS))
        self.assertIn(V1, {key[:2] for key in s.TRANSLATION_REVIEWS})
        self.assertEqual(s.JOIN_REVIEWS, {})
        self.assertEqual(m.DEPENDENCIES["joins"], [])
        self.assertFalse(m.VerifiedStaging.__dataclass_fields__["publication"].default)
        with self.assertRaisesRegex(ValueError, "No trusted separate public release quality review"):
            publication.quality(self.record, {})
        # Synthetic terms replacement for metadata-only structure; never approval.
        dummy = b"fictional terms"
        with patch.object(h.p, "BUREAU_TERMS_SHA", f.digest(dummy)):
            entry, _, inventory, _, _ = h.make_plan(dummy)
        with self.assertRaisesRegex(ValueError, "internal methodology"):
            publication.profile(entry, dict(version="1", previous_sha256=None, overlaps={}, coverage=inventory))
        with self.assertRaisesRegex(ValueError, "Missing or invalid trusted translation review"):
            publication.verified_display(entry)


if __name__ == "__main__":
    unittest.main()
