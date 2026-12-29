"""Research evidence is not data verification or permission."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

from nihonmetrics import semantic
from nihonmetrics import source_candidates as c
from nihonmetrics.rights import check_rights


class SourceCandidateTests(unittest.TestCase):
    def setUp(self):
        self.records = {r["legacy_id"]: r for r in c.validate_directory()}
        self.census = self.records["pop.census"]
        self.vital = self.records["pop.vital"]
        self.life = self.records["pop.life"]
        self.estimates = self.records["pop.estimates"]

    def reject(self, record, path, replacement):
        clone = copy.deepcopy(record)
        parent = clone
        for k in path[:-1]:
            parent = parent[k]
        parent[path[-1]] = replacement
        with self.assertRaises(ValueError):
            c.validate_candidate(clone)

    def test_schema_and_records(self):
        Draft202012Validator.check_schema(c.SCHEMA)
        self.assertEqual(set(self.records), set(c.IDENTITIES))
        self.assertTrue(all(not r["acquisition"]["payload_acquired"] for r in self.records.values()))
        self.assertTrue(all(not r["acquisition"]["publication_allowed"] for r in self.records.values()))

    def test_axes_and_gaps(self):
        axis = self.vital["evidence"]["tables"][0]["axis"]
        self.assertEqual(len(axis["observed_periods"]), 123)
        self.assertEqual([g["period"] for g in axis["gaps"]], ["1944", "1945", "1946"])
        self.assertIn("1945", self.census["evidence"]["tables"][0]["axis"]["observed_periods"])
        self.assertEqual(len(self.census["evidence"]["tables"][0]["axis"]["revision_variants"]), 2)
        self.assertEqual(self.estimates["evidence"]["tables"][3]["axis"]["observed_periods"], [])
        self.assertEqual(self.life["evidence"]["tables"][0]["axis"]["observed_periods"], [str(y) for y in range(2007, 2026)])

    def test_unverified_table_id_or_catalog_url(self):
        for k, value in (("id", "0000000000"), ("url", "https://www.e-stat.go.jp/dbview?sid=0000000000")):
            with self.subTest(k=k):
                self.reject(self.census, ["evidence", "tables", 0, k], value)

    def test_unverified_ranges_or_filled_gap(self):
        for path, value in ((["earliest"], "1898"), (["latest"], "2025"),
                            (["gaps"], []), (["observed_periods"], [str(y) for y in range(1899, 2025)])):
            self.reject(self.vital, ["evidence", "tables", 0, "axis", *path], value)

    def test_archive_title_is_not_verified_axis(self):
        self.reject(self.estimates, ["evidence", "tables", 3, "axis", "observed_periods"],
                    [str(y) for y in range(1920, 2001)])

    def test_population_scope_and_geography(self):
        self.reject(self.vital, ["evidence", "tables", 0, "population_scope"], "All residents")
        self.reject(self.census, ["evidence", "geography", "source_codes"], ["00000"])
        self.reject(self.life, ["evidence", "tables", 0, "geography"], ["prefecture"])

    def test_revision_and_publication(self):
        self.reject(self.census, ["evidence", "tables", 0, "published_jst"], "2026-12-29T00:00:00+09:00")
        self.reject(self.census, ["evidence", "tables", 0, "axis", "revision_variants"], [])

    def test_missing_rights_or_credit(self):
        for key in ("publisher_policy_url", "portal_url", "api_credit_url", "api_credit_ja", "exact_table_notes", "attribution"):
            clone = copy.deepcopy(self.vital)
            del clone["evidence"]["rights"][key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                c.validate_candidate(clone)
        self.reject(self.vital, ["evidence", "rights", "attribution"], [])
        self.reject(self.vital, ["evidence", "rights", "exceptions_status"], "cleared")

    def test_no_fake_retrieval_or_approval(self):
        self.reject(self.census, ["acquisition", "payload_acquired"], True)
        self.reject(self.census, ["acquisition", "publication_allowed"], True)
        self.reject(self.census, ["acquisition", "snapshot_sha256"], "0" * 64)
        self.reject(self.vital, ["evidence", "rights", "reviewer"], "Imaginary reviewer")
        self.reject(self.vital, ["evidence", "rights", "rights_scope_sha256"], "0" * 64)
        with self.assertRaises(ValueError):
            check_rights(self.census)
        with self.assertRaises(ValueError):
            semantic.validate_registry(self.census)

    def test_primary_language_and_evidence(self):
        self.reject(self.census, ["evidence", "primary_sources"], [])
        self.reject(self.census, ["evidence", "primary_sources", 0, "language"], "ja")

    def test_translation_provenance(self):
        for path, value in ((["localized", "ko", "state"], "verified"),
                            (["localized", "zh", "provenance", "method"], "source"),
                            (["localized", "en", "provenance", "source_definition_sha256"], "0" * 64),
                            (["localized", "ja", "definition"], "改訂")):
            self.reject(self.census, ["semantic_draft", *path], value)
        clone = copy.deepcopy(self.census)
        del clone["semantic_draft"]["localized"]["zh"]
        with self.assertRaises(ValueError):
            c.validate_candidate(clone)

    def test_field_scope_and_ids(self):
        self.reject(self.estimates, ["semantic_draft", "fields", 0, "id"], "unrelated.dataset.field")
        self.reject(self.estimates, ["semantic_draft", "fields", 0, "source_columns", 0, "original_field"], "Invented")
        self.reject(self.estimates, ["semantic_draft", "fields", 0, "source_columns", 0, "source_id"], "000040526975")
        self.reject(self.estimates, ["semantic_draft", "row_grain"], ["demographics.estimates.period"])
        self.reject(self.estimates, ["semantic_draft", "fields"], self.estimates["semantic_draft"]["fields"] * 2)

    def test_units_denominator_and_join_policy(self):
        self.reject(self.life, ["semantic_draft", "indicators", 0, "measure", "unit"], "person")
        self.reject(self.life, ["semantic_draft", "indicators", 0, "measure", "denominator"], None)
        self.reject(self.vital, ["semantic_draft", "indicators", 0, "measure", "population_id"], "demographics.allresidents")
        self.reject(self.life, ["semantic_draft", "indicators", 0, "measure", "denominator", "population_id"], "demographics.actualresidents")
        self.reject(self.census, ["semantic_draft", "missingness", "zero_is_missing"], True)
        self.reject(self.census, ["semantic_draft", "join_policy"], "allow")

    def test_directory_cli_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            for file in c.DIRECTORY.glob("*.json"):
                Path(tmp, file.name).write_bytes(file.read_bytes())
            path = Path(tmp, "pop.vital.json")
            record = json.loads(path.read_text())
            record["evidence"]["tables"][0]["id"] = "0000000000"
            path.write_text(json.dumps(record), encoding="utf-8")
            run = subprocess.run([sys.executable, "-m", "nihonmetrics.validate",
                                  "--source-candidates", tmp], capture_output=True, text=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn("Unpinned source evidence", run.stderr)
            path.unlink()
            with self.assertRaises(ValueError):
                c.validate_directory(Path(tmp))


if __name__ == "__main__":
    unittest.main()
