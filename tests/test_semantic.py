"""Semantic registry, history, evidence and real #7 validator integration tests."""
import subprocess
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from jsonschema import Draft202012Validator

from nihonmetrics import federation as f, semantic as s
from tests.semantic_fixture import build_reference, verify_reference, WAGE_ROWS


class SemanticTests(unittest.TestCase):
    def setUp(self):
        self.reg, self.fed, self.blobs, self.reviews = build_reference()
        self.entries, self.bindings = s.validate_registry(self.reg)
        self.population = self.entries[("mock.demographics.counts","1")]
        self.wage = self.entries[("mock.economy.wages","1")]
        self.record = self.fed["releases"][0]
        self.key = self.record["dataset_id"],self.record["version"]

    def resolve(self):
        with patch("nihonmetrics.rights.REVIEWS",self.reviews):
            return f.resolve_semantic(self.fed,self.reg,*self.key,self.blobs.__getitem__)

    def test_schema_and_pinned_examples(self):
        Draft202012Validator.check_schema(s.SCHEMA)
        reg, releases = verify_reference()
        self.assertEqual(len(reg["entries"]),4)
        self.assertEqual(len(releases),3)
        self.assertTrue(all(r.synthetic for r in releases))
        self.assertEqual(releases[0].release.rows[1][2],0)
        self.assertEqual(releases[1].release.rows[0][2],2)
        self.assertEqual(releases[0].release.rows[2][3],"suppressed")
        self.assertEqual(releases[0].release.manifest_sha256,self.record["manifest_sha256"])

    def test_missing_or_unknown_field_rejected(self):
        with patch.dict(self.wage,{"unrecognized":True}),self.assertRaisesRegex(ValueError,"Semantic schema mismatch"):
            s.validate_registry(self.reg)
        for key in list(self.wage):
            with self.subTest(key=key):
                value=self.wage.pop(key)
                with self.assertRaises(ValueError):
                    s.validate_registry(self.reg)
                self.wage[key]=value

    def test_duplicate_and_bad_dataset_ids(self):
        self.reg["entries"].append(dict(self.wage,revision_note="duplicate"))
        with self.assertRaisesRegex(ValueError,"Duplicate semantic version"):
            s.validate_registry(self.reg)
        self.reg["entries"].pop()
        for bad in ("bad-ID","mock..economy","MOCK.economy.wages","mock.demographics.wages"):
            with self.subTest(bad=bad),patch.dict(self.wage,{"dataset_id":bad}),self.assertRaises(ValueError):
                s.validate_registry(self.reg)

    def test_duplicate_field_indicator_and_source_ids(self):
        for key in ("fields","indicators","sources"):
            with self.subTest(key=key):
                item=deepcopy(self.wage[key][0])
                if key=="sources":
                    item["table_label_ja"]+="改"
                else:
                    item["definition_ja"]+="改"
                self.wage[key].append(item)
                with self.assertRaisesRegex(ValueError,"Duplicate"):
                    s.validate_registry(self.reg)
                self.wage[key].pop()

    def test_field_role_and_column_provenance(self):
        field=self.wage["fields"][2]
        for change in ({"id":"mock.economy.wages.other"},{"role":"dimension"},
                       {"source_columns":[dict(source_id="unknown",original_field="x",label_ja="不明")]}):
            with self.subTest(change=change),patch.dict(field,change),self.assertRaises(ValueError):
                s.validate_registry(self.reg)

    def test_mean_unit_denominator_and_time(self):
        measure=self.wage["indicators"][0]["measure"]
        for change in ({"unit":"percent"},{"denominator":None},{"denominator":dict(measure["denominator"],unit="establishment")},
                       {"basis":"2000"},{"kind":"count"}):
            with self.subTest(change=change),patch.dict(measure,change),self.assertRaises(ValueError):
                s.validate_registry(self.reg)
        with patch.dict(self.wage["time"],{"frequency":"annual"}),self.assertRaisesRegex(ValueError,"frequency"):
            s.validate_registry(self.reg)
        with patch.dict(self.wage,{"row_grain":[self.wage["dataset_id"]+".period"]}),self.assertRaisesRegex(ValueError,"grain"):
            s.validate_registry(self.reg)

    def test_translation_languages_draft_provenance_and_flags(self):
        translations=self.wage["localized"]
        for lang in ("en","ja","zh","ko"):
            with self.subTest(lang=lang):
                removed=translations.pop(lang)
                with self.assertRaises(ValueError):
                    s.validate_registry(self.reg)
                translations[lang]=removed
        with patch.dict(translations,{"fr":translations["en"]}),self.assertRaises(ValueError):
            s.validate_registry(self.reg)
        for change in ({"state":"unsupported"},{"state":"needs_review","flags":[]},
                       {"review":{"reviewer":"fake","reviewed_at":"2020-02-01","evidence_url":"https://example.invalid",
                                  "translation_sha256":"a"*64}}):
            with self.subTest(change=change),patch.dict(translations["en"],change),self.assertRaises(ValueError):
                s.validate_registry(self.reg)
        with patch.dict(translations["ja"],{"definition":"異なる定義"}),self.assertRaisesRegex(ValueError,"authoritative"):
            s.validate_registry(self.reg)
        with patch.dict(translations["zh"]["provenance"],{"source_definition_sha256":"a"*64}),self.assertRaisesRegex(ValueError,"different definition"):
            s.validate_registry(self.reg)

    def test_synthetic_cannot_claim_human_verification_even_with_mock_review(self):
        tr=self.wage["localized"]["en"]
        tr.update(state="verified",flags=[],review=None)
        evidence=dict(reviewer="Fictional test reviewer",reviewed_at="2020-02-02",
                      evidence_url="https://example.invalid/review",
                      translation_sha256=s.digest({k:v for k,v in tr.items() if k!="review"}))
        tr["review"]=evidence
        k=(self.wage["dataset_id"],"1",self.wage["dataset_id"],"en")
        with patch.dict(s.TRANSLATION_REVIEWS,{k:evidence}),self.assertRaisesRegex(ValueError,"Synthetic translation cannot"):
            s.validate_registry(self.reg)

    def test_untrusted_verified_claim_for_candidate(self):
        # A hypothetical candidate is only test input, never a committed source.
        item=deepcopy(self.wage)
        item["classification"]="official_candidate"
        item["dataset_id"]="economy.hypothetical"
        tr=item["localized"]["en"]
        tr["provenance"]["method"]="human"
        tr.update(state="verified",flags=[])
        tr["review"]=dict(reviewer="Untrusted test claim",reviewed_at="2020-02-02",
                          evidence_url="https://example.invalid/review",
                          translation_sha256=s.digest({k:v for k,v in tr.items() if k!="review"}))
        with self.assertRaisesRegex(ValueError,"Untrusted human"):
            s.validate_localized(item,item["dataset_id"],item["definition_ja"],{"en":tr})

    def test_observed_zero_and_missing_not_interchangeable(self):
        s.validate_observations(self.wage,WAGE_ROWS)
        for value,state in (("0.00","suppressed"),(None,"observed"),("0","unknown"),
                            (None,"unsupported"),(0,"observed"),("NaN","observed"),(False,"observed")):
            rows=deepcopy(WAGE_ROWS)
            rows[0].update(value=value,state=state)
            with self.subTest(value=value,state=state),self.assertRaises(ValueError):
                s.validate_observations(self.wage,rows)
        for state in s.STATES[1:]:
            s.validate_observations(self.wage,[dict(WAGE_ROWS[0],state=state,value=None)])
        count_rows=[dict(period="1998",geography="MOCK",value=0,state="observed")]
        s.validate_observations(self.population,count_rows)
        with self.assertRaises(ValueError):
            s.validate_observations(self.population,[dict(count_rows[0],value=True)])

    def test_bad_observation_keys_period_geography_and_gaps(self):
        for rows in (WAGE_ROWS+[WAGE_ROWS[0]],[dict(WAGE_ROWS[0],period="2001-13")],
                     [dict(WAGE_ROWS[0],period="1999-01")],[dict(WAGE_ROWS[0],geography="OTHER")]):
            with self.subTest(rows=rows),self.assertRaises(ValueError):
                s.validate_observations(self.wage,rows)
        with self.assertRaisesRegex(ValueError,"outside coverage"):
            s.validate_observations(self.population,[dict(period="2000",geography="MOCK",value=1,state="observed")])

    def test_coverage_revision_and_migration(self):
        newer=self.entries[("mock.demographics.counts","2")]
        with patch.dict(newer,{"previous_sha256":"a"*64}),self.assertRaisesRegex(ValueError,"predecessor"):
            s.validate_registry(self.reg)
        with patch.dict(newer["coverage"],{"earliest":"1999"}),self.assertRaisesRegex(ValueError,"coverage shrank"):
            s.validate_registry(self.reg)
        with patch.dict(newer["time"],{"period_basis":"interval"}),self.assertRaisesRegex(ValueError,"Breaking"):
            s.validate_registry(self.reg)
        with patch.dict(newer["sources"][0],{"revision":self.population["sources"][0]["revision"]}),self.assertRaisesRegex(ValueError,"silently changed"):
            s.validate_registry(self.reg)

    def test_append_only_semantic_history_and_binding(self):
        old=deepcopy(self.reg)
        next_entry=deepcopy(self.wage)
        next_entry.update(semantic_version="2",previous_sha256=s.digest(self.wage),revision_note="New draft provenance")
        self.reg["entries"].append(next_entry)
        s.validate_registry(self.reg,previous=old)
        next_entry["domain"]="demographics"
        with self.assertRaises(ValueError):
            s.validate_registry(self.reg,previous=old)
        self.reg["entries"].pop()
        self.wage["revision_note"]="rewrite"
        with self.assertRaisesRegex(ValueError,"Immutable semantic"):
            s.validate_registry(self.reg,previous=old)
        self.wage["revision_note"]=old["entries"][-1]["revision_note"]
        self.reg["bindings"][0]["manifest_sha256"]="a"*64
        with self.assertRaisesRegex(ValueError,"Immutable release binding"):
            s.validate_registry(self.reg,previous=old)

    def test_binding_schema_version_and_digest(self):
        for change in ({"schema_version":"1.0.0"},{"binding_profile":"2.0.0"}):
            with self.subTest(change=change),patch.dict(self.reg,change),self.assertRaises(ValueError):
                s.validate_registry(self.reg)
        for change in ({"semantic_version":"99"},{"semantic_sha256":"a"*64}):
            with self.subTest(change=change),patch.dict(self.reg["bindings"][0],change),self.assertRaisesRegex(ValueError,"semantic version/hash"):
                s.validate_registry(self.reg)
        self.reg["bindings"][0]["manifest_sha256"]="b"*64
        with self.assertRaisesRegex(ValueError,"semantic release inventory"):
            self.resolve()

    def test_rights_gate_remains_mandatory_and_stale_rights(self):
        with self.assertRaisesRegex(ValueError,"No exact audited"):
            f.resolve_semantic(self.fed,self.reg,*self.key,self.blobs.__getitem__)
        self.reviews[self.key]["archive"]["expires"]="2020-02-02"
        with self.assertRaisesRegex(ValueError,"Stale"):
            self.resolve()

    def test_semantic_geography_profile_mismatch(self):
        self.record=self.fed["releases"][-1]
        self.key=self.record["dataset_id"],self.record["version"]
        item=self.entries[self.key]
        item["geography"]["version"]="2"
        self.bindings[self.key]["semantic_sha256"]=s.digest(item)
        with self.assertRaisesRegex(ValueError,"Semantic coverage, geography or time mismatch"):
            self.resolve()

    def test_release_bytes_remain_pinned(self):
        uri=self.record["base_uri"]+"manifest.json"
        self.blobs[uri]+=b" "
        with self.assertRaisesRegex(ValueError,"Manifest checksum"):
            self.resolve()

    def test_missing_binding_and_wrong_revision_do_not_fallback(self):
        self.reg["bindings"].pop()
        with self.assertRaisesRegex(ValueError,"semantic release inventory"):
            self.resolve()

    def test_semantic_source_rights_and_original_column_match(self):
        # Use the latest v1 economy release (no predecessor chain) to test
        # a structurally valid but semantically mismatched binding.
        self.record=self.fed["releases"][-1]
        self.key=self.record["dataset_id"],self.record["version"]
        item=self.entries[self.key]
        binding=self.bindings[self.key]
        scope=item["sources"][0]
        scope["rights_scope_sha256"]="c"*64
        binding["semantic_sha256"]=s.digest(item)
        with self.assertRaisesRegex(ValueError,"rights scope mismatch"):
            self.resolve()
        scope["rights_scope_sha256"]=s.digest(self.reviews[self.key]["archive"]["scope"])
        item["fields"][0]["source_columns"][0]["label_ja"]="別の列"
        binding["semantic_sha256"]=s.digest(item)
        with self.assertRaisesRegex(ValueError,"source column mismatch"):
            self.resolve()

    def test_join_incompatible_and_default_deny(self):
        a=(self.population["dataset_id"],"1",self.population["indicators"][0]["id"])
        b=(self.wage["dataset_id"],"1",self.wage["indicators"][0]["id"])
        with self.assertRaisesRegex(ValueError,"Incompatible measure"):
            s.check_join(self.reg,a,b)
        with self.assertRaisesRegex(ValueError,"Unknown join endpoint"):
            s.check_join(self.reg,a,(b[0],"99",b[2]))

    def equivalent_candidate(self):
        original=self.wage
        new_id="mock.healthcare.wages"
        clone=deepcopy(original)
        clone["dataset_id"]=new_id
        clone["domain"]="healthcare"
        for field in clone["fields"]:
            field["id"]=new_id+"."+field["name"]
        clone["row_grain"]=[new_id+".period",new_id+".geography"]
        for i in clone["indicators"]:
            i.update(id=new_id+".mean",value_field=new_id+".value",state_field=new_id+".state")
        self.reg["entries"].append(clone)
        a=(original["dataset_id"],"1",original["indicators"][0]["id"])
        b=(new_id,"1",clone["indicators"][0]["id"])
        return a,b,clone

    def test_compatible_pair_needs_exact_trusted_review(self):
        a,b,clone=self.equivalent_candidate()
        with self.assertRaisesRegex(ValueError,"No trusted exact join review"):
            s.check_join(self.reg,a,b)
        evidence=dict(status="approved",reviewer="Fictional test only",reviewed_at="2020-02-02",
                      evidence_url="https://review.example.invalid/join",
                      semantic_sha256=[s.digest(self.wage),s.digest(clone)])
        with patch.dict(s.JOIN_REVIEWS,{(a,b):evidence}):
            s.check_join(self.reg,a,b)
            clone["revision_note"]="Changed evidence scope"
            with self.assertRaisesRegex(ValueError,"No trusted exact join review"):
                s.check_join(self.reg,a,b)

    def test_join_denominator_and_grain_incompatibility_even_with_review(self):
        a,b,clone=self.equivalent_candidate()
        evidence=dict(status="approved",reviewer="Fictional test only",reviewed_at="2020-02-02",
                      evidence_url="https://review.example.invalid/join",
                      semantic_sha256=[s.digest(self.wage),s.digest(clone)])
        with patch.dict(s.JOIN_REVIEWS,{(a,b):evidence}):
            with patch.dict(clone["indicators"][0]["measure"]["denominator"],{"population_id":"mock.population.other"}):
                evidence["semantic_sha256"]=[s.digest(self.wage),s.digest(clone)]
                with self.assertRaisesRegex(ValueError,"Incompatible measure"):
                    s.check_join(self.reg,a,b)
            with patch.dict(clone["time"],{"period_basis":"point"}):
                evidence["semantic_sha256"]=[s.digest(self.wage),s.digest(clone)]
                with self.assertRaisesRegex(ValueError,"Incompatible geography/time/row grain"):
                    s.check_join(self.reg,a,b)

    def test_cli_semantic_entrypoint_and_invalid_file(self):
        root=Path(__file__).resolve().parents[1]
        args=[sys.executable,"-m","nihonmetrics.validate","--semantic"]
        good=subprocess.run(args+[str(root/"fixtures/semantic/registry-v2.json")],cwd=root,
                            capture_output=True,text=True)
        self.assertEqual(good.returncode,0)
        self.assertIn("4 semantic versions",good.stdout)
        self.assertIn("publication remains disabled",good.stdout)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"bad.json"
            path.write_text('{"schema_version":"bad"}')
            bad=subprocess.run(args+[str(path)],cwd=root,capture_output=True,text=True)
            self.assertEqual(bad.returncode,2)
            self.assertIn("Semantic schema mismatch",bad.stderr)

    def test_official_observation_path_disabled(self):
        with patch.dict(self.wage,{"classification":"official_candidate"}),self.assertRaisesRegex(ValueError,"Official observation"):
            s.validate_observations(self.wage,WAGE_ROWS)

    def test_duplicate_json_and_nonfinite_json(self):
        with TemporaryDirectory() as root:
            path=Path(root)/"bad.json"
            for payload in ('{"schema_version":"2.0.0","schema_version":"1.0.0"}','{"value":NaN}'):
                path.write_text(payload)
                with self.assertRaises(ValueError):
                    s.load_json(path)
