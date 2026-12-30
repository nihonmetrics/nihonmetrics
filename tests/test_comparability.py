"""Test public policy with only fictional source snapshots and review doubles."""
from copy import deepcopy
from datetime import timedelta
import unittest
from unittest.mock import patch

from nihonmetrics import comparability as c, federation as f, observations as o, semantic as s
from tests.comparability_fixture import LEFT, PEER, bound_fixture, bound_batch, selected, request, evidence, verify_reference
from tests.observations_fixture import make_fixture, repin


class BoundComparabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = bound_fixture()

    def setUp(self):
        self.sem, self.registry, self.blobs, self.rights = deepcopy(self.fixture)
        self.addCleanup(patch.stopall)
        patch("nihonmetrics.rights.REVIEWS",self.rights).start()
        self.left,self.lr = self.batch(LEFT)
        self.right,self.rr = self.batch(PEER)
        self.req = request(selected(self.lr,"1998"),selected(self.rr,"1998"),"join")

    def batch(self,dataset,version="1"):
        return bound_batch(self.sem,self.registry,self.blobs,dataset,version)

    def evaluate(self,req=None,left=None,right=None,review=None,approve=True):
        req = self.req if req is None else req
        reviews = {s.digest(req):evidence(req) if review is None else review} if approve else {}
        with patch.object(c,"COMPARISON_REVIEWS",reviews):
            return c.evaluate(req,self.sem,left or self.left,right or self.right,
                              release_registry=self.registry,reader=self.blobs.__getitem__)

    def deny(self,message,**kwargs):
        with self.assertRaisesRegex(ValueError,message):
            self.evaluate(**kwargs)

    def test_exact_cross_domain_pair_is_not_publication_or_arithmetic(self):
        result = self.evaluate()
        self.assertEqual(result,self.evaluate())
        self.assertEqual(result["left"]["integer_value"],1)
        self.assertEqual(result["right"]["integer_value"],17)
        self.assertEqual(result["operation"],"join")
        self.assertEqual(result["request_sha256"],s.digest(self.req))
        self.assertEqual(result["review_sha256"],s.digest(evidence(self.req)))
        self.assertFalse(result["publication"])
        self.assertEqual(result["left"]["manifest_sha256"],self.req["left"]["manifest_sha256"])
        self.assertEqual(result["right"]["manifest_sha256"],self.req["right"]["manifest_sha256"])
        self.assertEqual(c.COMPARISON_REVIEWS,{})

    def test_temporal_true_zero_and_compressed_inputs(self):
        req = request(selected(self.lr,"1998"),selected(self.lr,"1999"))
        result = self.evaluate(req,right=self.left)
        self.assertEqual(result["right"]["integer_value"],0)
        self.assertEqual(result["right"]["state"],"observed")
        for fmt in f.FORMATS:
            recovered = o.decode(o.encode(self.lr,fmt),fmt)
            self.assertEqual(selected(recovered,"1999"),req["right"])

    def test_missing_trusted_review(self):
        self.deny("No trusted exact",approve=False)

    def test_legacy_semantic_review_cannot_authorize_pair(self):
        with patch.object(s,"JOIN_REVIEWS",{("not","a","pair"):{"status":"approved"}}):
            self.deny("No trusted exact",approve=False)

    def test_reverse_pair_requires_separate_review(self):
        reverse = request(self.req["right"],self.req["left"],"join")
        with patch.object(c,"COMPARISON_REVIEWS",{s.digest(self.req):evidence(self.req)}):
            with self.assertRaisesRegex(ValueError,"No trusted exact"):
                c.evaluate(reverse,self.sem,self.right,self.left,release_registry=self.registry,reader=self.blobs.__getitem__)

    def test_wrong_observation_same_semantics_not_covered_by_review(self):
        req = request(selected(self.lr,"1999"),selected(self.rr,"1999"),"join")
        with patch.object(c,"COMPARISON_REVIEWS",{s.digest(self.req):evidence(self.req)}):
            with self.assertRaisesRegex(ValueError,"No trusted exact"):
                c.evaluate(req,self.sem,self.left,self.right,release_registry=self.registry,reader=self.blobs.__getitem__)

    def test_expired_review(self):
        review = evidence(self.req)
        review["expires"] = str(s.date_today())
        self.deny("Stale",review=review)

    def test_future_or_pre_retrieval_review(self):
        for day in (s.date_today()+timedelta(days=1),s.date_today().replace(year=2019)):
            with self.subTest(day=day):
                review = evidence(self.req)
                review["reviewed"] = str(day)
                self.deny("Stale",review=review)

    def test_review_must_bind_exact_request(self):
        review = evidence(self.req)
        review["request_sha256"] = "0"*64
        self.deny("Incomplete",review=review)

    def test_unapproved_or_real_review_status(self):
        for field,value in (("status","pending"),("classification","official"),
                            ("rationale",""),("reviewer",""),("evidence_url","https://example.com/review"),
                            ("contract","2.0.0")):
            with self.subTest(field=field):
                review = evidence(self.req)
                review[field] = value
                self.deny("Incomplete|fictional",review=review)

    def test_missing_review_evidence_field(self):
        review=evidence(self.req)
        del review["rationale"]
        self.deny("Missing or unexpected",review=review)

    def test_unknown_request_keys_or_unsupported_operations(self):
        for req in (self.req|{"conversion":"thousands"},self.req|{"interpolation":"linear"},
                    self.req|{"review":evidence(self.req)}, self.req|{"operation":"aggregate"},
                    self.req|{"alignment":"nearest"},self.req|{"contract":"2.0.0"},
                    self.req|{"scope":"official"}):
            with self.subTest(req=list(req)):
                self.deny("Missing or unexpected|Unsupported comparison",req=req)

    def test_missing_or_forged_endpoint_pins(self):
        fields = ("semantic_sha256","manifest_sha256","mapping_sha256","snapshot_sha256",
                  "rights_scope_sha256","batch_sha256","vintage_id","observation_id")
        for key in fields:
            with self.subTest(key=key):
                req=deepcopy(self.req); req["left"][key]="f"*64
                self.deny("pin mismatch|Observation selector",req=req)
        req=deepcopy(self.req); del req["left"]["semantic_version"]
        self.deny("Missing or unexpected",req=req)

    def test_wrong_semantic_version_and_source_revision(self):
        for key,value in (("semantic_version","2"),("semantic_schema_version","2.1.0"),
                          ("source_revision","unknown"),("source_id","unknown"),("indicator_id","unknown")):
            with self.subTest(key=key):
                req=deepcopy(self.req); req["left"][key]=value
                self.deny("pin mismatch",req=req)

    def test_data_version_and_manifest_conflicts(self):
        req=deepcopy(self.req); req["left"]["data_version"]="2"
        self.deny("Profile does not bind",req=req)
        req["left"]["data_version"]="99"
        self.deny("Missing or mismatched",req=req)

    def test_no_bound_to_staging_downgrade_or_raw_bypass(self):
        req=deepcopy(self.req); req["left"]["manifest_sha256"]=None
        self.deny("Mixed or missing",req=req)
        self.deny("Bound requests",left=c.BatchInput(self.left.profile,b"not trusted"))

    def test_unapproved_rights_after_comparison_review(self):
        del self.rights[(PEER,"1")]
        self.deny("No exact audited")

    def test_stale_rights_after_comparison_review(self):
        self.rights[(PEER,"1")]["archive"]["expires"]=str(s.date_today())
        self.deny("Stale or inconsistent")

    def test_changed_artifact_or_raw_source_bytes(self):
        base=next(r["base_uri"] for r in self.registry["releases"] if r["dataset_id"]==PEER)
        for url in (base+"raw-snapshot.json",base+"raw-terms.txt",next(u for u in self.blobs if
                     u.startswith(base) and u.endswith(".parquet")),base+"manifest.json"):
            with self.subTest(url=url),patch.dict(self.blobs,{url:b"tampered"}):
                self.deny("checksum mismatch|Checksum mismatch")

    def test_missing_semantic_binding(self):
        self.sem["bindings"].pop()
        self.deny("Incomplete or mismatched semantic release inventory")

    def test_cross_series_join_must_match_period(self):
        req=request(selected(self.lr,"1998"),selected(self.rr,"1999"),"join")
        self.deny("exact geography and period",req=req)

    def test_cross_series_join_must_match_point_reference(self):
        profile=deepcopy(self.right.profile)
        profile["periods"]["1998"]["reference"]="1998-01-01"
        rows=o.normalize_bound_release(self.registry,self.sem,PEER,"1",self.blobs.__getitem__,profile)
        req=request(selected(self.lr,"1998"),selected(rows,"1998"),"join")
        self.deny("exact geography and period",req=req,right=c.BatchInput(profile))

    def test_same_dataset_revision_cannot_join(self):
        other,rows=self.batch(LEFT,"2")
        req=request(selected(self.lr,"1998"),selected(rows,"1998"),"join")
        self.deny("Distinct bound datasets",req=req,right=other)

    def test_temporal_mixed_vintage_cannot_compare(self):
        other,rows=self.batch(LEFT,"2")
        req=request(selected(self.lr,"1998"),selected(rows,"1999"))
        self.deny("same series, mapping and release vintage",req=req,right=other)

    def test_cross_dataset_temporal_not_join(self):
        req=request(selected(self.lr,"1998"),selected(self.rr,"1999"))
        self.deny("same series, mapping and release vintage",req=req)

    def test_temporal_gap(self):
        req=request(selected(self.lr,"1998"),selected(self.lr,"2002"))
        self.deny("Coverage gap",req=req,right=self.left)

    def test_suppression_denies_join_and_temporal(self):
        req=request(selected(self.lr,"2001"),selected(self.rr,"2001"),"join")
        self.deny("Only observed",req=req)
        req=request(selected(self.lr,"1999"),selected(self.lr,"2001"))
        self.deny("Only observed",req=req,right=self.left)

    def test_temporal_same_or_reverse_period(self):
        for a,b in (("1998","1998"),("1999","1998")):
            req=request(selected(self.lr,a),selected(self.lr,b))
            self.deny("must increase",req=req,right=self.left)

    def test_different_population_scope_or_methodology_with_same_label(self):
        item=next(e for e in self.sem["entries"] if e["dataset_id"]==PEER)
        binding=next(b for b in self.sem["bindings"] if b["dataset_id"]==PEER)
        measure=item["indicators"][0]["measure"]
        for key,value in (("population_id","mock.population.other"),("population_definition_ja","架空の別集団。"),
                          ("methodology_id","mock.method.other"),("methodology_ja","架空の別集計法。")):
            with self.subTest(key=key),patch.dict(measure,{key:value}):
                binding["semantic_sha256"]=s.digest(item)
                other,rows=self.batch(PEER)
                req=request(selected(self.lr,"1998"),selected(rows,"1998"),"join")
                self.deny("Incompatible measure",req=req,right=other)

    def test_unit_mismatch_despite_same_label_and_exact_review(self):
        item=next(e for e in self.sem["entries"] if e["dataset_id"]==PEER)
        item["indicators"][0]["measure"]["unit"]="transaction"
        next(x for x in item["fields"] if x["role"]=="value")["unit"]="transaction"
        next(b for b in self.sem["bindings"] if b["dataset_id"]==PEER)["semantic_sha256"]=s.digest(item)
        other,rows=self.batch(PEER)
        req=request(selected(self.lr,"1998"),selected(rows,"1998"),"join")
        self.deny("Incompatible measure",req=req,right=other)

    def test_different_authoritative_definition_same_translated_label(self):
        item=next(e for e in self.sem["entries"] if e["dataset_id"]==PEER)
        indicator=item["indicators"][0]
        original_label=indicator["localized"]["en"]["label"]
        indicator["definition_ja"]="架空の別の対象を数える。"
        for language,translation in indicator["localized"].items():
            translation["provenance"]["source_definition_sha256"]=s.digest(indicator["definition_ja"])
            if language=="ja":
                translation["definition"]=indicator["definition_ja"]
        self.assertEqual(indicator["localized"]["en"]["label"],original_label)
        next(b for b in self.sem["bindings"] if b["dataset_id"]==PEER)["semantic_sha256"]=s.digest(item)
        other,rows=self.batch(PEER)
        req=request(selected(self.lr,"1998"),selected(rows,"1998"),"join")
        self.deny("Incompatible measure",req=req,right=other)

    def test_incompatible_bound_reference_basis(self):
        item=next(e for e in self.sem["entries"] if e["dataset_id"]==PEER)
        item["time"]["period_basis"]="interval"
        next(b for b in self.sem["bindings"] if b["dataset_id"]==PEER)["semantic_sha256"]=s.digest(item)
        other,rows=self.batch(PEER)
        req=request(selected(self.lr,"1998"),selected(rows,"1998"),"join")
        self.deny("Incompatible geography/time",req=req,right=other)

    def test_bound_geography_revision_fails_before_join(self):
        item=next(e for e in self.sem["entries"] if e["dataset_id"]==PEER)
        item["geography"]["version"]="2"
        next(b for b in self.sem["bindings"] if b["dataset_id"]==PEER)["semantic_sha256"]=s.digest(item)
        with self.assertRaisesRegex(ValueError,"Semantic coverage, geography or time mismatch"):
            self.batch(PEER)

    def test_incompatible_annual_monthly_cross_domain(self):
        other,rows=self.batch("mock.economy.counts")
        req=request(selected(self.lr,"1998"),selected(rows,"2000-11"),"join")
        self.deny("Incompatible measure",req=req,right=other)

    def test_incompatible_source_vintage_even_with_same_definition(self):
        record=next(r for r in self.registry["releases"] if r["dataset_id"]==PEER)
        url=record["base_uri"]+"manifest.json"
        manifest=f.parse(self.blobs[url])
        scope=manifest["rights"]["sources"]["archive"]
        scope["released"]="2020-01-02"
        self.rights[(PEER,"1")]["archive"]["scope"]=deepcopy(scope)
        self.blobs[url]=f.json_bytes(manifest)
        record["manifest_sha256"]=f.digest(self.blobs[url])
        item=next(e for e in self.sem["entries"] if e["dataset_id"]==PEER)
        item["sources"][0].update(released=scope["released"],rights_scope_sha256=s.digest(scope))
        next(b for b in self.sem["bindings"] if b["dataset_id"]==PEER).update(
            manifest_sha256=record["manifest_sha256"],semantic_sha256=s.digest(item))
        other,rows=self.batch(PEER)
        req=request(selected(self.lr,"1998"),selected(rows,"1998"),"join")
        self.deny("Incompatible source release vintage",req=req,right=other)


class StagingComparabilityTests(unittest.TestCase):
    def setUp(self):
        self.sem, self.profile, self.raw = make_fixture()
        self.batch=c.BatchInput(self.profile,self.raw)
        self.rows=o.normalize(self.sem,self.profile,self.raw)

    def select(self,p,g="MOCK-A",category="all"):
        return selected(self.rows,p,g,category)

    def evaluate(self,a,b,operation="temporal"):
        req=request(a,b,operation,"synthetic_staging")
        with patch.object(c,"COMPARISON_REVIEWS",{s.digest(req):evidence(req)}):
            return c.evaluate(req,self.sem,self.batch,self.batch)

    def update(self,raw):
        self.raw=repin(self.sem,self.profile,raw)
        self.batch=c.BatchInput(self.profile,self.raw)
        self.rows=o.normalize(self.sem,self.profile,self.raw)

    def test_historical_staging_temporal(self):
        result=self.evaluate(self.select("1942"),self.select("1944"))
        self.assertEqual(result["scope"],"synthetic_staging")
        self.assertIsNone(result["left"]["data_version"])
        self.assertFalse(result["publication"])

    def test_staging_join_denied(self):
        with self.assertRaisesRegex(ValueError,"immutable bound releases"):
            self.evaluate(self.select("1942"),self.select("1943"),"join")

    def test_bound_dataset_cannot_downgrade(self):
        sem,registry,blobs,rights=bound_fixture()
        with patch("nihonmetrics.rights.REVIEWS",rights):
            batch,rows=bound_batch(sem,registry,blobs)
        self.sem=sem; self.batch=c.BatchInput(batch.profile,blobs[registry["releases"][0]["base_uri"]+"raw-snapshot.json"])
        a,b=[selected(rows,p)|{"data_version":None,"manifest_sha256":None} for p in ("1998","1999")]
        with self.assertRaisesRegex(ValueError,"Cannot downgrade"):
            self.evaluate(a,b)

    def test_geography_and_dimension_mismatch(self):
        for other in (self.select("1944","MOCK-B"),self.select("1945",category="subset")):
            with self.assertRaisesRegex(ValueError,"geography, dimensions"):
                self.evaluate(self.select("1942"),other)

    def test_methodology_break(self):
        with self.assertRaisesRegex(ValueError,"Methodology break"):
            self.evaluate(self.select("1945"),self.select("1946"))

    def test_geography_specific_coverage_gap(self):
        with self.assertRaisesRegex(ValueError,"Coverage gap"):
            self.evaluate(self.select("1942","MOCK-B"),self.select("1944","MOCK-B"))

    def test_suppressed_unknown_endpoints(self):
        for year in ("1943","1944"):
            with self.subTest(year=year),self.assertRaisesRegex(ValueError,"Only observed"):
                self.evaluate(self.select("1942",category="subset"),self.select(year,category="subset"))

    def test_suppressed_and_unknown_inside_observed_interval(self):
        with self.assertRaisesRegex(ValueError,"Non-observed value"):
            self.evaluate(self.select("1942",category="subset"),self.select("1945",category="subset"))

    def test_other_missingness_states_not_numeric(self):
        for status,token in (("欠測","NA"),("対象外",None),("なし",None)):
            with self.subTest(status=status):
                raw=f.parse(self.raw)
                raw["rows"][0]["架空状態"]=status
                raw["rows"][0]["架空値"]=token
                self.update(raw)
                with self.assertRaisesRegex(ValueError,"Only observed"):
                    self.evaluate(self.select("1942"),self.select("1943"))

    def test_irregular_point_and_interval_unsupported(self):
        for kind in ("population","wages"):
            self.sem,profile,raw=make_fixture(kind,True)
            self.batch=c.BatchInput(profile,raw); self.rows=o.normalize(self.sem,profile,raw)
            coverage=self.sem["entries"][0]["coverage"]
            with self.subTest(kind=kind),self.assertRaisesRegex(ValueError,"Irregular cadence"):
                self.evaluate(self.select(coverage["earliest"]),self.select(coverage["latest"]))

    def test_reference_convention_changes_inside_interval(self):
        self.profile["periods"]["架空期1"]["reference"]="1943-10-01"
        self.rows=o.normalize(self.sem,self.profile,self.raw)
        with self.assertRaisesRegex(ValueError,"reference convention"):
            self.evaluate(self.select("1942"),self.select("1944"))

    def test_tampered_batch_not_accepted(self):
        a,b=self.select("1942"),self.select("1943")
        self.batch=c.BatchInput(self.profile,self.raw+b" ")
        with self.assertRaisesRegex(ValueError,"snapshot mismatch"):
            self.evaluate(a,b)

    def test_missing_staging_review(self):
        req=request(self.select("1942"),self.select("1943"),scope="synthetic_staging")
        with self.assertRaisesRegex(ValueError,"No trusted exact"):
            c.evaluate(req,self.sem,self.batch,self.batch)


class CompatibilityDimensionsTests(unittest.TestCase):
    """Isolate shared metadata predicate dimensions not representable by v1 assets."""
    def setUp(self):
        self.a=next(e for e in bound_fixture()[0]["entries"] if e["dataset_id"]=="mock.economy.wages")
        self.b=deepcopy(self.a)

    def check(self):
        s.require_compatible_join(self.a,self.a["indicators"][0],self.b,self.b["indicators"][0])

    def test_equal_mean_definition_and_denominator(self):
        self.check()

    def test_denominator_definition_or_population(self):
        for key,val in (("definition_ja","異なる分母"),("population_id","mock.economy.other"),("unit","count")):
            with self.subTest(key=key),patch.dict(self.b["indicators"][0]["measure"]["denominator"],{key:val}):
                with self.assertRaisesRegex(ValueError,"Incompatible measure"):
                    self.check()

    def test_geographic_system_version_level_and_codes(self):
        for key,val in (("system","mock.other"),("version","2"),("level","national"),("codes",["OTHER"])):
            with self.subTest(key=key),patch.dict(self.b["geography"],{key:val}):
                with self.assertRaisesRegex(ValueError,"Incompatible geography"):
                    self.check()

    def test_calendar_grain_frequency_and_basis(self):
        for key,val in (("calendar","japan_fiscal"),("grain","annual"),("frequency","annual"),("period_basis","point")):
            with self.subTest(key=key),patch.dict(self.b["time"],{key:val}):
                with self.assertRaisesRegex(ValueError,"Incompatible geography/time"):
                    self.check()

    def test_incompatible_row_grain(self):
        self.b["row_grain"].reverse()
        with self.assertRaisesRegex(ValueError,"row grain"):
            self.check()

    def test_coverage_or_methodology_break(self):
        for key,val in (("latest","2001-05"),("gaps",[{"period":"2001-02"}]),("breaks",[{"period":"2001-02"}])):
            with self.subTest(key=key),patch.dict(self.b["coverage"],{key:val}):
                with self.assertRaisesRegex(ValueError,"coverage or revision break"):
                    self.check()

    def test_similar_translated_labels_do_not_override_original_definition(self):
        self.b["indicators"][0]["definition_ja"]="全く別の指標"
        with self.assertRaisesRegex(ValueError,"Incompatible measure"):
            self.check()

    def test_end_to_end_entry_point(self):
        self.assertEqual(len(verify_reference()),3)
