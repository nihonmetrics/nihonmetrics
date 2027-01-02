"""Regression for exact real owner scope; no official facts or fake review records."""
from datetime import date
from unittest import TestCase
from unittest.mock import patch
from nihonmetrics import population_history_public_reviews as r, publication as p
from nihonmetrics import population_censusbase2025_public_reviews as censusbase
from nihonmetrics import population_precensus_public_reviews as precensus
from nihonmetrics import population_public_reviews as original, semantic as s
from nihonmetrics import historical_publication as hp, population_history as h

class ExactHistoricalPublicReviews(TestCase):
    def setUp(self):
        self.record = dict(dataset_id=r.DATASET, version=r.VERSION, manifest_sha256=r.MANIFEST_SHA)
        self.manifest = dict(semantic_sha256=r.SEMANTIC_SHA, staging_manifest_sha256=r.STAGE_SHA)

    def test_only_exact_four_quality_scopes_and_dates(self):
        self.assertEqual(p.QUALITY_REVIEWS, original.QUALITY_REVIEWS | r.QUALITY_REVIEWS | censusbase.QUALITY_REVIEWS | precensus.QUALITY_REVIEWS)
        self.assertEqual(set(r.QUALITY_REVIEWS), {r.KEY})
        self.assertEqual(r.REVIEWED_AT, "2027-01-01T07:21:37Z")
        with patch.object(s, "date_today", return_value=date(2027,1,1)):
            review = p.quality(self.record, self.manifest, contract=hp.CONTRACT)
        self.assertEqual(review, r.QUALITY_REVIEWS[r.KEY])
        self.assertEqual((review["reviewed"], review["expires"]), ("2027-01-01","2027-03-31"))
        self.assertEqual(review["evidence_url"], r.EVIDENCE)

    def test_transfer_tamper_and_wrong_profile_denied(self):
        with patch.object(s, "date_today", return_value=date(2027,1,1)):
            for change in ({"manifest_sha256":"0"*64}, {"manifest_sha256":hp.OBSOLETE_MANIFEST_SHA},
                           {"dataset_id":h.DATASET},{"version":"2"}):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    p.quality(self.record | change,self.manifest,contract=hp.CONTRACT)
            for field in self.manifest:
                with self.assertRaisesRegex(ValueError,"differs from exact candidate"):
                    p.quality(self.record,self.manifest | {field:"0"*64},contract=hp.CONTRACT)
            with self.assertRaisesRegex(ValueError,"differs from exact candidate"):
                p.quality(self.record,self.manifest)

    def test_expiry_and_predating_review(self):
        for when in (date(2026,12,31),date(2027,3,31),date(2027,4,1)):
            with patch.object(s,"date_today",return_value=when), self.assertRaisesRegex(ValueError,"Stale or inconsistent"):
                p.quality(self.record,self.manifest,contract=hp.CONTRACT)

    def test_exact_twelve_separate_language_keys(self):
        self.assertEqual(s.TRANSLATION_REVIEWS, original.TRANSLATION_REVIEWS | r.TRANSLATION_REVIEWS | censusbase.TRANSLATION_REVIEWS | precensus.TRANSLATION_REVIEWS)
        expected = {r.KEY+(r.DATASET+suffix,lang) for suffix in
                    ("",".period",".geography",".value",".state",".count") for lang in ("en","ja")}
        self.assertEqual(set(r.TRANSLATION_REVIEWS),expected)
        self.assertEqual(len(expected),12)
        for key, review in r.TRANSLATION_REVIEWS.items():
            self.assertEqual(review,dict(reviewer=r.REVIEWER,reviewed_at=r.REVIEWED,
                evidence_url=r.EVIDENCE,translation_sha256=r.DISPLAY_DIGESTS[(key[2].removeprefix(r.DATASET),key[3])]))
            self.assertRegex(review["translation_sha256"],r"^[0-9a-f]{64}$")
        self.assertEqual(r.DISPLAY_DIGESTS[(".geography","ja")],
                         "604c1dda6722d74fcd50dfd9b620036fe53534710db2a3723cf0bda594741a50")
        self.assertEqual(s.JOIN_REVIEWS,{})
