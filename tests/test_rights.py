"""All review evidence is fictional and scoped to these tests."""
import json
import subprocess
import sys
import unittest
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from nihonmetrics.rights import check_rights
from nihonmetrics.validate import ROOT, validate


class RightsTests(unittest.TestCase):
    def setUp(self):
        self.today = datetime.now(timezone.utc).date()
        self.source = dict(
            publisher="Mock Bureau", table_id="A", source_url="https://example.invalid/A",
            revision="r1", released="2020-01-01", retrieved="2020-02-01T00:00:00Z",
            snapshot_sha256="a"*64, coverage="1990–2019 annual", gaps="1993 missing",
            terms_url="https://example.invalid/terms", terms_revision="mock-v1",
            terms_sha256="b"*64, license="PDL-1.0", citation="Mock Bureau A, r1",
            transformation="NihonMetrics converted units", route="api", api_credit="Mock API credit",
        )
        self.request = dict(dataset_id="mock.count", version="1", sources={"archive": self.source})
        self.review = dict(
            reviewer="Mock reviewer", status="approved", exceptions="cleared",
            evidence_url="https://example.invalid/review", reviewed=str(self.today),
            expires=str(self.today + timedelta(days=30)), redistribution=True,
            adaptation=True, compatible=True, scope=deepcopy(self.source),
        )
        self.reviews = {"archive": self.review}
        self.registry = {("mock.count", "1"): self.reviews}
        self.enterContext(patch("nihonmetrics.rights.REVIEWS", self.registry))

    def test_mock_api_and_download(self):
        check_rights(self.request)
        for obj in (self.source, self.review["scope"]):
            obj.update(route="download", api_credit=None)
        check_rights(self.request)

    def test_every_field_required(self):
        for record in (self.request, self.source, self.review):
            for key in list(record):
                with self.subTest(key=key):
                    value = record.pop(key)
                    with self.assertRaises(ValueError):
                        check_rights(self.request)
                    record[key] = value

    def test_no_self_approval_or_wrong_release(self):
        for change in (dict(status="approved"), dict(version="2"), dict(dataset_id="other"),
                       dict(sources={}), dict(sources=[]), dict(synthetic=True)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                check_rights(self.request | change)

    def test_each_historical_input_must_match(self):
        self.request["sources"]["recent"] = dict(self.source, revision="r2", coverage="2020")
        with self.assertRaises(ValueError):
            check_rights(self.request)
        self.reviews["recent"] = dict(self.review, scope=deepcopy(self.request["sources"]["recent"]))
        check_rights(self.request)
        self.review["status"] = "pending"
        with self.assertRaises(ValueError):
            check_rights(self.request)
        del self.request["sources"]["archive"]
        with self.assertRaises(ValueError):
            check_rights(self.request)

    def test_scope_drift(self):
        for key in self.source:
            with self.subTest(key=key), patch.dict(self.source, {key: "changed"}):
                with self.assertRaisesRegex(ValueError, "audited scope"):
                    check_rights(self.request)

    def test_even_matching_invalid_evidence_fails(self):
        for change in (dict(license="Apache-2.0"), dict(license="unknown"), dict(citation=" "),
                       dict(api_credit=None), dict(api_credit=" "), dict(route="unknown"),
                       dict(terms_url="http://example.invalid"), dict(terms_revision=""),
                       dict(released="2021-01-01"), dict(retrieved="yesterday"),
                       dict(snapshot_sha256="bad"), dict(terms_sha256="G"*64),
                       dict(transformation=""), dict(gaps="")):
            with self.subTest(change=change), patch.dict(self.source, change), \
                    patch.dict(self.review["scope"], change), self.assertRaises(ValueError):
                check_rights(self.request)

    def test_unverified_or_stale_decision(self):
        tomorrow = str(self.today + timedelta(days=1))
        for change in (dict(status="pending"), dict(status="revoked"), dict(exceptions="unknown"),
                       dict(redistribution=False), dict(compatible=False), dict(adaptation=1),
                       dict(reviewer=" "), dict(expires=str(self.today)), dict(reviewed=tomorrow),
                       dict(expires=str(self.today + timedelta(days=366))), dict(reviewed="2019-01-01")):
            with self.subTest(change=change), patch.dict(self.review, change), self.assertRaises(ValueError):
                check_rights(self.request)

    def test_cli_rejects_unregistered_release_and_duplicate_keys(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "rights.json"
            for payload, reason in [(json.dumps(self.request), "No exact audited"),
                                    ('{"sources":{}, "sources":{}}', "Duplicate JSON key")]:
                path.write_text(payload, encoding="utf-8")
                result = subprocess.run([sys.executable, "-m", "nihonmetrics.validate",
                                         "--rights", str(path)], cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(result.returncode, 2)
                self.assertIn(reason, result.stderr)

    def test_synthetic_flag_cannot_clear_substituted_data(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "fixtures").mkdir()
            original = (ROOT / "fixtures/demo.csv").read_bytes()
            (root / "fixtures/demo.csv").write_bytes(original.replace(b"12", b"13"))
            with self.assertRaisesRegex(ValueError, "Unreviewed synthetic"):
                validate(root)
