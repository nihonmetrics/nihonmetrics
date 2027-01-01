"""INVENTED selected-cell fixture: no official values or human approval."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from nihonmetrics import federation as f, historical_publication as hp, multisource as m
from nihonmetrics import population_history as h, population_history_localization as loc
from nihonmetrics import publication as p, rights, semantic as s
from tests.multisource_fixture import write_bundle
from tests.test_historical_publication import fixture
from tests.test_population_history import layout


class HistoricalLocalizationTests(TestCase):
    def setUp(self):
        self.addCleanup(patch.stopall)
        raw,locators=h.parse_table2(layout())
        for i,row in enumerate(raw):
            row[h.COLUMN]=str(i)
        payload=dict(synthetic=False,revision=h.REVISION,table_id=h.TABLE,
            measures={h.INDICATOR:dict(original_unit=h.UNIT,original_denominator=None)},rows=raw)
        snapshot=f.json_bytes(dict(source=payload,locators=locators))
        patch.object(h,"SHA",f.digest(snapshot)).start()
        patch.object(h.p,"BUREAU_TERMS_SHA",f.digest(b"INVENTED historical terms for tests only")).start()
        patch.object(h,"decode_source",m._fictional_adapter).start()
        patch.object(m,"OFFICIAL_ADAPTERS",{h.ADAPTER:m._fictional_adapter,loc.ADAPTER:loc.decode_source}).start()
        self.registry,self.files,self.stage,self.mapping,(review,plan)=fixture()
        self.entry=self.registry["semantic"]["entries"][0]
        patch.object(hp,"STAGE_SHA",s.digest(self.stage)).start()
        patch.object(hp,"SEMANTIC_SHA",s.digest(self.entry)).start()
        patch.object(hp,"MAPPING_SHA",s.digest(self.mapping)).start()
        patch.object(rights,"REVIEWS",review).start()
        patch.object(m,"PLAN_REVIEWS",plan).start()
        # Isolate the strictly pre-review synthetic fixture from later real approval.
        patch.object(s,"TRANSLATION_REVIEWS",{}).start()
        self.temp=TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        write_bundle(self.root,self.registry,self.files)

    def test_exact_new_draft_preserves_prior_and_roundtrips(self):
        before={str(x.relative_to(self.root)):x.read_bytes() for x in self.root.rglob("*") if x.is_file()}
        reg,blobs,qa,targets=loc.prepare(self.root)
        self.assertEqual(loc.prepare(self.root),(reg,blobs,qa,targets))
        self.assertEqual(before,{str(x.relative_to(self.root)):x.read_bytes()
                                 for x in self.root.rglob("*") if x.is_file()})
        self.assertFalse(qa["publication"])
        self.assertEqual((qa["rows"],qa["census_benchmarks"],qa["methodology_boundaries"]),(25,5,10))
        entry=reg["semantic"]["entries"][0]
        geo=next(x for x in entry["fields"] if x["role"]=="geography")
        self.assertEqual(geo["definition_ja"],loc.NEW_JA)
        self.assertEqual(geo["localized"]["ja"]["definition"],loc.NEW_JA)
        self.assertTrue(all(v["review"] is None and v["provenance"]["source_definition_sha256"]==s.digest(loc.NEW_JA)
                            for v in geo["localized"].values()))
        old_geo=next(x for x in self.entry["fields"] if x["role"]=="geography")
        self.assertEqual(geo["localized"]["zh"]["definition"],old_geo["localized"]["zh"]["definition"])
        self.assertEqual(geo["localized"]["en"]["definition"],old_geo["localized"]["en"]["definition"])
        self.assertEqual({x["language"] for x in targets},{"en","ja"})
        self.assertEqual(len(targets),12)
        old=m.validate_local_bundle(self.root,h.DATASET,"1")
        new=m.decode(blobs["staging.csv.gz"],"csv.gz")
        self.assertEqual(new,m.decode(blobs["staging.parquet"],"parquet"))
        self.assertEqual([r["integer_value"] for r in new],[i*1000 for i in range(25)])
        self.assertEqual(loc.compare_rows([dict(zip(m.COLUMNS,r)) for r in old.rows],new),qa["annotations"])
        self.assertEqual(qa["gate_denials"]["rights"],"No exact audited source inventory")
        self.assertEqual(qa["gate_denials"]["plan"],"No trusted exact staging plan review")
        with self.assertRaisesRegex(ValueError,"No exact audited source inventory"):
            m.validate_release(reg,loc.DATASET,"1",lambda u:blobs[u.removeprefix(loc.BASE)])
        with self.assertRaisesRegex(ValueError,"Unsupported or changed exact"):
            hp.profile(entry,f.parse(blobs["manifest.json"]),f.parse(blobs["mapping.json"]))
        with self.assertRaisesRegex(ValueError,"Missing or invalid trusted translation"):
            p.verified_display(entry)

    def test_same_id_authoritative_definition_change_denied(self):
        entry=loc.corrected_definition(self.entry)
        entry.update(semantic_version="2",previous_sha256=s.digest(self.entry))
        reg=dict(self.registry["semantic"],entries=[self.entry,entry])
        with self.assertRaisesRegex(ValueError,"Breaking semantic change requires new dataset/IDs"):
            s.validate_multisource_registry(reg)

    def test_relabelled_old_approval_denied(self):
        reg,blobs,_,_=loc.prepare(self.root)
        old_review=rights.REVIEWS[(h.DATASET,"1")]
        with patch.object(rights,"REVIEWS",rights.REVIEWS|{(loc.DATASET,"1"):old_review}):
            with self.assertRaises(ValueError):
                m.validate_release(reg,loc.DATASET,"1",lambda u:blobs[u.removeprefix(loc.BASE)])

    def test_fact_change_and_old_mapping_change_denied(self):
        _,blobs,_,_=loc.prepare(self.root)
        new=m.decode(blobs["staging.csv.gz"],"csv.gz")
        old=[dict(zip(m.COLUMNS,r)) for r in m.validate_local_bundle(self.root,h.DATASET,"1").rows]
        for field,value in (("integer_value",999999),("source_locator","other"),("reference_date","2000-01-01")):
            tampered=deepcopy(new)
            tampered[0][field]=value
            with self.assertRaisesRegex(ValueError,"Unexpected factual"):
                loc.compare_rows(old,tampered)
        bad=deepcopy(self.mapping);bad["profile"]["geography"]={"全国":"other"}
        with self.assertRaises(ValueError):
            loc.draft_metadata(self.entry,self.stage,bad)

    def mock_corrected_candidate(self):
        # Synthetic ONLY: create an invented stage and distinct mock A/B for
        # that particular fixture. Never touch the actual corrected review.
        from datetime import timedelta
        reg,blobs,_,_=loc.prepare(self.root)
        record=reg["releases"][0]
        entry=reg["semantic"]["entries"][0]
        stage=f.parse(blobs["manifest.json"])
        mapping=f.parse(blobs["mapping.json"])
        key=(loc.DATASET,"1")
        patch.object(hp,"CORRECTED_STAGE_SHA",s.digest(stage)).start()
        patch.object(hp,"CORRECTED_SEMANTIC_SHA",s.digest(entry)).start()
        patch.object(hp,"CORRECTED_MAPPING_SHA",s.digest(mapping)).start()
        previous=rights.REVIEWS[(h.DATASET,"1")][h.SOURCE]
        rights.REVIEWS[key]={h.SOURCE:previous | dict(scope=stage["rights"]["sources"][h.SOURCE],
            reviewer="INVENTED corrected A reviewer")}
        m.PLAN_REVIEWS[key]=m.PLAN_REVIEWS[(h.DATASET,"1")] | dict(
            manifest_sha256=record["manifest_sha256"],semantic_sha256=record["semantic_sha256"],
            reviewer="INVENTED corrected B reviewer")
        folder=self.root/"corrected"
        folder.mkdir()
        write_bundle(folder,reg,{record["base_uri"]+k:v for k,v in blobs.items()})
        pub_record,assets=hp.prepare(folder,*key,"https://standin.example.test/ja-corrected/")
        manifest=p.canonical(assets["manifest.json"])
        display=p.display_targets(entry)
        today=s.date_today()
        quality=dict(contract=hp.CONTRACT,status="approved",
            manifest_sha256=pub_record["manifest_sha256"],semantic_sha256=s.digest(entry),
            staging_manifest_sha256=s.digest(stage),reviewer="INVENTED corrected C reviewer",
            evidence_url="https://standin.example.test/C",reviewed=str(today),
            expires=str(today+timedelta(days=10)),rationale="Mock only")
        translations={(loc.DATASET,"1",t["object_id"],t["language"]):dict(
            reviewer="INVENTED corrected D reviewer",reviewed_at=str(today),
            evidence_url="https://standin.example.test/D",translation_sha256=t["translation_sha256"])
            for t in display}
        return folder,pub_record,assets,manifest,quality,translations

    def test_corrected_profile_exact_replay_and_separate_c_d(self):
        folder,record,assets,manifest,quality,translations=self.mock_corrected_candidate()
        key=(loc.DATASET,"1")
        self.assertEqual(hp.prepare(folder,*key,record["base_uri"]),(record,assets))
        self.assertEqual(manifest["comparison_policy"],hp.POLICY)
        self.assertEqual(manifest["semantic_sha256"],hp.CORRECTED_SEMANTIC_SHA)
        self.assertEqual(len(manifest["boundaries"]),10)
        self.assertEqual(len(manifest["display_targets"]),12)
        self.assertEqual({x["language"] for x in manifest["display_targets"]},{"en","ja"})
        reads=[]
        def reader(uri):
            reads.append(uri)
            return assets[uri.removeprefix(record["base_uri"])]
        with patch.object(p,"QUALITY_REVIEWS",{}), patch.object(s,"TRANSLATION_REVIEWS",{}):
            with self.assertRaisesRegex(ValueError,"No trusted separate public release quality"):
                hp.validate(record,*key,reader)
            self.assertEqual(reads,[record["base_uri"]+"manifest.json"])
        reads.clear()
        with patch.object(p,"QUALITY_REVIEWS",{key:quality}), patch.object(s,"TRANSLATION_REVIEWS",{}):
            with self.assertRaisesRegex(ValueError,"translation review"):
                hp.validate(record,*key,reader)
            self.assertEqual(reads,[record["base_uri"]+"manifest.json"])
        reads.clear()
        with patch.object(p,"QUALITY_REVIEWS",{key:quality}), patch.object(s,"TRANSLATION_REVIEWS",translations):
            result=hp.validate(record,*key,reader)
            self.assertEqual([x["value"] for x in result.facts],[i*1000 for i in range(25)])
            self.assertEqual(sum(x["observation_type"]=="census_benchmark" for x in result.facts),5)
            self.assertEqual(len(result.boundaries),10)
            self.assertEqual(len(result.display),12)
            self.assertEqual(set(reads),{record["base_uri"]+name for name in assets})
            # Old same-cohort semantic version is not the corrected profile.
            with self.assertRaises(ValueError):
                hp.validate(record,h.DATASET,"1",reader)

    def test_corrected_repinned_tamper_and_review_transfer_denied(self):
        _,record,assets,manifest,quality,translations=self.mock_corrected_candidate()
        key=(loc.DATASET,"1")
        def reader(uri): return assets[uri.removeprefix(record["base_uri"])]
        with patch.object(p,"QUALITY_REVIEWS",{(h.DATASET,"1"):quality}), patch.object(s,"TRANSLATION_REVIEWS",translations):
            with self.assertRaisesRegex(ValueError,"No trusted separate public release quality"):
                hp.validate(record,*key,reader)
        with patch.object(p,"QUALITY_REVIEWS",{key:quality}), patch.object(s,"TRANSLATION_REVIEWS",
                {(h.DATASET,*k[1:]):v for k,v in translations.items()}):
            with self.assertRaisesRegex(ValueError,"translation review"):
                hp.validate(record,*key,reader)
        # Re-encode and re-pin all three formats plus mocked C: unchanged
        # actual draft-stage byte hash must still reject changed fact value.
        rows=f.parse(assets["facts.json"])
        rows[0]["value"]+=1000
        descriptors,new_assets=hp.make_assets(rows)
        changed=manifest | dict(artifacts=descriptors)
        assets.update(new_assets)
        assets["manifest.json"]=f.json_bytes(changed)
        record["manifest_sha256"]=f.digest(assets["manifest.json"])
        quality["manifest_sha256"]=record["manifest_sha256"]
        with patch.object(p,"QUALITY_REVIEWS",{key:quality}), patch.object(s,"TRANSLATION_REVIEWS",translations):
            with self.assertRaisesRegex(ValueError,"differ from exact reviewed staging bytes"):
                hp.validate(record,*key,reader)
        with self.assertRaises(ValueError):
            hp.profile(manifest["semantic"],manifest["private_staging_evidence"],self.mapping)

    def test_explicit_review_hold_precedes_public_review_or_assets(self):
        record,assets=hp.prepare(self.root,h.DATASET,"1","https://standin.example.test/old/")
        manifest=f.parse(assets["manifest.json"])
        reads=[]
        def reader(uri):
            reads.append(uri)
            return assets[uri.removeprefix(record["base_uri"])]
        # Test-only stand-in for obsolete real semantic digest; production
        # uses its immutable literal and rejects regardless of C/D.
        with patch.object(hp,"OBSOLETE_SEMANTIC_SHA",manifest["semantic_sha256"]), \
             patch.object(p,"quality",side_effect=AssertionError("must not query C")):
            with self.assertRaisesRegex(ValueError,"on review hold"):
                hp.validate(record,h.DATASET,"1",reader)
        self.assertEqual(reads,[record["base_uri"]+"manifest.json"])
