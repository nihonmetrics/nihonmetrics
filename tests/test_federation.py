import unittest
from copy import deepcopy
from datetime import datetime, timezone
from unittest.mock import patch

from nihonmetrics import federation as f
from tests.federation_fixture import build, verify_reference


class FederationTests(unittest.TestCase):
    def setUp(self):
        self.registry, self.manifests, self.blobs, self.reviews = build()
        self.enterContext(patch("nihonmetrics.rights.REVIEWS", self.reviews))
        self.record = self.registry["releases"][1]
        self.key = self.record["dataset_id"], self.record["version"]
        self.base = self.record["base_uri"]
        self.manifest = self.manifests[self.key]

    def resolve(self):
        return f.resolve(self.registry, *self.key, self.blobs.__getitem__)

    def repin(self):
        blob = f.json_bytes(self.manifest)
        self.blobs[self.base+"manifest.json"] = blob
        self.record["manifest_sha256"] = f.digest(blob)

    def test_committed_reference_and_formats(self):
        releases = verify_reference()
        self.assertEqual(len(releases), 3)
        self.assertEqual(sum(len(r.downloads) for r in releases), 10)
        self.assertEqual(releases[0].rows[0][2], 1)
        self.assertEqual(releases[1].rows[0][2], 2)
        self.assertEqual(releases[1].rows[1][2], 0)
        self.assertIsNone(releases[1].rows[2][2])
        self.assertEqual(releases[2].rows[0][0], "2000-11")
        self.assertNotEqual(releases[0].manifest_sha256, releases[1].manifest_sha256)
        for release in releases:
            self.assertTrue(release.citations[0].startswith("Fictional"))
            for fmt, location, checksum, payload in release.downloads:
                self.assertEqual(f.digest(payload), checksum)
                self.assertEqual(f.encode(f.decode(payload, fmt), fmt), payload)

    def test_two_builds_byte_identical(self):
        self.assertEqual(build()[:3], build()[:3])

    def test_relocate_both_domains_and_every_version(self):
        old = deepcopy(self.registry)
        before = [f.resolve(old, r["dataset_id"], r["version"], self.blobs.__getitem__)
                  for r in old["releases"]]
        for i, record in enumerate(self.registry["releases"]):
            base = record["base_uri"]
            new = "https://unrelated.example.invalid/assets/"+str(i)+"/"
            for url in list(self.blobs):
                if url.startswith(base):
                    self.blobs[new+url[len(base):]] = self.blobs.pop(url)
            record["base_uri"] = new
        f.check_registry(self.registry, previous=old)
        after = [f.resolve(self.registry, r["dataset_id"], r["version"], self.blobs.__getitem__)
                 for r in self.registry["releases"]]
        for a, b in zip(before, after):
            self.assertEqual((a.dataset_id, a.version, a.manifest_sha256, a.rows, a.citations),
                             (b.dataset_id, b.version, b.manifest_sha256, b.rows, b.citations))
            self.assertEqual([(d[0], d[2], d[3]) for d in a.downloads],
                             [(d[0], d[2], d[3]) for d in b.downloads])

    def test_catalog_extension_does_not_rehash_existing_dataset(self):
        before = f.catalog_digest(self.registry["catalog"], self.key[0])
        catalog = deepcopy(self.registry["catalog"])
        catalog["datasets"]["mock.demographics.another"] = deepcopy(catalog["datasets"][self.key[0]])
        self.assertEqual(before, f.catalog_digest(catalog, self.key[0]))

    def test_unknown_release_and_duplicate_version(self):
        with self.assertRaises(ValueError):
            f.resolve(self.registry, self.key[0], "3", self.blobs.__getitem__)
        self.registry["releases"].append(deepcopy(self.record))
        with self.assertRaisesRegex(ValueError, "version conflict"):
            self.resolve()

    def test_immutable_version_conflict_even_if_rehashed(self):
        old = deepcopy(self.registry)
        self.manifest["revision_note"] = "Silent rewrite"
        self.repin()
        with self.assertRaisesRegex(ValueError, "Immutable release"):
            f.check_registry(self.registry, previous=old)

    def test_missing_predecessor_and_mismatched_predecessor_bytes(self):
        self.blobs[self.registry["releases"][0]["base_uri"]+"manifest.json"] += b" "
        with self.assertRaisesRegex(ValueError, "Predecessor checksum"):
            self.resolve()
        self.record["previous_sha256"] = "a"*64
        with self.assertRaisesRegex(ValueError, "predecessor"):
            self.resolve()

    def test_manifest_asset_and_raw_checksum_mismatch(self):
        for url in (self.base+"manifest.json", self.base+"raw-snapshot.json",
                    self.base+"raw-terms.txt",
                    self.base+self.manifest["partitions"][0]["artifacts"]["parquet"]["path"]):
            with self.subTest(url=url), patch.dict(self.blobs, {url:self.blobs[url]+b"x"}):
                with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                    self.resolve()

    def test_bad_dependencies_including_join_and_catalog_version(self):
        for change in ({"core":"2.0.0"}, {"catalog":"0.9.0"}, {"encoder":"other"},
                       {"joins":["mock.economy.counts"]}, {"datasets":[{"version":"1"}]}):
            with self.subTest(change=change), patch.dict(self.manifest["dependencies"], change):
                self.repin()
                with self.assertRaisesRegex(ValueError, "dependency or unsupported join"):
                    self.resolve()

    def test_unapproved_expired_incompatible_and_revised_rights(self):
        review = self.reviews[self.key]["archive"]
        for change in ({"status":"pending"}, {"compatible":False},
                       {"expires":str(datetime.now(timezone.utc).date())}):
            with self.subTest(change=change), patch.dict(review, change):
                with self.assertRaises(ValueError):
                    self.resolve()
        with patch("nihonmetrics.rights.REVIEWS", {}), self.assertRaisesRegex(ValueError, "No exact audited"):
            self.resolve()
        self.manifest["rights"]["sources"]["archive"]["citation"] = "Changed citation"
        self.repin()
        with self.assertRaisesRegex(ValueError, "audited scope"):
            self.resolve()

    def test_no_official_or_unregistered_domain(self):
        self.manifest["synthetic"] = False
        self.repin()
        with self.assertRaisesRegex(ValueError, "manifest identity"):
            self.resolve()
        self.registry["catalog"]["datasets"][self.key[0]]["domain"] = "official"
        with self.assertRaisesRegex(ValueError, "Unregistered synthetic domain"):
            self.resolve()

    def test_semantic_id_and_missing_language(self):
        spec = self.registry["catalog"]["datasets"][self.key[0]]
        spec["fields"]["value"]["id"] = "other.id"
        with self.assertRaisesRegex(ValueError, "Invalid field"):
            self.resolve()
        spec["fields"]["value"]["id"] = self.key[0]+".value"
        del spec["fields"]["value"]["localized"]["ko"]
        with self.assertRaises(ValueError):
            self.resolve()

    def test_gaps_and_missingness_and_history_shrink(self):
        spec = self.registry["catalog"]["datasets"][self.key[0]]
        rows = f.parse(self.blobs[self.base+"raw-snapshot.json"])
        for bad in ([rows[0], *rows], rows[:-1], [dict(rows[0], value=None), *rows[1:]],
                    [*rows[:2], dict(rows[2], value=0), rows[3]]):
            with self.subTest(rows=bad), self.assertRaises(ValueError):
                f.checked_rows(bad, spec, 1998, 2002, {2000})
        self.manifest["coverage"]["earliest"] = "1999"
        self.repin()
        with self.assertRaisesRegex(ValueError, "coverage shrank"):
            self.resolve()

    def test_mismatched_decoded_formats_with_valid_hash(self):
        asset = self.manifest["partitions"][0]["artifacts"]["parquet"]
        url = self.base+asset["path"]
        rows = f.decode(self.blobs[url], "parquet")
        rows[0]["value"] += 1
        payload = f.encode(rows, "parquet")
        asset.update(f.descriptor(asset["path"], payload))
        self.blobs[url] = payload
        self.repin()
        with self.assertRaisesRegex(ValueError, "different rows"):
            self.resolve()

    def test_mismatched_row_count_and_compression(self):
        asset = self.manifest["partitions"][0]["artifacts"]["csv.gz"]
        for change in ({"rows":123}, {"compression":"none"}, {"schema":"2.0.0"},
                       {"path":"../evil.csv.gz"}):
            with self.subTest(change=change), patch.dict(asset, change):
                self.repin()
                with self.assertRaises(ValueError):
                    self.resolve()

    def test_partition_overlap(self):
        self.manifest["partitions"][1]["start"] = "2000"
        self.repin()
        with self.assertRaisesRegex(ValueError, "Partition overlap"):
            self.resolve()

    def test_duplicate_json_key_and_path(self):
        with self.assertRaisesRegex(ValueError, "Duplicate JSON"):
            f.parse(b'{"version":"1","version":"2"}')
        for path in ("../x", "a//b", "https://example.invalid/x", "x%2f..", "/x", "x?y"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                f.safe_path(path)
