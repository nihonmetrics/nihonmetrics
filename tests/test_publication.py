"""Invented official-shaped stand-in. All human decisions are mocked ONLY here."""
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

from nihonmetrics import federation as f, multisource as m, observations as o, publication as p, rights, semantic as s
from tests.semantic_fixture import entry
from tests.multisource_fixture import day, write_bundle

DS = "demographics.fictionalpublication"
BASE = "https://standin.example.test/release/1/"
EVIDENCE = "https://standin.example.test/NOT-REAL-REVIEW"
KEY = (DS, "1")


def fixture():
    """Construct a real replay path with a fake non-government adapter and fake review maps."""
    terms = b"INVENTED TERMS; NO REAL CLEARANCE"
    scope = dict(publisher="INVENTED publisher",table_id="invented-table",source_url=BASE+"catalog",
        revision="invented-1",released="2024-01-01",retrieved="2024-02-01T00:00:00Z",
        snapshot_sha256="0"*64,terms_url=BASE+"terms",terms_revision="invented-1",
        terms_sha256=f.digest(terms),license="PDL-1.0",citation="Fictional catalog",
        transformation="Invented test transformation",route="download",api_credit=None,coverage="pending",gaps="pending")
    e = entry(DS,"1",scope,dict(grain="annual",earliest="1999",latest="2000",gaps={}),"population")
    e.update(domain="demographics",classification="official_candidate")
    e["geography"]["level"] = "national"
    for obj in [e, *e["fields"], *e["indicators"]]:
        for item in obj["localized"].values():
            item["provenance"]["method"] = "machine"
    # 2 years, literal zero and one value with source thousand-person precision.
    periods = [day("1999"),day("2000")]
    coverage = dict(periods=periods,series=[dict(geography="MOCK")],gaps=[])
    ind = e["indicators"][0]["id"]
    measures = {ind:dict(unit="person",denominator=None,original_unit="架空千人",original_denominator=None)}
    payload = dict(synthetic=False,revision=scope["revision"],table_id=scope["table_id"],
                   measures={ind:dict(original_unit="架空千人",original_denominator=None)},
                   rows=[dict(period=x,geography="架空",state="observed",value=v)
                         for x,v in (("1999","7"),("2000","0"))])
    snapshot = f.json_bytes(dict(source=payload,locators=["invented!A1","invented!A2"]))
    scope["snapshot_sha256"] = f.digest(snapshot)
    profile = dict(contract=o.VERSION,dataset_id=DS,semantic_version="1",semantic_sha256="pending",
        source_id="archive",source_revision=scope["revision"],snapshot_sha256=f.digest(snapshot),
        columns={x["name"]:x["name"] for x in e["fields"]},periods={x["id"]:x for x in periods},
        geography={"架空":"MOCK"},dimensions={},series=coverage["series"],measures=measures,
        statuses={k:k for k in s.STATES},missing_tokens={k:[None] for k in s.STATES if k!="observed"})
    mapping = dict(contract=m.CONTRACT,adapter="invented-test-adapter",
        coverage=e["coverage"],series_gaps=[],interpretation=dict(meaning_sha256=s.digest(s.meaning(e)),
            canonical_meaning=s.meaning(e),population_scope_ja="架空人口",methodology_ja="架空集計",
            geography_ja="架空地域",evidence_url=BASE+"mapping"),units={ind:dict(source_unit="thousand_person",factor=1000)},
        profile=profile)
    scope.update(coverage=m.scoped_coverage(mapping),gaps="[]")
    e["sources"][0].update(rights_scope_sha256=s.digest(scope),snapshot_sha256=f.digest(snapshot))
    profile["semantic_sha256"] = s.digest(e)
    semantic = dict(schema_version=s.MULTISOURCE_VERSION,binding_profile=s.MULTISOURCE_BINDING,entries=[e],bindings=[])
    manifest = dict(contract=m.CONTRACT,classification="official_candidate",dataset_id=DS,version="1",domain="demographics",
        previous_sha256=None,semantic_version="1",semantic_sha256=s.digest(e),dependencies=deepcopy(m.DEPENDENCIES),
        publication_enabled=False,revision_note="Invented national stand-in only",coverage=coverage,
        rights=dict(dataset_id=DS,version="1",sources={"archive":scope}),raw={},overlaps={},artifacts={})
    blobs = {}
    items = {}
    for kind, blob in (("snapshot",snapshot),("terms",terms),("mapping",f.json_bytes(mapping))):
        path = kind+".json"
        items[kind] = f.descriptor(path,blob)
        blobs[BASE+path] = blob
    manifest["raw"]["archive"] = items
    periods, series, expected = m.inventory(e,coverage)
    rows = m.select_rows(e,m.replay_source(e,e["sources"][0],scope,mapping,snapshot,periods,series,"1"),expected,{})
    for fmt,(format_name,compression) in f.FORMATS.items():
        blob = m.encode(rows,fmt)
        path = "stage."+fmt
        blobs[BASE+path] = blob
        manifest["artifacts"][fmt] = f.descriptor(path,blob) | dict(rows=2,format=format_name,compression=compression,schema=m.CONTRACT)
    blob = f.json_bytes(manifest)
    blobs[BASE+"manifest.json"] = blob
    record = dict(dataset_id=DS,version="1",base_uri=BASE,manifest_sha256=f.digest(blob),previous_sha256=None,
                  semantic_version="1",semantic_sha256=s.digest(e))
    registry = dict(contract=m.CONTRACT,semantic=semantic,releases=[record])
    today = str(s.date_today())
    expires = str(s.date_today()+timedelta(days=30))
    review = dict(status="approved",reviewer="INVENTED test reviewer", reviewed=today,expires=expires,evidence_url=EVIDENCE)
    source_reviews = {KEY:{"archive":review | dict(exceptions="cleared",redistribution=True,
                      adaptation=True,compatible=True,scope=deepcopy(scope))}}
    plan_reviews = {KEY:review | dict(contract=m.CONTRACT,classification="official_candidate",
        manifest_sha256=f.digest(blob),semantic_sha256=s.digest(e),rationale="Mock only")}
    return registry,blobs,source_reviews,plan_reviews


class PublicationTests(TestCase):
    def setUp(self):
        self.addCleanup(patch.stopall)
        patch.object(m,"OFFICIAL_ADAPTERS",{"invented-test-adapter":m._fictional_adapter}).start()
        registry,blobs,self.rights,self.plans = fixture()
        patch.object(rights,"REVIEWS",self.rights).start()
        patch.object(m,"PLAN_REVIEWS",self.plans).start()
        self.root = TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        self.stage = Path(self.root.name)/"stage"
        self.stage.mkdir()
        write_bundle(self.stage, registry, blobs)
        self.record,self.blobs = p.prepare(self.stage,DS,"1",BASE)
        self.manifest = f.parse(self.blobs["manifest.json"])
        self.quality = {KEY:dict(contract=p.CONTRACT,status="approved",manifest_sha256=self.record["manifest_sha256"],
            semantic_sha256=self.manifest["semantic_sha256"],staging_manifest_sha256=self.manifest["staging_manifest_sha256"],
            reviewer="INVENTED quality reviewer",evidence_url=EVIDENCE,reviewed=str(s.date_today()),
            expires=str(s.date_today()+timedelta(days=25)),rationale="Mock only")}
        self.translations = {(DS,"1",t["object_id"],t["language"]):dict(reviewer="INVENTED language reviewer",
            reviewed_at=str(s.date_today()),evidence_url=EVIDENCE,translation_sha256=t["translation_sha256"])
            for t in self.manifest["display_targets"]}
        patch.object(p,"QUALITY_REVIEWS",self.quality).start()
        patch.object(s,"TRANSLATION_REVIEWS",self.translations).start()
        self.reads = []

    def read(self, uri):
        self.reads.append(uri)
        return self.blobs[uri[len(BASE):]]

    def verify(self):
        return p.validate(self.record,DS,"1",self.read)

    def repin(self):
        self.blobs["manifest.json"] = f.json_bytes(self.manifest)
        self.record["manifest_sha256"] = f.digest(self.blobs["manifest.json"])

    def test_positive_replay_and_roundtrips(self):
        verified = self.verify()
        self.assertTrue(verified.publication)
        self.assertEqual([x["value"] for x in verified.facts],[7000,0])
        self.assertEqual([x["precision_persons"] for x in verified.facts],[1000,1000])
        self.assertEqual(list(verified.facts),pq.read_table(io.BytesIO(self.blobs["facts.parquet"])).to_pylist())
        rows = list(csv.DictReader(io.StringIO(gzip.decompress(self.blobs["facts.csv.gz"]).decode())))
        self.assertEqual(rows,[{k:str(v) for k,v in r.items()} for r in verified.facts])
        self.assertEqual(p.prepare(self.stage,DS,"1",BASE),(self.record,self.blobs))
        self.assertEqual({d["language"] for d in verified.display},{"en","ja"})
        self.assertEqual(len(verified.display),12)
        self.assertNotIn(b'"raw_json"',self.blobs["facts.json"])

    def test_local_entry(self):
        out = Path(self.root.name)/"public"
        p.write_private(out,self.record,self.blobs)
        self.assertEqual(p.validate_local(out,DS,"1").manifest_sha256,self.record["manifest_sha256"])
        (out/"release/facts.json").unlink()
        with self.assertRaises(ValueError): p.validate_local(out,DS,"1")

    def test_extra_raw_asset_is_rejected(self):
        out = Path(self.root.name)/"public"
        p.write_private(out,self.record,self.blobs)
        (out/"release/private.xlsx").write_bytes(b"FICTIONAL RAW")
        with self.assertRaisesRegex(ValueError,"raw/private"): p.validate_local(out,DS,"1")

    def test_missing_quality_stops_before_facts(self):
        self.quality.clear()
        with self.assertRaisesRegex(ValueError,"separate public release quality"): self.verify()
        self.assertEqual(self.reads,[BASE+"manifest.json"])

    def test_missing_translation_stops_before_facts(self):
        self.translations.pop(next(iter(self.translations)))
        with self.assertRaisesRegex(ValueError,"translation review"): self.verify()
        self.assertEqual(self.reads,[BASE+"manifest.json"])

    def test_changed_translation_digest(self):
        next(iter(self.translations.values()))["translation_sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError,"bind translation"): self.verify()

    def test_expired_quality(self):
        self.quality[KEY]["expires"] = str(s.date_today())
        with self.assertRaisesRegex(ValueError,"Stale"): self.verify()

    def test_quality_cannot_outlive_rights(self):
        self.quality[KEY]["expires"] = str(s.date_today()+timedelta(days=31))
        with self.assertRaisesRegex(ValueError,"Stale"): self.verify()

    def test_missing_rights(self):
        self.rights.clear()
        with self.assertRaisesRegex(ValueError,"audited source"): self.verify()

    def test_expired_rights(self):
        self.rights[KEY]["archive"]["expires"] = str(s.date_today())
        with self.assertRaisesRegex(ValueError,"Stale"): self.verify()

    def test_changed_plan(self):
        self.plans[KEY]["rationale"] = "Changed"
        with self.assertRaisesRegex(ValueError,"Changed staging"): self.verify()

    def test_repinned_changed_manifest_is_not_reviewed(self):
        self.manifest["artifacts"]["facts.json"]["rows"] = 88
        self.repin()
        with self.assertRaisesRegex(ValueError,"differs from exact candidate"): self.verify()

    def test_manifest_tampering(self):
        self.blobs["manifest.json"] += b" "
        with self.assertRaisesRegex(ValueError,"manifest checksum"): self.verify()

    def test_artifact_tampering(self):
        self.blobs["facts.csv.gz"] += b" "
        with self.assertRaisesRegex(ValueError,"size or checksum"): self.verify()

    def test_mismatched_reencoded_download_even_with_test_review(self):
        rows = f.parse(self.blobs["facts.json"])
        rows[0]["value"] = 8000
        bad = p.encode(rows,"facts.parquet")
        self.blobs["facts.parquet"] = bad
        self.manifest["artifacts"]["facts.parquet"].update(f.descriptor("facts.parquet",bad))
        self.repin()
        self.quality[KEY]["manifest_sha256"] = self.record["manifest_sha256"]
        with self.assertRaisesRegex(ValueError,"encoding mismatch"): self.verify()

    def test_unsupported_version(self):
        with self.assertRaisesRegex(ValueError,"public version"):
            p.validate(self.record,DS,"2",self.read)

    def test_semantic_drift(self):
        self.manifest["semantic"]["revision_note"] = "Changed"
        self.repin()
        with self.assertRaisesRegex(ValueError,"Changed semantics"): self.verify()

    def test_row_rejections(self):
        for field,value in (("precision_persons",1),("value",7001),("value",-1000),
                            ("value",True),("value",2**53),("state","unknown"),("source_revision","wrong"),
                            ("source_id","unknown"),("reference_date","1999-12-31"),
                            ("geography_code","wrong"),("period_id","2000"),("unit","thousand_person"),
                            ("mapping_sha256","0"*64)):
            with self.subTest(field=field,value=value):
                rows = f.parse(self.blobs["facts.json"])
                rows[0][field] = value
                with self.assertRaises(ValueError):
                    p.checked_facts(rows,self.manifest["semantic"],self.manifest["private_staging_evidence"])

    def test_synthetic_and_internal_break_rejected(self):
        e = deepcopy(self.manifest["semantic"])
        e["classification"] = "synthetic"
        with self.assertRaisesRegex(ValueError,"Unsupported initial official"):
            p.profile(e,self.manifest["private_staging_evidence"])
        e = deepcopy(self.manifest["semantic"])
        e["coverage"]["breaks"] = [dict(period="2000",reason="Invented break")]
        with self.assertRaisesRegex(ValueError,"internal methodology"):
            p.profile(e,self.manifest["private_staging_evidence"])
