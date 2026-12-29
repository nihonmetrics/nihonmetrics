import unittest, json, copy
from nihonmetrics.validate import ROOT, check_schema, validate
class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.meta=json.loads((ROOT/"fixtures/metadata.json").read_text())
        self.schema=json.loads((ROOT/"schema/indicator.schema.json").read_text())
    def test_fixture(self): self.assertEqual(validate(),2)
    def test_missing_language(self):
        del self.meta["localized"]["zh"]
        with self.assertRaises(ValueError): check_schema(self.schema,self.meta)
    def test_missing_source_label(self):
        del self.meta["source"]["original_ja_label"]
        with self.assertRaises(ValueError): check_schema(self.schema,self.meta)
    def test_bad_review_flag(self):
        self.meta["localized"]["ko"]["human_review"]="yes"
        with self.assertRaises(ValueError): check_schema(self.schema,self.meta)
    def test_wrong_datatype(self):
        self.meta["datatype"]="undocumented"
        with self.assertRaises(ValueError): check_schema(self.schema,self.meta)
