"""Exact metadata-only A/B review tests. No official observation values."""
from copy import deepcopy
from datetime import date, datetime, timezone
from unittest import TestCase
from unittest.mock import patch

from nihonmetrics import federation as f, historical_publication as hp, multisource as m
from nihonmetrics import population_history as h, population_history_localization as loc
from nihonmetrics import population_history_reviews as previous, population_history_correction_reviews as review
from nihonmetrics import publication as p, rights, semantic as s

KEY = (loc.DATASET, "1")
OLD = (h.DATASET, "1")
AT = date(2027, 1, 1)
SCOPE = "4ab62852c33006dc20ad099063daeb65f47c8710130be16e25716d9101c3469f"


class ReviewClock(datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2027, 1, 1, 4, 33, 55, tzinfo=timezone.utc).astimezone(tz)


class ExactCorrectedReviews(TestCase):
    def setUp(self):
        self.scope = deepcopy(review.RIGHTS_SCOPE)
        self.request = dict(dataset_id=KEY[0], version=KEY[1], sources={h.SOURCE:self.scope})
        self.record = dict(dataset_id=KEY[0], version=KEY[1],
            manifest_sha256="1b040844be73ae1b1262bda86bb5bc3726d7d3c8afad1d50ab4eb02c06b0428a",
            semantic_sha256="9843a15aaf7a81d12e3a74cbf82f50812692566125239a0a3c2b00d9ce788456")
        self.entry = dict(classification="official_candidate", sources=[
            dict(id=h.SOURCE, rights_scope_sha256=SCOPE, **{k:self.scope[k] for k in
            ("publisher","table_id","source_url","revision","released","retrieved","snapshot_sha256")})])
        self.manifest = dict(dataset_id=KEY[0],version=KEY[1],rights=self.request,raw={h.SOURCE:{}})
        self.addCleanup(patch.stopall)
        patch.object(rights,"datetime",ReviewClock).start()
        patch.object(s,"date_today",return_value=AT).start()

    def test_actual_exact_new_decisions_separate_from_prior(self):
        self.assertEqual(s.digest(self.scope), SCOPE)
        self.assertEqual(set(rights.REVIEWS[KEY]), {h.SOURCE})
        self.assertEqual(rights.REVIEWS[KEY][h.SOURCE]["scope"], self.scope)
        self.assertEqual({k for k in self.scope if self.scope[k]!=previous.RIGHTS_SCOPE[k]},{"coverage"})
        self.assertEqual(rights.REVIEWS[OLD],previous.RIGHTS_REVIEWS[OLD])
        self.assertEqual(m.PLAN_REVIEWS[OLD],previous.PLAN_REVIEWS[OLD])
        for item in (rights.REVIEWS[KEY][h.SOURCE],m.PLAN_REVIEWS[KEY]):
            self.assertEqual(item["reviewer"],"AmirHosseinAlikhahMishamandani")
            self.assertEqual(item["evidence_url"],"https://github.com/nihonmetrics/nihonmetrics/issues/16#issuecomment-8275039144")
            self.assertEqual((item["reviewed"],item["expires"]),("2027-01-01","2027-03-31"))
        rights.check_rights(self.request)
        self.assertEqual(set(m.source_rights(self.manifest,self.entry)),{h.SOURCE})
        self.assertEqual(m.plan_review(self.record,self.manifest,self.entry),s.digest(m.PLAN_REVIEWS[KEY]))

    def test_corrected_japanese_exact_meaning_and_binding(self):
        scope=f.parse(self.scope["coverage"])
        self.assertEqual(scope["adapter"],loc.ADAPTER)
        self.assertEqual(scope["units"],{loc.INDICATOR:dict(source_unit="thousand_person",factor=1000)})
        geo=next(x for x in scope["interpretation"]["canonical_meaning"]["fields"] if x["role"]=="geography")
        self.assertEqual(geo["definition_ja"],loc.NEW_JA)
        self.assertEqual(geo["id"],loc.DATASET+".geography")
        self.assertEqual(scope["coverage"]["earliest"],"2000")
        self.assertEqual(scope["coverage"]["latest"],"2024")
        self.assertEqual(scope["coverage"]["gaps"],[])
        self.assertEqual([x["period"] for x in scope["coverage"]["breaks"]],
                         [str(y) for b in h.BENCHMARKS for y in (b,b+1)])
        bound=hp.binding(*KEY)
        self.assertEqual((bound.dataset,bound.indicator,bound.adapter), (loc.DATASET,loc.INDICATOR,loc.ADAPTER))
        self.assertEqual((bound.stage_sha,bound.semantic_sha,bound.mapping_sha),
            (self.record["manifest_sha256"],self.record["semantic_sha256"],
             "bcc3aa685b9715fa16d8f18a95fc5b345b52a6f99a12357f409ae244a6098045"))
        self.assertNotEqual(hp.binding(*OLD),bound)

    def test_scope_and_plan_identity_cannot_be_transferred(self):
        for key in (OLD,(loc.DATASET,"2"),("demographics.estimates.total","1")):
            with self.assertRaises(ValueError):
                rights.check_rights(self.request | dict(dataset_id=key[0],version=key[1]))
            with self.assertRaises(ValueError):
                m.plan_review(self.record | dict(dataset_id=key[0],version=key[1]),self.manifest,self.entry)
        for field in rights.SCOPE:
            request=deepcopy(self.request)
            request["sources"][h.SOURCE][field]="tampered"
            with self.subTest(field=field), self.assertRaises(ValueError):
                rights.check_rights(request)
        for field in ("semantic_sha256","manifest_sha256"):
            with self.assertRaisesRegex(ValueError,"Changed or incomplete"):
                m.plan_review(self.record | {field:"0"*64},self.manifest,self.entry)
        changed=deepcopy(self.entry)
        changed["sources"][0]["rights_scope_sha256"]=s.digest(previous.RIGHTS_SCOPE)
        with self.assertRaisesRegex(ValueError,"Semantic source/rights scope mismatch"):
            m.source_rights(self.manifest,changed)

    def test_expiry_and_no_c_d_or_comparability_authority(self):
        for when in (date(2026,12,31),date(2027,3,31)):
            with self.assertRaisesRegex(ValueError,"Stale or inconsistent"):
                rights.check_source(self.scope,rights.REVIEWS[KEY][h.SOURCE],when)
            with patch.object(s,"date_today",return_value=when), self.assertRaisesRegex(ValueError,"Expired"):
                m.plan_review(self.record,self.manifest,self.entry)
        self.assertNotIn(KEY,p.QUALITY_REVIEWS)
        self.assertFalse(any(k[:2]==KEY for k in s.TRANSLATION_REVIEWS))
        self.assertEqual(s.JOIN_REVIEWS,{})
        self.assertFalse(m.VerifiedStaging.__dataclass_fields__["publication"].default)
        with self.assertRaisesRegex(ValueError,"No trusted separate public release quality"):
            p.quality(self.record,{},contract=hp.CONTRACT)
