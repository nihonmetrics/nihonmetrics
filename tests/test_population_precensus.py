"""Synthetic-only fixtures for the pre-census render checkpoint."""
import unittest
from copy import deepcopy
from unittest.mock import patch

from nihonmetrics import federation as f, multisource as m, population_precensus as p, rights


def fictional_capture():
    # Invented tiny counts unrelated to the actual Yearbook observations.
    # Exercise shape and historical metadata, not historical data.
    return dict(capture_kind="official_pdf_rendered_table_observation",
        capture_time_utc=p.RETRIEVED, source=deepcopy(p.SOURCE), qa=deepcopy(p.QA),
        observed_rows=[dict(year=y, era_cell=p.era_cell(y), pdf_page=8 if y <= 1896 else 9,
                            total_thousand=20+i, male_thousand=10, female_thousand=10+i)
                       for i,y in enumerate(p.CAPTURE_YEARS)],
        diagnostic_1920_b=dict(year=1920, pdf_page=10, table="2-1B", reference_date="1920-10-01",
                               total_thousand=123, marker="a)", contributes=False))


class TestPrecensus(unittest.TestCase):
    def setUp(self):
        self.capture = fictional_capture()
        self.blob = f.json_bytes(self.capture)
        self.terms = b"fictional test terms"
        self.sha = f.digest(self.blob)

    def test_selected_rows_and_precision(self):
        rows = p.extract(self.capture, self.sha)
        self.assertEqual(len(rows), 48)
        self.assertEqual([r["period_id"] for r in rows], [str(y) for y in p.YEARS])
        for raw, row in zip(self.capture["observed_rows"], rows):
            self.assertEqual(row["value_person"], raw["total_thousand"] * 1000)
            self.assertEqual(row["source_value_thousand"], raw["total_thousand"])
            self.assertEqual(row["precision_persons"], 1000)
            self.assertEqual(row["rendered_row_sha256"], f.digest(f.json_bytes(raw)))
            self.assertEqual(row["classification"], "private_unadmitted_rendered_evidence")
            self.assertEqual(row["geography_code"], p.GEO)
            self.assertNotIn("male_thousand", row)
        self.assertNotIn("1920", [r["period_id"] for r in rows])

    def test_calendar_methodology_and_page_boundaries(self):
        rows = {r["period_id"]:r for r in p.extract(self.capture, self.sha)}
        self.assertEqual(rows["1872"]["reference_date_gregorian"], "1872-03-08")
        self.assertTrue(all(r["reference_date_gregorian"] == y+"-01-01"
                            for y,r in rows.items() if y != "1872"))
        self.assertEqual(rows["1898"]["methodology_segment"], "linked_forward_1872_1898")
        self.assertEqual(rows["1899"]["methodology_segment"], "linked_backward_1899_1919")
        self.assertIn("printed p.38", rows["1896"]["source_locator"])
        self.assertIn("printed p.39", rows["1897"]["source_locator"])
        self.assertEqual(rows["1912"]["source_era_cell"], "45")
        self.assertEqual(rows["1913"]["source_era_cell"], "大正2年")

    def test_inventory_drift(self):
        for mutation in (
            lambda c: c["observed_rows"].pop(0),
            lambda c: c["observed_rows"].append(c["observed_rows"][0]),
            lambda c: c["observed_rows"].__setitem__(1, c["observed_rows"][0]),
            lambda c: c["observed_rows"].reverse(),
            lambda c: c["observed_rows"][0].update(year=1873),
            lambda c: c["observed_rows"][0].update(era_cell="wrong"),
            lambda c: c["observed_rows"][0].update(pdf_page=9),
        ):
            with self.subTest(mutation=mutation):
                c = deepcopy(self.capture)
                mutation(c)
                with self.assertRaises(ValueError):
                    p.extract(c, self.sha)

    def test_missing_invalid_or_inconsistent_numbers(self):
        for v in (None, 0, -1, True, 20.0, "20", 2**63, 21):
            with self.subTest(value=v):
                c = deepcopy(self.capture)
                c["observed_rows"][0]["total_thousand"] = v
                with self.assertRaises(ValueError):
                    p.extract(c, self.sha)
        c = deepcopy(self.capture)
        del c["observed_rows"][0]["male_thousand"]
        with self.assertRaises(ValueError):
            p.extract(c, self.sha)

    def test_definition_or_source_drift(self):
        for key, val in (("unit","person"), ("scope","modern all persons"),
                         ("edition","other edition"), ("column_ja","男"),
                         ("table","2-1B"), ("original_pdf_sha256","a"*64),
                         ("publication_announcement","2027-01-01"), ("url","https://example.invalid")):
            with self.subTest(key=key):
                c = deepcopy(self.capture)
                c["source"][key] = val
                with self.assertRaises(ValueError):
                    p.extract(c, self.sha)

    def test_diagnostic_is_never_a_contribution(self):
        for key, val in (("reference_date","1920-01-01"), ("table","2-1A"),
                         ("contributes",True), ("contributes",0), ("marker",""), ("total_thousand",None)):
            with self.subTest(key=key):
                c = deepcopy(self.capture)
                c["diagnostic_1920_b"][key] = val
                with self.assertRaises(ValueError):
                    p.extract(c, self.sha)

    def test_exact_compression_roundtrip(self):
        rows = p.extract(self.capture, self.sha)
        for fmt in ("json","csv.gz","parquet"):
            with self.subTest(format=fmt):
                blob = p.encode(rows, fmt)
                self.assertEqual(p.decode(blob, fmt), rows)
                self.assertEqual(p.encode(rows, fmt), blob)

    def test_unpinned_rendered_observation_denied(self):
        with self.assertRaisesRegex(ValueError, "Changed or unpinned"):
            p.build(self.blob, self.terms)
        with patch.multiple(p, CAPTURE_BYTES=len(self.blob), CAPTURE_SHA=self.sha):
            with self.assertRaisesRegex(ValueError, "Changed earlier terms"):
                p.build(self.blob, self.terms)

    def test_private_artifact_preview_cannot_be_admitted(self):
        # Only stand-in capture/terms pins are patched; real review inventory and
        # production validator are not changed, not even in synthetic tests.
        with patch.multiple(p, CAPTURE_BYTES=len(self.blob), CAPTURE_SHA=self.sha,
                            TERMS_SHA=f.digest(self.terms)):
            artifacts = p.build(self.blob, self.terms)
            self.assertEqual(p.build(self.blob, self.terms), artifacts)
        audit = f.parse(artifacts["checkpoint-audit.json"])
        meta = f.parse(artifacts["checkpoint-metadata.json"])
        self.assertEqual(audit["records"], 48)
        self.assertFalse(audit["staging_candidate_ready"])
        self.assertIsNone(audit["original_pdf_sha256"])
        self.assertFalse(meta["publication_enabled"])
        self.assertFalse(meta["admission_enabled"])
        self.assertEqual(meta["coverage"]["missing_years"], [])
        self.assertEqual([b["year"] for b in meta["coverage"]["breaks"]], [1872,1873,1899])
        self.assertEqual(set(meta["language_drafts"]), {"en","ja","zh","ko"})
        self.assertTrue(all(v["state"] == "needs_review" for v in meta["language_drafts"].values()))
        self.assertEqual(audit["admission_denials"]["rights"], "Missing or unexpected fields")
        with self.assertRaises(ValueError):
            m.check_registry(meta)
        # Exact original-file A/B cannot make an observation-only checkpoint admissible.
        self.assertIn((p.DATASET,"1"), rights.REVIEWS)
        self.assertIn((p.DATASET,"1"), m.PLAN_REVIEWS)
        self.assertNotIn(p.extract, m.OFFICIAL_ADAPTERS.values())
        self.assertNotIn("manifest.json", artifacts)
        self.assertNotIn("registry.json", artifacts)

if __name__ == "__main__":
    unittest.main()
