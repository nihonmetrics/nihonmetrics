"""Invented workbook and isolated mock approvals only; never production data/review."""
import csv
import gzip
import io
from copy import deepcopy
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import pyarrow.parquet as pq

from nihonmetrics import censusbase2025_publication as cp, federation as f, historical_publication as hp
from nihonmetrics import archive1920_publication as ap, multisource as m, population_censusbase2025 as a
from nihonmetrics import population_censusbase2025_reviews as r
from nihonmetrics import population_totals as t, publication as p, rights, semantic as s
from tests.multisource_fixture import write_bundle
from tests.test_population_censusbase2025 import sheet, blob_for

KEY = r.KEY
BASE = "https://standin.example.test/censusbase-not-real/1/"
EVIDENCE = BASE+"INVENTED-review"


class CensusBaseReviewTests(TestCase):
    def test_exact_real_a_b_and_scoped_c_d(self):
        self.assertEqual(s.digest(r.RIGHTS_SCOPE), r.SCOPE_SHA)
        self.assertEqual(rights.REVIEWS[KEY], r.RIGHTS_REVIEWS[KEY])
        self.assertEqual(m.PLAN_REVIEWS[KEY], r.PLAN_REVIEWS[KEY])
        self.assertEqual(m.PLAN_REVIEWS[KEY]["manifest_sha256"], r.STAGE_SHA)
        self.assertEqual(m.PLAN_REVIEWS[KEY]["semantic_sha256"], r.SEMANTIC_SHA)
        self.assertEqual((r.REVIEWED, r.EXPIRES), ("2027-01-02", "2027-03-31"))
        self.assertIn("J19", r.RIGHTS_SCOPE["transformation"])
        from nihonmetrics import population_censusbase2025_public_reviews as cd
        self.assertEqual(p.QUALITY_REVIEWS[KEY], cd.QUALITY_REVIEWS[KEY])
        self.assertEqual(cd.QUALITY_REVIEWS[KEY]["manifest_sha256"], cd.MANIFEST_SHA)
        self.assertEqual(cd.QUALITY_REVIEWS[KEY]["staging_manifest_sha256"], r.STAGE_SHA)
        self.assertEqual(cd.QUALITY_REVIEWS[KEY]["semantic_sha256"], r.SEMANTIC_SHA)
        self.assertEqual(cd.QUALITY_REVIEWS[KEY]["reviewer"], r.REVIEWER)
        self.assertEqual(cd.QUALITY_REVIEWS[KEY]["expires"], r.EXPIRES)
        self.assertEqual(cd.REVIEWED_AT, "2027-01-02T02:44:42.974140Z")
        expected = {KEY + (KEY[0]+suffix, lang)
                    for suffix in ("", ".period", ".geography", ".value", ".state", ".count")
                    for lang in ("en", "ja")}
        self.assertEqual(set(cd.TRANSLATION_REVIEWS), expected)
        self.assertEqual({k:v for k,v in s.TRANSLATION_REVIEWS.items() if k[:2] == KEY},
                         cd.TRANSLATION_REVIEWS)
        for review in cd.TRANSLATION_REVIEWS.values():
            self.assertEqual(review["reviewer"], r.REVIEWER)
            self.assertEqual(review["reviewed_at"], cd.REVIEWED)
            self.assertEqual(review["evidence_url"], cd.EVIDENCE)
            self.assertRegex(review["translation_sha256"], r"^[0-9a-f]{64}$")
        self.assertNotIn(ap.r.KEY, p.QUALITY_REVIEWS)
        self.assertFalse(any(key[:2] == ap.r.KEY for key in s.TRANSLATION_REVIEWS))
        self.assertEqual(s.JOIN_REVIEWS, {})
        self.assertNotIn(("demographics.estimates.archive1972", "1"), m.PLAN_REVIEWS)
        for key in ("snapshot_sha256", "terms_sha256", "coverage", "citation", "transformation"):
            changed = deepcopy(r.RIGHTS_SCOPE)
            changed[key] = "changed"
            with self.assertRaisesRegex(ValueError, "differs from audited scope"):
                rights.check_source(changed, r.RIGHTS_REVIEWS[KEY][r.SOURCE], date.fromisoformat(r.REVIEWED))
        with self.assertRaisesRegex(ValueError, "Stale"):
            rights.check_source(r.RIGHTS_SCOPE, r.RIGHTS_REVIEWS[KEY][r.SOURCE], date.fromisoformat(r.EXPIRES))


class CensusBasePublicTests(TestCase):
    def setUp(self):
        self.addCleanup(patch.stopall)
        workbook = blob_for(sheet())  # fabricated count 17 thousand with synthetic sex checks
        edition = replace(a.EDITION, size=len(workbook), sha256=f.digest(workbook))
        terms, bureau = b"INVENTED eStat terms", b"INVENTED Bureau terms"
        patch.object(a, "EDITION", edition).start()
        patch.object(t, "TERMS_SHA", f.digest(terms)).start()
        patch.object(t, "BUREAU_TERMS_SHA", f.digest(bureau)).start()
        patch.object(cp, "BASE_URI", BASE).start()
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
            artifacts[fmt] = f.descriptor(path, files[path]) | dict(rows=1, format=form,
                            compression=compression, schema=m.CONTRACT)
        stage = dict(contract=m.CONTRACT, dataset_id=a.DATASET, version="1", classification="official_candidate",
            domain="demographics", previous_sha256=None, semantic_version="1", semantic_sha256=s.digest(entry),
            dependencies=deepcopy(m.DEPENDENCIES), publication_enabled=False, revision_note="INVENTED rounded census stand-in",
            coverage=inventory, rights=dict(dataset_id=a.DATASET, version="1", sources={a.SOURCE:scope}),
            raw={a.SOURCE:raw}, overlaps={}, artifacts=artifacts)
        files["manifest.json"] = f.json_bytes(stage)
        record = dict(dataset_id=a.DATASET, version="1", base_uri=BASE, previous_sha256=None,
                      semantic_version="1", semantic_sha256=s.digest(entry), manifest_sha256=s.digest(stage))
        registry = dict(contract=m.CONTRACT, semantic=semantic, releases=[record])
        for attr, val in (("STAGE_SHA", s.digest(stage)), ("SEMANTIC_SHA", s.digest(entry)),
                          ("MAPPING_SHA", s.digest(mapping)), ("SCOPE_SHA", s.digest(scope))):
            patch.object(cp, attr, val).start()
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
        self.record, self.blobs = cp.prepare(self.stage, *KEY, BASE)
        self.manifest = f.parse(self.blobs["manifest.json"])
        self.original = f.parse(self.blobs["facts.json"])
        self.quality = {KEY:review | dict(contract=cp.CONTRACT, manifest_sha256=self.record["manifest_sha256"],
            semantic_sha256=cp.SEMANTIC_SHA, staging_manifest_sha256=cp.STAGE_SHA,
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
        return cp.validate(self.record, *KEY, self.reader)

    def repin(self):
        self.blobs["manifest.json"] = f.json_bytes(self.manifest)
        self.record["manifest_sha256"] = f.digest(self.blobs["manifest.json"])
        self.quality[KEY]["manifest_sha256"] = self.record["manifest_sha256"]

    def replace_rows(self, rows):
        descriptors, blobs = cp.make_assets(rows)
        self.manifest["artifacts"] = descriptors
        self.blobs.update(blobs)
        self.repin()

    def test_exact_one_point_roundtrip_and_distinct_edition(self):
        result = self.verify()
        row = result.facts[0]
        self.assertIsInstance(result, cp.VerifiedCensusBase)
        self.assertTrue(result.publication)
        self.assertEqual(len(result.facts), 1)
        self.assertEqual((row["value"],row["precision_persons"],row["period_id"],row["reference_date"],
                          row["source_locator"],row["original_reference_label"],row["geography_code"]),
                         (17000,1000,"2025","2025-10-01",a.LOCATOR,a.DATE_TOKEN,t.GEO))
        self.assertEqual(row["observation_type"],"rounded_final_census_base_benchmark")
        self.assertEqual(row["methodology_boundary"],"new_census_base")
        self.assertEqual(len(result.boundaries),1)
        self.assertEqual(result.comparison_policy,cp.POLICY)
        self.assertEqual(result.language_policy,cp.LANGUAGE_POLICY)
        self.assertEqual(result.revision_notice,cp.REVISION_NOTICE)
        self.assertIsNone(result.revision_notice["correction_release_date"])
        self.assertEqual(len(result.display),12)
        self.assertEqual({x["language"] for x in result.display},{"en","ja"})
        self.assertEqual(list(result.facts),pq.read_table(io.BytesIO(self.blobs["facts.parquet"])).to_pylist())
        self.assertEqual(list(csv.DictReader(io.StringIO(gzip.decompress(self.blobs["facts.csv.gz"]).decode()))),
                         [{k:str(v) for k,v in row.items()} for row in result.facts])
        self.assertEqual(cp.prepare(self.stage,*KEY,BASE),(self.record,self.blobs))
        self.assertEqual(set(self.blobs),{"manifest.json",*p.FORMATS})
        self.assertNotIn(b'"raw_json"',self.blobs["facts.json"])

    def test_independent_c_d_and_expiry_before_fact_reads(self):
        review = self.quality.pop(KEY)
        with self.assertRaisesRegex(ValueError,"separate public release quality"):
            self.verify()
        self.assertEqual(self.reads,[BASE+"manifest.json"])
        self.quality[KEY] = review
        self.reads.clear()
        target = next(iter(self.translations))
        translation = self.translations.pop(target)
        with self.assertRaisesRegex(ValueError,"translation review"):
            self.verify()
        self.assertEqual(self.reads,[BASE+"manifest.json"])
        self.translations[target] = translation | dict(translation_sha256="0"*64)
        with self.assertRaisesRegex(ValueError,"bind translation"):
            self.verify()
        self.translations[target] = translation
        review["manifest_sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError,"quality review differs"):
            self.verify()
        review["manifest_sha256"] = self.record["manifest_sha256"]
        review["expires"] = str(s.date_today())
        with self.assertRaisesRegex(ValueError,"Stale"):
            self.verify()
        review["expires"] = str(s.date_today()+timedelta(days=25))
        self.rights[KEY][a.SOURCE]["expires"] = str(s.date_today())
        with self.assertRaisesRegex(ValueError,"Stale"):
            self.verify()
        self.assertTrue(all(uri == BASE+"manifest.json" for uri in self.reads))

    def test_wrong_identity_or_location_before_read(self):
        for record,key in ((dict(self.record,contract=p.CONTRACT),KEY),
            (self.record,("demographics.estimates.historical.jacorrected","1")),
            (self.record,ap.r.KEY),(self.record,(KEY[0],"2")),
            (dict(self.record,base_uri="https://wrong.example/"),KEY)):
            with self.subTest(record=record,key=key), self.assertRaises(ValueError):
                cp.validate(record,*key,self.reader)
        for verify in (ap.validate,hp.validate,p.validate):
            with self.assertRaises(ValueError):
                verify(self.record,*KEY,self.reader)
        self.assertEqual(self.reads,[])

    def test_repinned_manifest_metadata_or_policy_cannot_change_scope(self):
        original=deepcopy(self.manifest)
        mutations=[
            lambda j:j["boundaries"].clear(),
            lambda j:j["comparison_policy"].update(automatic_comparisons=True),
            lambda j:j["comparison_policy"].update(cross_edition_comparisons=True),
            lambda j:j["comparison_policy"].update(joins=["unsupported"]),
            lambda j:j["comparison_policy"].update(display_points_only=False),
            lambda j:j["language_policy"].update(unreviewed_languages=[]),
            lambda j:j["revision_notice"].update(status="released"),
            lambda j:j["revision_notice"].update(correction_release_date="2027-04-01"),
            lambda j:j["revision_notice"].update(product="annual_population"),
            lambda j:j["revision_notice"].update(last_period="2025-10"),
            lambda j:j["source_mapping"]["profile"]["periods"][a.DATE_TOKEN].update(reference="2025-09-01"),
            lambda j:j["private_staging_evidence"]["coverage"]["periods"].append(t.period(2026)),
            lambda j:j["display_targets"].pop(),
            lambda j:j.update(rights_review_sha256="0"*64),
            lambda j:j.update(staging_plan_review_sha256="0"*64)]
        for mutate in mutations:
            self.manifest=deepcopy(original)
            mutate(self.manifest)
            self.repin()
            with self.subTest(mutation=mutate), self.assertRaises(ValueError):
                self.verify()
        self.assertTrue(all(uri == BASE+"manifest.json" for uri in self.reads))

    def test_repinned_fact_rejects_wrong_precision_census_enumeration_and_other_editions(self):
        # Synthetic stand-in substitutions: unrounded enumeration, old-base
        # monthly and provisional values. Even a re-encoded/pinned manifest
        # cannot change the reviewed stage bytes.
        for key,value in (("reference_date","2025-09-01"),("period_id","2024"),("geography_code","other"),
            ("source_locator","J20"),("original_reference_label","monthly"),("observation_type","exact_census"),
            ("methodology_boundary","none"),("segment_id","merged"),("precision_persons",1),
            ("value",16550),("value",18000),("value",19000),("state","unknown"),
            ("vintage_id","0"*64),("unit","thousand_person"),("source_revision","2020-base")):
            rows=deepcopy(self.original)
            rows[0][key]=value
            self.replace_rows(rows)
            with self.subTest(key=key,value=value), self.assertRaises(ValueError):
                self.verify()
        for rows in ([],self.original+self.original):
            self.replace_rows(rows)
            with self.assertRaises(ValueError):
                self.verify()

    def test_asset_drift_and_private_reader(self):
        with TemporaryDirectory() as td:
            target=Path(td)/"candidate"
            p.write_private(target,self.record,self.blobs)
            audit=cp.inspect_private(target,*KEY)
            self.assertFalse(audit["publication"])
            self.assertEqual((audit["rows"],audit["methodology_boundaries"],audit["reference_date"],
                              audit["precision_persons"]),(1,1,"2025-10-01",1000))
            (target/"release"/"facts.csv.gz").write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                cp.validate_local(target,*KEY)
            (target/"release"/"facts.csv.gz").write_bytes(self.blobs["facts.csv.gz"])
            (target/"release"/"raw.xlsx").touch()
            with self.assertRaisesRegex(ValueError,"raw/private"):
                cp.validate_local(target,*KEY)
        self.blobs["facts.parquet"]+=b"tampered"
        with self.assertRaises(ValueError):
            self.verify()
