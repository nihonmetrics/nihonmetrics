"""Synthetic selected-cell stand-in. No official facts or human attestations."""
import csv
import gzip
import io
from copy import deepcopy
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import pyarrow.parquet as pq

from nihonmetrics import federation as f, historical_publication as hp, multisource as m
from nihonmetrics import population_history as h, publication as p, rights, semantic as s
from tests.multisource_fixture import write_bundle
from tests.test_population_history import layout

BASE="https://standin.example.test/historical-not-real/1/"
EVIDENCE=BASE+"INVENTED-review"
KEY=(h.DATASET,"1")


def fixture():
    # All values invented, including a literal zero and nonidentical years.
    raw, locators=h.parse_table2(layout())
    for i,row in enumerate(raw):
        row[h.COLUMN]=str(i)
    payload=dict(synthetic=False,revision=h.REVISION,table_id=h.TABLE,
                 measures={h.INDICATOR:dict(original_unit=h.UNIT,original_denominator=None)},rows=raw)
    snapshot=f.json_bytes(dict(source=payload,locators=locators))
    terms=b"INVENTED historical terms for tests only"
    entry,semantic,inventory,scope,mapping=h.make_plan(terms)
    periods,series,expected=m.inventory(entry,inventory)
    rows=m.select_rows(entry,m.replay_source(entry,entry["sources"][0],scope,mapping,snapshot,
        periods,series,"1"),expected,{})
    files={"fixture-source.json":snapshot,"fixture-terms.json":terms,"mapping.json":f.json_bytes(mapping)}
    raw_descriptors={name:f.descriptor(path,files[path]) for name,path in (
        ("snapshot","fixture-source.json"),("terms","fixture-terms.json"),("mapping","mapping.json"))}
    artifacts={}
    for fmt,(form,compression) in f.FORMATS.items():
        path="staging."+fmt
        files[path]=m.encode(rows,fmt)
        artifacts[fmt]=f.descriptor(path,files[path]) | dict(rows=len(rows),format=form,compression=compression,schema=m.CONTRACT)
    stage=dict(contract=m.CONTRACT,dataset_id=h.DATASET,version="1",classification="official_candidate",
        domain="demographics",previous_sha256=None,semantic_version="1",semantic_sha256=s.digest(entry),
        dependencies=deepcopy(m.DEPENDENCIES),publication_enabled=False,revision_note="INVENTED historical stand-in",
        coverage=inventory,rights=dict(dataset_id=h.DATASET,version="1",sources={h.SOURCE:scope}),
        raw={h.SOURCE:raw_descriptors},overlaps={},artifacts=artifacts)
    files["manifest.json"]=f.json_bytes(stage)
    record=dict(dataset_id=h.DATASET,version="1",base_uri=BASE,previous_sha256=None,semantic_version="1",
        semantic_sha256=s.digest(entry),manifest_sha256=f.digest(files["manifest.json"]))
    registry=dict(contract=m.CONTRACT,semantic=semantic,releases=[record])
    today=s.date_today()
    review=dict(status="approved",reviewer="INVENTED historical reviewer",reviewed=str(today),
        expires=str(today+timedelta(days=30)),evidence_url=EVIDENCE)
    return registry,{BASE+k:v for k,v in files.items()},stage,mapping,(
        {KEY:{h.SOURCE:review | dict(exceptions="cleared",redistribution=True,adaptation=True,compatible=True,scope=scope)}},
        {KEY:review | dict(contract=m.CONTRACT,classification="official_candidate",manifest_sha256=record["manifest_sha256"],
                           semantic_sha256=record["semantic_sha256"],rationale="Mock only")})


class HistoricalPublicationTests(TestCase):
    def setUp(self):
        self.addCleanup(patch.stopall)
        raw,loc=h.parse_table2(layout())
        for i,row in enumerate(raw):
            row[h.COLUMN]=str(i)
        payload=dict(synthetic=False,revision=h.REVISION,table_id=h.TABLE,
                     measures={h.INDICATOR:dict(original_unit=h.UNIT,original_denominator=None)},rows=raw)
        snapshot=f.json_bytes(dict(source=payload,locators=loc))
        patch.object(h,"SHA",f.digest(snapshot)).start()
        patch.object(h.p,"BUREAU_TERMS_SHA",f.digest(b"INVENTED historical terms for tests only")).start()
        patch.object(m,"OFFICIAL_ADAPTERS",{h.ADAPTER:m._fictional_adapter}).start()
        registry,files,stage,mapping,(self.rights,self.plans)=fixture()
        self.entry=registry["semantic"]["entries"][0]
        patch.object(hp,"STAGE_SHA",s.digest(stage)).start()
        patch.object(hp,"SEMANTIC_SHA",s.digest(self.entry)).start()
        patch.object(hp,"MAPPING_SHA",s.digest(mapping)).start()
        patch.object(rights,"REVIEWS",self.rights).start()
        patch.object(m,"PLAN_REVIEWS",self.plans).start()
        self.root=TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        self.stage=Path(self.root.name)/"stage"
        self.stage.mkdir()
        write_bundle(self.stage,registry,files)
        self.record,self.blobs=hp.prepare(self.stage,h.DATASET,"1",BASE)
        self.manifest=f.parse(self.blobs["manifest.json"])
        self.original_rows=f.parse(self.blobs["facts.json"])
        self.quality={KEY:dict(contract=hp.CONTRACT,status="approved",
            manifest_sha256=self.record["manifest_sha256"],semantic_sha256=self.manifest["semantic_sha256"],
            staging_manifest_sha256=self.manifest["staging_manifest_sha256"],reviewer="INVENTED C reviewer",
            evidence_url=EVIDENCE,reviewed=str(s.date_today()),expires=str(s.date_today()+timedelta(days=25)),
            rationale="Mock only")}
        self.translations={(h.DATASET,"1",t["object_id"],t["language"]):dict(reviewer="INVENTED D reviewer",
            reviewed_at=str(s.date_today()),evidence_url=EVIDENCE,translation_sha256=t["translation_sha256"])
            for t in self.manifest["display_targets"]}
        patch.object(p,"QUALITY_REVIEWS",self.quality).start()
        patch.object(s,"TRANSLATION_REVIEWS",self.translations).start()
        self.reads=[]

    def reader(self,uri):
        self.reads.append(uri)
        return self.blobs[uri[len(BASE):]]

    def verify(self):
        return hp.validate(self.record,h.DATASET,"1",self.reader)

    def repin(self):
        self.blobs["manifest.json"]=f.json_bytes(self.manifest)
        self.record["manifest_sha256"]=f.digest(self.blobs["manifest.json"])
        self.quality[KEY]["manifest_sha256"]=self.record["manifest_sha256"]

    def replace_rows(self,rows):
        # Attacker re-encodes and repins all representations + test-only C.
        # Exact staging output hashes should still reject changed facts.
        assets,blobs=hp.make_assets(rows)
        self.blobs.update(blobs)
        self.manifest["artifacts"]=assets
        self.repin()

    def test_roundtrips_and_exact_profile_identity(self):
        result=self.verify()
        self.assertIsInstance(result,hp.VerifiedHistorical)
        self.assertTrue(result.publication)
        self.assertEqual(result.contract,hp.CONTRACT)
        self.assertEqual([r["value"] for r in result.facts],[i*1000 for i in range(25)])
        self.assertEqual([r["period_id"] for r in result.facts],[str(y) for y in h.YEARS])
        self.assertEqual([r["period_id"] for r in result.facts if r["observation_type"]=="census_benchmark"],
                         [str(y) for y in h.BENCHMARKS])
        self.assertEqual([r["period_id"] for r in result.facts if r["methodology_boundary"]=="estimate_transition"],
                         [str(y+1) for y in h.BENCHMARKS])
        self.assertEqual(len(result.boundaries),10)
        self.assertEqual(len({r["segment_id"] for r in result.facts}),10)
        self.assertEqual(result.comparison_policy,hp.POLICY)
        self.assertEqual(list(result.facts),pq.read_table(io.BytesIO(self.blobs["facts.parquet"])).to_pylist())
        self.assertEqual(list(csv.DictReader(io.StringIO(gzip.decompress(self.blobs["facts.csv.gz"]).decode()))),
                         [{k:str(v) for k,v in row.items()} for row in result.facts])
        self.assertEqual(hp.prepare(self.stage,h.DATASET,"1",BASE),(self.record,self.blobs))
        self.assertEqual(len(result.display),12)
        self.assertEqual({x["language"] for x in result.display},{"en","ja"})
        self.assertEqual(set(self.blobs),{"manifest.json",*p.FORMATS})
        self.assertNotIn(b'"raw_json"',self.blobs["facts.json"])

    def test_old_and_unknown_contract_and_wrong_identity(self):
        with self.assertRaisesRegex(ValueError,"public version"):
            p.validate(self.record,h.DATASET,"1",self.reader)
        with self.assertRaisesRegex(ValueError,"historical contract"):
            hp.validate(dict(self.record,contract=p.CONTRACT),h.DATASET,"1",self.reader)
        with self.assertRaisesRegex(ValueError,"historical contract"):
            hp.validate(self.record,h.p.DATASET,"1",self.reader)
        with self.assertRaisesRegex(ValueError,"historical contract"):
            hp.validate(self.record,h.DATASET,"2",self.reader)
        self.assertEqual(self.reads,[])

    def test_missing_quality_and_wrong_contract_before_data(self):
        review=self.quality.pop(KEY)
        with self.assertRaisesRegex(ValueError,"separate public release quality"):
            self.verify()
        self.assertEqual(self.reads,[BASE+"manifest.json"])
        self.reads.clear()
        self.quality[KEY]=review | dict(contract=p.CONTRACT)
        with self.assertRaisesRegex(ValueError,"differs from exact candidate"):
            self.verify()
        self.assertEqual(self.reads,[BASE+"manifest.json"])

    def test_missing_translation_before_data(self):
        self.translations.pop(next(iter(self.translations)))
        with self.assertRaisesRegex(ValueError,"translation review"): self.verify()
        self.assertEqual(self.reads,[BASE+"manifest.json"])

    def test_changed_translation_digest_before_data(self):
        next(iter(self.translations.values()))["translation_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"bind translation"): self.verify()
        self.assertEqual(self.reads,[BASE+"manifest.json"])

    def test_expired_quality_before_data(self):
        self.quality[KEY]["expires"]=str(s.date_today())
        with self.assertRaisesRegex(ValueError,"Stale"): self.verify()
        self.assertEqual(self.reads,[BASE+"manifest.json"])

    def test_expired_rights_and_changed_plan(self):
        old=self.rights[KEY][h.SOURCE]["expires"]
        self.rights[KEY][h.SOURCE]["expires"]=str(s.date_today())
        with self.assertRaisesRegex(ValueError,"Stale"): self.verify()
        self.rights[KEY][h.SOURCE]["expires"]=old
        self.plans[KEY]["rationale"]="changed"
        with self.assertRaisesRegex(ValueError,"Changed staging"): self.verify()

    def test_repin_boundary_and_policy_changes(self):
        for alter in (
            lambda x:x["boundaries"].pop(),
            lambda x:x["boundaries"].append(deepcopy(x["boundaries"][0])),
            lambda x:x["boundaries"].reverse(),
            lambda x:x["boundaries"][0].update(reference_date="2000-10-02"),
            lambda x:x["boundaries"][0].update(observation_type="estimate"),
            lambda x:x["boundaries"][1].update(reason="Invented new reason"),
            lambda x:x["comparison_policy"].update(automatic_comparisons=True),
            lambda x:x["comparison_policy"].update(cross_boundary_comparisons=True),
            lambda x:x["comparison_policy"].update(cross_series_comparisons=True),
            lambda x:x["comparison_policy"].update(joins=["invented"]),
            lambda x:x["comparison_policy"].update(automatic_comparisons=0),
        ):
            old=deepcopy(self.manifest)
            alter(self.manifest)
            self.repin()
            self.reads.clear()
            with self.assertRaisesRegex(ValueError,"boundaries or comparison policy"): self.verify()
            self.assertEqual(self.reads,[BASE+"manifest.json"])
            self.manifest=old
            self.repin()

    def test_repin_exact_scope_changes(self):
        for alter in (
            lambda x:x.update(staging_manifest_sha256="0"*64),
            lambda x:x["semantic"].update(revision_note="Changed"),
            lambda x:x["source_mapping"]["profile"]["periods"]["2000"].update(reference="2000-10-02"),
            lambda x:x["source_mapping"]["units"][h.INDICATOR].update(factor=1),
            lambda x:x["private_staging_evidence"]["dependencies"].update(joins=["invented"]),
        ):
            old=deepcopy(self.manifest)
            alter(self.manifest)
            self.repin()
            with self.assertRaises(ValueError): self.verify()
            self.manifest=old
            self.repin()

    def test_repin_changed_rows_even_with_mock_quality(self):
        for field,value in (
            ("value",1000),("value",True),("value",1001),("precision_persons",1),
            ("unit","thousand_person"),("state","missing"),("source_id","wrong"),
            ("source_revision","wrong"),("source_locator",hp.locator(2001)),
            ("source_locator",hp.locator(2000).replace(" [5)]","")),
            ("reference_date","2000-10-02"),("period_id","2001"),
            ("dataset_id",h.p.DATASET),("geography_code","wrong"),
            ("observation_type","estimate"),("methodology_boundary","none"),
            ("segment_id","estimate-2001-2004"),("mapping_sha256","0"*64),
            ("observation_id","0"*64),("vintage_id","0"*64),
        ):
            with self.subTest(field=field,value=value):
                rows=deepcopy(self.original_rows)
                rows[0][field]=value
                # Direct semantic test for bool (Parquet won't encode a bool in int64).
                if type(value) is bool:
                    with self.assertRaises(ValueError):
                        hp.check_facts(rows,self.entry,self.manifest["private_staging_evidence"],self.manifest["source_mapping"])
                else:
                    self.replace_rows(rows)
                    with self.assertRaises(ValueError): self.verify()
        # Valid precision, valid provenance, all three files re-encoded and
        # mocked C repinned: the selected-cell reconstruction still disagrees.
        rows=deepcopy(self.original_rows)
        rows[0]["value"]=1000
        self.replace_rows(rows)
        with self.assertRaisesRegex(ValueError,"differ from exact reviewed staging bytes"): self.verify()

    def test_missing_duplicate_reordered_or_extra_facts(self):
        rows=self.original_rows
        for changed in (rows[1:], rows+[rows[0]], [rows[0]]+rows[:-1], [rows[1],rows[0]]+rows[2:]):
            self.replace_rows(changed)
            with self.assertRaises(ValueError): self.verify()

    def test_tampered_and_reencoded_unmatched_assets(self):
        self.blobs["facts.csv.gz"]+=b"x"
        with self.assertRaisesRegex(ValueError,"size or checksum"): self.verify()
        self.blobs["facts.csv.gz"]=hp.make_assets(self.original_rows)[1]["facts.csv.gz"]
        rows=deepcopy(self.original_rows)
        rows[0]["observation_type"]="estimate"
        bad=p._encode(rows,"facts.parquet",hp.COLUMNS,hp.SCHEMA)
        self.blobs["facts.parquet"]=bad
        self.manifest["artifacts"]["facts.parquet"].update(f.descriptor("facts.parquet",bad))
        self.repin()
        with self.assertRaisesRegex(ValueError,"encoding mismatch"): self.verify()

    def test_private_inspection_not_admission_extra_raw_rejected(self):
        out=Path(self.root.name)/"candidate"
        p.write_private(out,self.record,self.blobs)
        self.quality.clear()
        self.translations.clear()
        audit=hp.inspect_private(out,h.DATASET,"1")
        self.assertFalse(audit["publication"])
        self.assertEqual((audit["rows"],audit["census_benchmarks"],audit["methodology_boundaries"]),(25,5,10))
        with self.assertRaisesRegex(ValueError,"separate public release quality"):
            hp.validate_local(out,h.DATASET,"1")
        for extra in (out/"release/raw.pdf",out/"raw.pdf"):
            extra.write_bytes(b"INVENTED RAW")
            with self.assertRaisesRegex(ValueError,"raw/private"):
                hp.inspect_private(out,h.DATASET,"1")
            extra.unlink()
