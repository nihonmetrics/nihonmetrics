"""Invented workbook values and in-memory mock attestations only; no production facts."""
import csv
import gzip
import io
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import pyarrow.parquet as pq

from nihonmetrics import archive1920_publication as ap, federation as f, historical_publication as hp
from nihonmetrics import multisource as m, population_archive1920 as a, population_archive1920_reviews as r
from nihonmetrics import population_totals as t, publication as p, rights, semantic as s
from tests.multisource_fixture import write_bundle
from tests.test_population_archive1920 import sheet, blob_for

KEY = r.KEY
BASE = "https://standin.example.test/early-archive-not-real/1/"
EVIDENCE = BASE+"INVENTED-review"


class EarlyArchiveReviewTests(TestCase):
    def test_exact_real_metadata_and_no_later_approvals(self):
        self.assertEqual(s.digest(r.RIGHTS_SCOPE), r.SCOPE_SHA)
        self.assertEqual(rights.REVIEWS[KEY], r.RIGHTS_REVIEWS[KEY])
        self.assertEqual(m.PLAN_REVIEWS[KEY], r.PLAN_REVIEWS[KEY])
        self.assertEqual(m.PLAN_REVIEWS[KEY]["manifest_sha256"], r.STAGE_SHA)
        self.assertEqual(m.PLAN_REVIEWS[KEY]["semantic_sha256"], r.SEMANTIC_SHA)
        self.assertEqual((r.REVIEWED, r.EXPIRES), ("2027-01-02", "2027-03-31"))
        self.assertIn("D11:D62", r.RIGHTS_SCOPE["transformation"])
        self.assertNotIn(KEY, p.QUALITY_REVIEWS)
        self.assertFalse(any(key[:2] == KEY for key in s.TRANSLATION_REVIEWS))
        self.assertEqual(s.JOIN_REVIEWS, {})
        self.assertNotIn(("demographics.estimates.archive1972", "1"), m.PLAN_REVIEWS)
        self.assertNotIn(("demographics.estimates.censusbase2025", "1"), p.QUALITY_REVIEWS)
        for key in ("snapshot_sha256", "terms_sha256", "coverage", "citation", "transformation"):
            changed = deepcopy(r.RIGHTS_SCOPE)
            changed[key] = "changed"
            with self.assertRaisesRegex(ValueError, "differs from audited scope"):
                rights.check_source(changed, r.RIGHTS_REVIEWS[KEY][r.SOURCE], oday(r.REVIEWED))
        with self.assertRaisesRegex(ValueError, "Stale"):
            rights.check_source(r.RIGHTS_SCOPE, r.RIGHTS_REVIEWS[KEY][r.SOURCE], oday(r.EXPIRES))


def oday(text):
    from datetime import date
    return date.fromisoformat(text)


class EarlyArchivePublicTests(TestCase):
    def setUp(self):
        self.addCleanup(patch.stopall)
        ws = sheet()
        # Mock 0..51 thousand, deliberately no actual archive values.
        for i, y in enumerate(a.YEARS):
            row = i+11
            ws[f"D{row}"] = i
            if y not in a.SEX_ABSENT:
                ws[f"E{row}"], ws[f"F{row}"] = i//2, i-i//2
        workbook = blob_for(ws)
        ed = replace(a.EDITION, size=len(workbook), sha256=f.digest(workbook))
        terms, bureau = b"INVENTED eStat terms", b"INVENTED Bureau terms"
        patch.object(a, "EDITION", ed).start()
        patch.object(t, "EDITIONS", (ed,)).start()
        patch.object(t, "TERMS_SHA", f.digest(terms)).start()
        patch.object(t, "BUREAU_TERMS_SHA", f.digest(bureau)).start()
        patch.object(ap, "BASE_URI", BASE).start()
        entry, semantic, inventory, scope, mapping = a.make_plan(terms, bureau)
        periods, series, expected = m.inventory(entry, inventory)
        rows = m.select_rows(entry, m.replay_source(entry, entry["sources"][0], scope, mapping,
                             workbook, periods, series, "1"), expected, {})
        files = {"fixture.xlsx": workbook, "fixture-terms.json": terms, "mapping.json": f.json_bytes(mapping)}
        raw = {key: f.descriptor(path, files[path]) for key, path in (
            ("snapshot", "fixture.xlsx"), ("terms", "fixture-terms.json"), ("mapping", "mapping.json"))}
        artifacts = {}
        for fmt, (form, compression) in f.FORMATS.items():
            path = "staging."+fmt
            files[path] = m.encode(rows, fmt)
            artifacts[fmt] = f.descriptor(path, files[path]) | dict(rows=len(rows), format=form,
                            compression=compression, schema=m.CONTRACT)
        stage = dict(contract=m.CONTRACT, dataset_id=a.DATASET, version="1", classification="official_candidate",
            domain="demographics", previous_sha256=None, semantic_version="1", semantic_sha256=s.digest(entry),
            dependencies=deepcopy(m.DEPENDENCIES), publication_enabled=False, revision_note="INVENTED archive stand-in",
            coverage=inventory, rights=dict(dataset_id=a.DATASET, version="1", sources={a.SOURCE:scope}),
            raw={a.SOURCE:raw}, overlaps={}, artifacts=artifacts)
        files["manifest.json"] = f.json_bytes(stage)
        record = dict(dataset_id=a.DATASET, version="1", base_uri=BASE, previous_sha256=None,
                      semantic_version="1", semantic_sha256=s.digest(entry), manifest_sha256=s.digest(stage))
        registry = dict(contract=m.CONTRACT, semantic=semantic, releases=[record])
        for attr, val in (("STAGE_SHA", s.digest(stage)), ("SEMANTIC_SHA", s.digest(entry)),
                          ("MAPPING_SHA", s.digest(mapping)), ("SCOPE_SHA", s.digest(scope))):
            patch.object(ap, attr, val).start()
        today = s.date_today()
        review = dict(status="approved", reviewer="INVENTED A/B reviewer", reviewed=str(today),
                      expires=str(today+timedelta(days=30)), evidence_url=EVIDENCE)
        self.rights = {KEY:{a.SOURCE:review | dict(exceptions="cleared", redistribution=True,
                        adaptation=True, compatible=True, scope=scope)}}
        self.plans = {KEY:review | dict(contract=m.CONTRACT, classification="official_candidate",
                      manifest_sha256=record["manifest_sha256"], semantic_sha256=record["semantic_sha256"],
                      rationale="Mock only")}
        patch.object(rights, "REVIEWS", self.rights).start()
        patch.object(m, "PLAN_REVIEWS", self.plans).start()
        td = TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.stage = Path(td.name)/"stage"
        self.stage.mkdir()
        write_bundle(self.stage, registry, {BASE+k:v for k,v in files.items()})
        self.record, self.blobs = ap.prepare(self.stage, *KEY, BASE)
        self.manifest = f.parse(self.blobs["manifest.json"])
        self.original = f.parse(self.blobs["facts.json"])
        self.quality = {KEY:review | dict(contract=ap.CONTRACT, manifest_sha256=self.record["manifest_sha256"],
            semantic_sha256=ap.SEMANTIC_SHA, staging_manifest_sha256=ap.STAGE_SHA,
            reviewer="INVENTED C reviewer", rationale="Mock only")}
        self.translations = {KEY+(target["object_id"],target["language"]):dict(
            reviewer="INVENTED D reviewer", reviewed_at=str(today), evidence_url=EVIDENCE,
            translation_sha256=target["translation_sha256"]) for target in self.manifest["display_targets"]}
        patch.object(p, "QUALITY_REVIEWS", self.quality).start()
        patch.object(s, "TRANSLATION_REVIEWS", self.translations).start()
        self.reads = []

    def reader(self, uri):
        self.reads.append(uri)
        return self.blobs[uri.removeprefix(BASE)]

    def verify(self):
        return ap.validate(self.record, *KEY, self.reader)

    def repin(self):
        self.blobs["manifest.json"] = f.json_bytes(self.manifest)
        self.record["manifest_sha256"] = f.digest(self.blobs["manifest.json"])
        self.quality[KEY]["manifest_sha256"] = self.record["manifest_sha256"]

    def replace_rows(self, rows):
        descriptors, blobs = ap.make_assets(rows)
        self.manifest["artifacts"] = descriptors
        self.blobs.update(blobs)
        self.repin()

    def test_exact_roundtrip_and_annotations(self):
        result = self.verify()
        self.assertIsInstance(result, ap.VerifiedArchive)
        self.assertTrue(result.publication)
        self.assertEqual([x["value"] for x in result.facts], [i*1000 for i in range(52)])
        self.assertEqual([x["reference_date"] for x in result.facts], [a.period(y)["reference"] for y in a.YEARS])
        self.assertEqual([x["geography_code"] for x in result.facts], [a.scope_for(y) for y in a.YEARS])
        self.assertEqual([x["source_marker"] for x in result.facts], [a.MARKERS.get(y,"none") for y in a.YEARS])
        self.assertEqual([x["original_era_label"] for x in result.facts], [a.era_label(y) for y in a.YEARS])
        self.assertEqual([x["observation_type"] for x in result.facts if x["period_id"] in ("1940","1945","1947")],
                         ["corrected_census_benchmark","corrected_survey","extraordinary_census"])
        self.assertEqual(len(result.boundaries),28)
        self.assertEqual(len(result.scope_partitions),5)
        self.assertEqual(len({x["segment_id"] for x in result.facts}),28)
        self.assertEqual(result.comparison_policy,ap.POLICY)
        self.assertEqual(result.language_policy,ap.LANGUAGE_POLICY)
        self.assertEqual(len(result.display),12)
        self.assertEqual({x["language"] for x in result.display},{"en","ja"})
        self.assertEqual(list(result.facts),pq.read_table(io.BytesIO(self.blobs["facts.parquet"])).to_pylist())
        self.assertEqual(list(csv.DictReader(io.StringIO(gzip.decompress(self.blobs["facts.csv.gz"]).decode()))),
                         [{k:str(v) for k,v in row.items()} for row in result.facts])
        self.assertEqual(ap.prepare(self.stage,*KEY,BASE),(self.record,self.blobs))
        self.assertEqual(set(self.blobs),{"manifest.json",*p.FORMATS})
        self.assertNotIn(b'"raw_json"',self.blobs["facts.json"])

    def test_missing_c_d_and_stale(self):
        review = self.quality.pop(KEY)
        with self.assertRaisesRegex(ValueError,"separate public release quality"):
            self.verify()
        self.assertEqual(self.reads,[BASE+"manifest.json"])
        self.quality[KEY]=review
        self.reads.clear()
        target = next(iter(self.translations))
        translation = self.translations.pop(target)
        with self.assertRaisesRegex(ValueError,"translation review"):
            self.verify()
        self.assertEqual(self.reads,[BASE+"manifest.json"])
        self.translations[target]=translation
        self.translations[target]["translation_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"bind translation"):
            self.verify()
        self.translations[target]=translation | dict(translation_sha256=self.manifest["display_targets"][0]["translation_sha256"])
        review["expires"]=str(s.date_today())
        with self.assertRaisesRegex(ValueError,"Stale"):
            self.verify()
        review["expires"]=str(s.date_today()+timedelta(days=25))
        self.rights[KEY][a.SOURCE]["expires"]=str(s.date_today())
        with self.assertRaisesRegex(ValueError,"Stale"):
            self.verify()

    def test_wrong_identity_or_location_before_read(self):
        for record,key in ((dict(self.record,contract=p.CONTRACT),KEY),
            (self.record,("demographics.estimates.historical.jacorrected","1")),
            (self.record,(KEY[0],"2")), (dict(self.record,base_uri="https://wrong.example/"),KEY)):
            with self.subTest(record=record,key=key), self.assertRaises(ValueError):
                ap.validate(record,*key,self.reader)
        self.assertEqual(self.reads,[])
        with self.assertRaises(ValueError):
            hp.validate(self.record,*KEY,self.reader)
        with self.assertRaises(ValueError):
            p.validate(self.record,*KEY,self.reader)

    def test_repinned_manifest_metadata_tampering(self):
        original=deepcopy(self.manifest)
        mutations=[
            lambda j:j["boundaries"].pop(),
            lambda j:j["scope_partitions"][1].update(first=1944),
            lambda j:j["comparison_policy"].update(automatic_comparisons=True),
            lambda j:j["comparison_policy"].update(joins=["unsupported"]),
            lambda j:j["language_policy"].update(unreviewed_languages=[]),
            lambda j:j["source_mapping"]["profile"]["periods"][a.period_token(1945,a.era_label(1945))].update(reference="1945-10-01"),
            lambda j:j["private_staging_evidence"]["coverage"]["gaps"].pop(),
            lambda j:j["display_targets"].pop(),
            lambda j:j.update(rights_review_sha256="0"*64),
            lambda j:j.update(staging_plan_review_sha256="0"*64)]
        for mutate in mutations:
            self.manifest=deepcopy(original)
            mutate(self.manifest)
            self.repin()
            with self.subTest(mutation=mutate), self.assertRaises(ValueError):
                self.verify()

    def test_repinned_facts_cannot_change_exact_stage(self):
        for idx,key,value in ((25,"reference_date","1945-10-01"),(25,"geography_code","T1-1920-1944"),
            (20,"source_marker","1)"),(27,"observation_type","estimate"),(21,"sex_detail_status","not_contributed"),
            (30,"corroboration_status","same_published_thousand"),(0,"original_era_label","1920"),
            (0,"source_locator","D11"),(0,"segment_id","merged"),(0,"methodology_boundary","none"),
            (0,"precision_persons",1),(0,"value",1000),(1,"state","unknown"),(0,"vintage_id","0"*64),
            (0,"unit","thousand_person")):
            rows=deepcopy(self.original)
            rows[idx][key]=value
            self.replace_rows(rows)
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.verify()
        for rows in (self.original[:-1],self.original+[self.original[0]],
                     self.original[1:]+self.original[:1]):
            self.replace_rows(rows)
            with self.assertRaises(ValueError):
                self.verify()

    def test_asset_drift_and_private_reader(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            target=Path(td)/"candidate"
            p.write_private(target,self.record,self.blobs)
            audit=ap.inspect_private(target,*KEY)
            self.assertFalse(audit["publication"])
            self.assertEqual((audit["rows"],audit["marked"],audit["methodology_boundaries"],
                audit["nonapplicable_scope_gaps"],audit["sex_not_estimated"],
                audit["corroborated_same_published_thousand"],audit["corroborated_different_scope"]),
                (52,12,28,208,6,46,6))
            (target/"release"/"facts.csv.gz").write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                ap.validate_local(target,*KEY)
            (target/"release"/"facts.csv.gz").write_bytes(self.blobs["facts.csv.gz"])
            (target/"release"/"raw.xlsx").touch()
            with self.assertRaisesRegex(ValueError,"raw/private"):
                ap.validate_local(target,*KEY)
        self.blobs["facts.parquet"]+=b"tampered"
        with self.assertRaises(ValueError):
            self.verify()
