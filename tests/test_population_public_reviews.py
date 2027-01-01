"""Exact receipt regression: metadata pins only, no official facts in core."""
from copy import deepcopy
from datetime import date
import unittest
from unittest.mock import patch

from nihonmetrics import population_public_reviews as r, publication as p, semantic as s

KEY = ("demographics.estimates.total", "1")
MANIFEST = "89a4ba80bd3db5cbb3780109971a1a16b2de1e7f3fcd5317390d5b62b79646a4"
SEMANTIC = "3cf9146e88c3b0dec66ad3de7462ecf7056b9b37595ee8dac7b43c9915ce0c5e"
STAGING = "c6e2374e564288373e572028bbdc1a4bd443805802640f6396d376be05eba8fe"
EVIDENCE = "https://github.com/nihonmetrics/nihonmetrics/issues/13#issuecomment-8268956351"


class ExactPublicReviewTests(unittest.TestCase):
    def setUp(self):
        self.record = dict(dataset_id=KEY[0], version=KEY[1], manifest_sha256=MANIFEST)
        self.manifest = dict(semantic_sha256=SEMANTIC, staging_manifest_sha256=STAGING)

    def test_exact_scope_and_dates(self):
        self.assertEqual({k for k in p.QUALITY_REVIEWS if k[0] == KEY[0]}, {KEY})
        self.assertEqual(r.REVIEWED_AT, "2027-01-01T00:20:04Z")
        with patch.object(s, "date_today", return_value=date(2027,1,1)):
            record = p.quality(self.record, self.manifest)
        self.assertEqual(record["reviewer"], "Amir Hossein Alikhah Mishamandani")
        self.assertEqual(record["evidence_url"], EVIDENCE)
        self.assertEqual((record["reviewed"], record["expires"]), ("2027-01-01", "2027-03-31"))

    def test_changed_manifest_or_semantics_or_staging_denied(self):
        with patch.object(s, "date_today", return_value=date(2027,1,1)):
            with self.assertRaisesRegex(ValueError, "differs from exact candidate"):
                p.quality(self.record | {"manifest_sha256":"0"*64}, self.manifest)
            for field in self.manifest:
                with self.assertRaisesRegex(ValueError, "differs from exact candidate"):
                    p.quality(self.record, self.manifest | {field:"0"*64})
            for changed in ({"dataset_id":"demographics.other"}, {"version":"2"}):
                with self.assertRaisesRegex(ValueError, "No trusted separate"):
                    p.quality(self.record | changed, self.manifest)

    def test_early_expired_review_denied(self):
        for when in (date(2026,12,31), date(2027,3,31), date(2027,4,1)):
            with patch.object(s, "date_today", return_value=when):
                with self.assertRaisesRegex(ValueError, "Stale or inconsistent"):
                    p.quality(self.record, self.manifest)

    def test_only_confirmed_language_payloads(self):
        expected = {KEY+(KEY[0]+suffix,lang) for suffix in
                    ("",".period",".geography",".value",".state",".count") for lang in ("en","ja")}
        self.assertEqual({k for k in s.TRANSLATION_REVIEWS if k[:2] == KEY}, expected)
        self.assertEqual(len(expected), 12)
        for key, record in s.TRANSLATION_REVIEWS.items():
            if key[:2] != KEY:
                continue
            self.assertEqual(record["reviewer"],r.REVIEWER)
            self.assertEqual(record["reviewed_at"],"2027-01-01")
            self.assertEqual(record["evidence_url"],EVIDENCE)
            self.assertRegex(record["translation_sha256"],r"^[0-9a-f]{64}$")
        self.assertEqual(s.TRANSLATION_REVIEWS[KEY+(KEY[0],"en")]["translation_sha256"],
                         "98abeb2708446e6e29afde5c89d1088cd2e9ea2fe9dc490a358f054071fc2e4b")
        self.assertEqual(s.TRANSLATION_REVIEWS[KEY+(KEY[0]+".state","ja")]["translation_sha256"],
                         "0cec09f9dd8ef46b03d44fd6739c4c7d472ab07b9437c876af186ac342e708b1")
        self.assertEqual(s.JOIN_REVIEWS, {})
