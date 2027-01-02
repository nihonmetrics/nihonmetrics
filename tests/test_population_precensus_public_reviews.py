"""Regression for the exact genuine C/D receipt; no official facts or mock owner attestations."""
from datetime import date
from unittest import TestCase
from unittest.mock import patch

from nihonmetrics import population_precensus_public_reviews as cd
from nihonmetrics import population_precensus_reviews as ab
from nihonmetrics import precensus1872_publication as profile
from nihonmetrics import publication as p, semantic as s
from nihonmetrics import multisource as m, rights


class ExactPrecensusPublicReviewTests(TestCase):
    def setUp(self):
        self.record = dict(dataset_id=cd.DATASET, version=cd.VERSION,
                           manifest_sha256=cd.MANIFEST_SHA)
        self.manifest = dict(semantic_sha256=ab.SEMANTIC_SHA,
                             staging_manifest_sha256=ab.STAGE_SHA)

    def test_exact_distinct_quality_decision(self):
        self.assertEqual(set(cd.QUALITY_REVIEWS), {ab.KEY})
        self.assertEqual(cd.REVIEWED_AT, "2027-01-02T07:03:13.481527Z")
        self.assertEqual(cd.EXPIRES, ab.EXPIRES)
        self.assertEqual(rights.REVIEWS[ab.KEY], ab.RIGHTS_REVIEWS[ab.KEY])
        self.assertEqual(m.PLAN_REVIEWS[ab.KEY], ab.PLAN_REVIEWS[ab.KEY])
        with patch.object(s, "date_today", return_value=date(2027,1,2)):
            review = p.quality(self.record, self.manifest, contract=profile.CONTRACT)
        self.assertEqual(review, cd.QUALITY_REVIEWS[ab.KEY])
        self.assertEqual(review["evidence_url"], cd.EVIDENCE)
        self.assertEqual(review["reviewer"], ab.REVIEWER)

    def test_transfer_tamper_expiry_and_wrong_contract_denied(self):
        with patch.object(s, "date_today", return_value=date(2027,1,2)):
            for change in ({"manifest_sha256":"0"*64}, {"version":"2"},
                           {"dataset_id":"demographics.estimates.archive1920"},
                           {"dataset_id":"demographics.estimates.archive1972"}):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    p.quality(self.record | change,self.manifest,contract=profile.CONTRACT)
            for field in self.manifest:
                with self.assertRaisesRegex(ValueError,"differs from exact candidate"):
                    p.quality(self.record,self.manifest | {field:"0"*64},contract=profile.CONTRACT)
            with self.assertRaisesRegex(ValueError,"differs from exact candidate"):
                p.quality(self.record,self.manifest)
        for when in (date(2027,1,1),date(2027,3,31),date(2027,4,1)):
            with patch.object(s,"date_today",return_value=when), self.assertRaisesRegex(ValueError,"Stale or inconsistent"):
                p.quality(self.record,self.manifest,contract=profile.CONTRACT)

    def test_twelve_bound_language_targets_no_other_language_or_join(self):
        expected = {ab.KEY+(cd.DATASET+suffix,lang) for suffix in
                    ("",".period",".geography",".value",".state",".count") for lang in ("en","ja")}
        self.assertEqual(len(expected),12)
        self.assertEqual(set(cd.TRANSLATION_REVIEWS),expected)
        self.assertEqual({k:v for k,v in s.TRANSLATION_REVIEWS.items() if k[:2]==ab.KEY}, cd.TRANSLATION_REVIEWS)
        for key,review in cd.TRANSLATION_REVIEWS.items():
            self.assertEqual(review,dict(reviewer=ab.REVIEWER,reviewed_at=cd.REVIEWED,
                evidence_url=cd.EVIDENCE,translation_sha256=cd.DISPLAY_DIGESTS[(key[2].removeprefix(cd.DATASET),key[3])]))
            self.assertRegex(review["translation_sha256"],r"^[0-9a-f]{64}$")
        self.assertEqual(cd.DISPLAY_DIGESTS[(".geography","ja")],
                         "81b5124004d4d16a0da11b233fbcd1c9a1be5fb0835dbcfc9a9d55a3a9d3d1fc")
        self.assertEqual(s.JOIN_REVIEWS,{})
        self.assertEqual(profile.POLICY["joins"],[])
        self.assertFalse(profile.POLICY["automatic_comparisons"])
        self.assertEqual(profile.LANGUAGE_POLICY["unreviewed_languages"],["zh","ko"])
