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
