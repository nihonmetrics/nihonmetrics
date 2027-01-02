"""Synthetic replay tests; real review inventory boundaries are tested separately."""
import contextlib
import io
import unittest
from copy import deepcopy
from tempfile import TemporaryDirectory
from unittest.mock import patch

from nihonmetrics import federation as f, multisource as m, observations as o, rights, semantic as s, validate
from tests.multisource_fixture import DS, make_bundle, require_expected, verify_reference, write_bundle


class MultiSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference = make_bundle()
        cls.revised = make_bundle(revision=True)

    def setUp(self):
        self.registry, self.manifest, self.blobs, self.reviews, self.plans = deepcopy(self.reference)
        self.base = self.registry["releases"][0]["base_uri"]
        self.entry = self.registry["semantic"]["entries"][0]
        self.reads = []

    def reader(self, uri):
        self.reads.append(uri)
        return self.blobs[uri]

    def repin(self):
        blob = f.json_bytes(self.manifest)
        self.blobs[self.base+"manifest.json"] = blob
        sha = f.digest(blob)
        self.registry["releases"][-1]["manifest_sha256"] = sha
        self.plans[(DS,self.manifest["version"])]["manifest_sha256"] = sha

    def run_gate(self, version="1"):
        with patch.object(rights,"REVIEWS",self.reviews), patch.object(m,"PLAN_REVIEWS",self.plans):
            return m.validate_release(self.registry,DS,version,self.reader)

    def denied(self, message, *, metadata_only=False, repin=True):
        if repin:
            self.repin()
        with self.assertRaisesRegex(ValueError,message):
            self.run_gate(self.manifest["version"])
        if metadata_only:
            self.assertEqual(self.reads,[self.base+"manifest.json"])

    def test_reference_bundles_and_both_compressed_encodings(self):
        self.assertEqual(sum(len(x.rows) for x in verify_reference()),16)

    def test_cli_entry_point_and_no_ambient_approval(self):
        with TemporaryDirectory() as root:
            write_bundle(root,self.registry,self.blobs)
            argv=["validate","--multisource",root,DS,"1"]
            with patch("sys.argv",argv), contextlib.redirect_stdout(io.StringIO()) as out:
                with patch.object(rights,"REVIEWS",self.reviews), patch.object(m,"PLAN_REVIEWS",self.plans):
                    validate.main()
                self.assertIn("8 staged observations",out.getvalue())
                self.assertIn("Publication disabled",out.getvalue())
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as e:
                    validate.main()
                self.assertEqual(e.exception.code,2)

    def test_missing_rights(self):
        self.reviews.clear()
        self.denied("No exact audited",metadata_only=True)

    def test_missing_source(self):
        del self.manifest["rights"]["sources"]["modern"]
        self.denied("Incomplete exact source",metadata_only=True)

    def test_missing_raw_contribution(self):
        del self.manifest["raw"]["archive"]
        self.denied("Incomplete exact source",metadata_only=True)

    def test_changed_scope(self):
        self.manifest["rights"]["sources"]["archive"]["coverage"]="changed coverage"
        self.denied("differs from audited scope",metadata_only=True)

    def test_semantic_scope_hash_mismatch(self):
        scope=self.manifest["rights"]["sources"]["archive"]
        scope["citation"]="Different exact attribution"
        self.reviews[(DS,"1")]["archive"]["scope"]=deepcopy(scope)
        self.denied("Semantic source/rights scope mismatch",metadata_only=True)

    def test_rights_status_and_exceptions(self):
        for key,value in (("status","pending"),("exceptions","unknown"),("adaptation",False),
                          ("redistribution",False),("compatible",False)):
            with self.subTest(key=key):
                self.reviews=deepcopy(self.reference[3])
                self.reviews[(DS,"1")]["modern"][key]=value
                self.reads=[]
                self.denied("Unapproved rights",metadata_only=True)

    def test_rights_expired(self):
        self.reviews[(DS,"1")]["archive"]["expires"]=str(s.date_today())
        self.denied("Stale or inconsistent",metadata_only=True)

    def test_real_url_not_fixture_authority(self):
        self.reviews[(DS,"1")]["archive"]["evidence_url"]="https://review.example.test/"
        self.denied("classification mismatch",metadata_only=True)

    def test_plan_missing(self):
        self.plans.clear()
        self.denied("No trusted exact staging",metadata_only=True,repin=False)

    def test_plan_expired(self):
        self.plans[(DS,"1")]["expires"]=str(s.date_today())
        self.denied("Expired or inconsistent",metadata_only=True)

    def test_plan_changed(self):
        self.plans[(DS,"1")]["manifest_sha256"]="0"*64
        self.denied("Changed or incomplete staging plan",metadata_only=True,repin=False)

    def test_plan_wrong_classification(self):
        self.plans[(DS,"1")]["classification"]="official_candidate"
        self.denied("Changed or incomplete staging plan",metadata_only=True)

    def test_publication_and_joins_not_admitted(self):
        self.manifest["publication_enabled"]=True
        self.denied("Unsupported dependencies, join or publication",metadata_only=True)
        self.manifest["publication_enabled"]=False
        self.manifest["dependencies"]["joins"]=["anything"]
        self.reads=[]
        self.denied("Unsupported dependencies, join or publication",metadata_only=True)

    def test_manifest_hash_tamper(self):
        self.blobs[self.base+"manifest.json"]+=b" "
        self.denied("Manifest checksum mismatch",metadata_only=True,repin=False)

    def test_raw_terms_mapping_hash_tamper(self):
        for kind in ("snapshot","terms","mapping"):
            with self.subTest(kind=kind):
                self.blobs=deepcopy(self.reference[2])
                path=self.manifest["raw"]["archive"][kind]["path"]
                self.blobs[self.base+path]+=b"x"
                with self.assertRaises(ValueError):
                    self.run_gate()

    def test_mapping_mutation_even_with_new_asset_hash(self):
        item=self.manifest["raw"]["archive"]["mapping"]
        uri=self.base+item["path"]
        mapping=f.parse(self.blobs[uri])
        mapping["interpretation"]["population_scope_ja"]="別の架空人口"
        blob=f.json_bytes(mapping)
        self.blobs[uri]=blob
        self.manifest["raw"]["archive"]["mapping"]=f.descriptor(item["path"],blob)
        self.denied("Changed source mapping/coverage scope")

    def test_source_interpretation_must_match_semantics(self):
        source=self.entry["sources"][0]
        scope=deepcopy(self.manifest["rights"]["sources"]["archive"])
        mapping=f.parse(self.blobs[self.base+"archive-mapping.json"])
        mapping["interpretation"]["canonical_meaning"]={}
        scope["coverage"]=m.scoped_coverage(mapping)
        periods,series,_=m.inventory(self.entry,self.manifest["coverage"])
        with self.assertRaisesRegex(ValueError,"interpretation not bound"):
            m.replay_source(self.entry,source,scope,mapping,self.blobs[self.base+"archive-snapshot.json"],periods,series,"1")

    def test_wrong_source_reference(self):
        source=self.entry["sources"][0]
        scope=deepcopy(self.manifest["rights"]["sources"]["archive"])
        mapping=f.parse(self.blobs[self.base+"archive-mapping.json"])
        mapping["profile"]["periods"]["1942"]["reference"]="1942-04-01"
        scope["coverage"]=m.scoped_coverage(mapping)
        periods,series,_=m.inventory(self.entry,self.manifest["coverage"])
        with self.assertRaisesRegex(ValueError,"period or series differs"):
            m.replay_source(self.entry,source,scope,mapping,self.blobs[self.base+"archive-snapshot.json"],periods,series,"1")

    def test_exact_conversion_only(self):
        self.assertEqual(m.exact_value("1.234","integer",{"source_unit":"thousand_person","factor":1000},"person"),1234)
        for raw,unit,factor in (("0.0001","thousand_person",1000),("1","ton",1000),
                                ("1","person",True),("1","person",1000)):
            with self.subTest(raw=raw,unit=unit,factor=factor), self.assertRaises(ValueError):
                m.exact_value(raw,"integer",{"source_unit":unit,"factor":factor},"person")

    def test_missing_period(self):
        del self.manifest["coverage"]["periods"][1]
        self.denied("Undeclared global period gap")

    def test_unsupported_geography(self):
        self.manifest["coverage"]["series"][0]["geography"]="UNSUPPORTED"
        self.denied("Unsupported global geography")

    def test_missing_series_gap(self):
        self.manifest["coverage"]["gaps"].pop(0)
        self.denied("Global coverage mismatch")

    def test_reference_convention_break_required(self):
        self.entry["coverage"]["breaks"]=[]
        with self.assertRaisesRegex(ValueError,"Reference convention change"):
            m.inventory(self.entry,self.manifest["coverage"])

    def test_missing_overlap(self):
        self.manifest["overlaps"]={}
        self.denied("Missing or extra overlap")

    def test_wrong_overlap_sources(self):
        next(iter(self.manifest["overlaps"].values()))["sources"]=["modern"]
        self.denied("Overlap scope mismatch")

    def test_nonidentical_overlap(self):
        self.registry,self.manifest,self.blobs,self.reviews,self.plans=deepcopy(self.revised)
        next(iter(self.manifest["overlaps"].values()))["kind"]="identical"
        self.denied("Conflicting overlap values")

    def test_reverse_revision(self):
        self.registry,self.manifest,self.blobs,self.reviews,self.plans=deepcopy(self.revised)
        next(iter(self.manifest["overlaps"].values()))["selected"]="archive"
        self.denied("Unresolved or inconsistent overlap revision")

    def test_output_tamper_with_rehashed_descriptor(self):
        item=self.manifest["artifacts"]["csv.gz"]
        rows=m.decode(self.blobs[self.base+item["path"]],"csv.gz")
        rows[0]["integer_value"]=999
        blob=m.encode(rows,"csv.gz")
        self.blobs[self.base+item["path"]]=blob
        item.update(f.descriptor(item["path"],blob))
        self.denied("Output differs from canonical replay")

    def test_version_conflict(self):
        self.registry["releases"].append(deepcopy(self.registry["releases"][0]))
        self.denied("Conflicting version or location",repin=False)

    def version2(self):
        parent=self.registry["releases"][0]["manifest_sha256"]
        reg,manifest,blobs,reviews,plans=make_bundle(version="2",predecessor=parent)
        self.registry["releases"]+=reg["releases"]
        self.manifest=manifest
        self.base=reg["releases"][0]["base_uri"]
        self.blobs.update(blobs)
        self.reviews.update(reviews)
        self.plans.update(plans)

    def test_version_chain(self):
        self.version2()
        require_expected(self.run_gate("2"),False)

    def test_predecessor_tamper(self):
        self.version2()
        self.blobs[self.registry["releases"][0]["base_uri"]+"manifest.json"]+=b" "
        self.denied("Manifest checksum mismatch")

    def test_historical_series_removed(self):
        self.version2()
        self.manifest["coverage"]["gaps"].append({"period":"1945","series":{"geography":"MOCK","category":"subset"},
                                                  "reason":"Fictional removal"})
        self.denied("Historical inventory shrank")

    def test_legacy_readers_reject_new_contract(self):
        with self.assertRaises(ValueError):
            s.validate_registry(self.registry["semantic"])
        with self.assertRaises(ValueError):
            o.normalize(self.registry["semantic"],{},b"")
        with self.assertRaises(ValueError):
            f.check_registry(self.registry)

    def test_source_specific_partial_series_gaps(self):
        source=self.entry["sources"][0]
        scope=deepcopy(self.manifest["rights"]["sources"]["archive"])
        mapping=f.parse(self.blobs[self.base+"archive-mapping.json"])
        profile=mapping["profile"]
        subset={"geography":"MOCK","category":"subset"}
        profile["series"].append(subset)
        profile["dimensions"]["category"]["subset"]="subset"
        mapping["series_gaps"]+= [{"period":p,"series":subset,"reason":"Fictional source-specific gap"}
                                  for p in profile["periods"]]
        scope["coverage"]=m.scoped_coverage(mapping)
        periods,series,_=m.inventory(self.entry,self.manifest["coverage"])
        raw=self.blobs[self.base+"archive-snapshot.json"]
        self.assertEqual(len(m.replay_source(self.entry,source,scope,mapping,raw,periods,series,"1")),3)
        mapping["series_gaps"].pop(0)
        scope["coverage"]=m.scoped_coverage(mapping)
        with self.assertRaises(ValueError):
            m.replay_source(self.entry,source,scope,mapping,raw,periods,series,"1")

    def test_official_shaped_unapproved_metadata_no_raw_read(self):
        # Fictional test strings only; not an actual source/approval.
        import json
        other="demographics.fixtureunapproved"
        reg=json.loads(json.dumps(self.registry).replace(DS,other).replace(".example.invalid",".example.test"))
        entry=reg["semantic"]["entries"][0]
        entry["classification"]="official_candidate"
        for obj in [entry,*entry["fields"],*entry["indicators"]]:
            for loc in obj["localized"].values():
                loc["provenance"]["method"]="machine"
        man=json.loads(json.dumps(self.manifest).replace(DS,other).replace(".example.invalid",".example.test"))
        man["classification"]="official_candidate"
        record=reg["releases"][0]
        record["semantic_sha256"]=man["semantic_sha256"]=s.digest(entry)
        blob=f.json_bytes(man)
        record["manifest_sha256"]=f.digest(blob)
        reads=[]
        def reader(uri):
            reads.append(uri)
            return blob
        with self.assertRaisesRegex(ValueError,"No exact audited source inventory"):
            m.validate_release(reg,other,"1",reader)
        self.assertEqual(reads,[record["base_uri"]+"manifest.json"])

    def test_no_unscoped_production_approvals(self):
        self.assertEqual(set(rights.REVIEWS),{("demographics.estimates.total","1"),("demographics.estimates.historical","1"), ("demographics.estimates.historical.jacorrected", "1"), ("demographics.estimates.archive1920", "1"), ("demographics.estimates.censusbase2025", "1"), ("demographics.estimates.precensus1872", "1")})
        self.assertEqual(set(m.PLAN_REVIEWS),{("demographics.estimates.total","1"),("demographics.estimates.historical","1"), ("demographics.estimates.historical.jacorrected", "1"), ("demographics.estimates.archive1920", "1"), ("demographics.estimates.censusbase2025", "1"), ("demographics.estimates.precensus1872", "1")})
        self.assertNotIn(m.SYNTHETIC_ADAPTER,m.OFFICIAL_ADAPTERS)
        # Official-shaped candidate is not grandfathered by the legacy rights gate.
        candidate=deepcopy(self.manifest["rights"])
        candidate["dataset_id"]="demographics.population-estimates"
        with self.assertRaisesRegex(ValueError,"No exact audited"):
            rights.check_rights(candidate)


if __name__ == "__main__":
    unittest.main()
