from copy import deepcopy
import unittest
from unittest.mock import patch

from nihonmetrics import federation as f, observations as o, semantic as s
from tests.observations_fixture import make_fixture, repin, legacy_profile, verify_reference
from tests.semantic_fixture import build_reference


class ObservationsTests(unittest.TestCase):
    def setUp(self):
        self.registry,self.profile,self.raw = make_fixture()
        self.payload = f.parse(self.raw)
        self.entry = self.registry["entries"][0]
        self.cols = self.profile["columns"]

    def normalize(self):
        return o.normalize(self.registry,self.profile,self.raw)

    def rejected(self, message):
        with self.assertRaisesRegex(ValueError,message):
            self.normalize()

    def changed_raw(self):
        self.raw = repin(self.registry,self.profile,self.payload)

    def test_reference_batches_and_formats(self):
        self.assertEqual(verify_reference(), [14,8,8,4,4,3])

    def test_zero_unknown_suppressed_lineage(self):
        records = self.normalize()
        zero = next(r for r in records if r["integer_value"]==0)
        self.assertEqual(zero["state"],"observed")
        self.assertEqual(f.parse(zero["raw_json"])[self.cols["value"]],"0")
        for state in ("unknown","suppressed"):
            row = next(r for r in records if r["state"]==state)
            self.assertIsNone(row["integer_value"])
            self.assertEqual(row["raw_row_sha256"],s.digest(f.parse(row["raw_json"])))
        self.assertEqual({r["classification"] for r in records},{"synthetic_staging"})
        self.assertTrue(all(r["manifest_sha256"] is None for r in records))

    def test_all_missing_states(self):
        for state,token in (("欠測","NA"),("対象外",None),("なし",None)):
            with self.subTest(state=state):
                self.payload["rows"][0].update({self.cols["state"]:state,self.cols["value"]:token})
                self.changed_raw()
                self.assertIsNone(self.normalize()[0]["integer_value"])

    def test_raw_hash_mismatch(self):
        self.raw += b" "
        self.rejected("snapshot mismatch")

    def test_profile_semantic_mismatch(self):
        self.profile["semantic_sha256"]="0"*64
        self.rejected("Unpinned")

    def test_source_revision_mismatch(self):
        self.profile["source_revision"]="invented-2"
        self.rejected("revision/snapshot")

    def test_payload_revision_mismatch(self):
        self.payload["revision"]="other"
        self.changed_raw()
        self.rejected("header revision")

    def test_payload_table_mismatch(self):
        self.payload["table_id"]="other"
        self.changed_raw()
        self.rejected("header revision")

    def test_unit_and_denominator_mismatch(self):
        ident=next(iter(self.profile["measures"]))
        measure=self.profile["measures"][ident]
        measure["unit"]="transaction"
        self.rejected("Unit/denominator")
        measure["unit"]="person"
        measure["denominator"]={"unit":"person"}
        self.rejected("Unit/denominator")

    def test_original_unit_mismatch(self):
        self.payload["measures"][next(iter(self.profile["measures"]))]["original_unit"]="thousands"
        self.changed_raw()
        self.rejected("header revision")

    def test_denominator_token_mismatch(self):
        r,p,raw=make_fixture("wages",True)
        data=f.parse(raw)
        data["measures"][next(iter(p["measures"]))]["original_denominator"]="other population"
        with self.assertRaisesRegex(ValueError,"denominator mismatch"):
            o.normalize(r,p,repin(r,p,data))

    def test_exact_decimal_no_precision_loss(self):
        r,p,raw=make_fixture("wages",True)
        records=o.normalize(r,p,raw)
        self.assertIn("12345678901234567890.01234567890123456789",[x["decimal_value"] for x in records])
        self.assertIn("0.000",[x["decimal_value"] for x in records])
        self.assertEqual(records,o.decode(o.encode(records,"parquet"),"parquet"))

    def test_invalid_numeric_tokens(self):
        for v in (1.0,True,"1,000","1e3"," 12","01","9223372036854775808",-1):
            with self.subTest(v=v):
                self.payload["rows"][0][self.cols["value"]]=v
                self.changed_raw()
                self.rejected("integer|overflow|Negative count")

    def test_float_decimal_rejected(self):
        r,p,raw=make_fixture("wages",True)
        data=f.parse(raw)
        data["rows"][0][p["columns"]["value"]]=1.25
        with self.assertRaisesRegex(ValueError,"exact decimal"):
            o.normalize(r,p,repin(r,p,data))

    def test_unknown_status(self):
        self.payload["rows"][0][self.cols["state"]]="?"
        self.changed_raw()
        self.rejected("Unknown original")

    def test_observed_null(self):
        self.payload["rows"][0][self.cols["value"]]=None
        self.changed_raw()
        self.rejected("exact integer")

    def test_missing_zero_conflict(self):
        self.payload["rows"][0].update({self.cols["state"]:"秘匿",self.cols["value"]:"0"})
        self.changed_raw()
        self.rejected("conflicts")

    def test_zero_as_missing_mapping(self):
        self.profile["missing_tokens"]["suppressed"].append("0")
        self.rejected("Numeric zero")

    def test_duplicate(self):
        self.payload["rows"].append(self.payload["rows"][0])
        self.changed_raw()
        self.rejected("Duplicate or unsupported")

    def test_missing_cell(self):
        self.payload["rows"].pop()
        self.changed_raw()
        self.rejected("Incomplete observation coverage")

    def test_gap_cannot_have_row(self):
        row=deepcopy(self.payload["rows"][0])
        row.update({self.cols["period"]:"架空期1",self.cols["geography"]:"架空乙"})
        self.payload["rows"].append(row)
        self.changed_raw()
        self.rejected("unsupported observation")

    def test_missing_regular_year(self):
        del self.profile["periods"]["架空期2"]
        self.rejected("Period inventory omission")

    def test_wrong_coverage_end(self):
        del self.profile["periods"]["架空期4"]
        self.rejected("Coverage bounds mismatch")

    def test_unknown_geography(self):
        self.payload["rows"][0][self.cols["geography"]]="13"
        self.changed_raw()
        self.rejected("Unknown original")

    def test_ambiguous_geography_code(self):
        self.profile["geography"]["other"]="MOCK-A"
        self.rejected("ambiguous geography")

    def test_unknown_dimension(self):
        self.payload["rows"][0][self.cols["category"]]="unknown"
        self.changed_raw()
        self.rejected("Unknown original")

    def test_unsupported_series_combination(self):
        row=next(r for r in self.payload["rows"] if r[self.cols["geography"]]=="架空乙")
        row[self.cols["category"]]="架空部分"
        self.changed_raw()
        self.rejected("unsupported observation")

    def test_schema_drift_extra_and_missing_columns(self):
        for extra in (True,False):
            with self.subTest(extra=extra):
                row=deepcopy(self.payload["rows"][0])
                if extra:
                    row["extra"]=1
                else:
                    del row[self.cols["value"]]
                saved=self.payload["rows"][0]
                self.payload["rows"][0]=row
                self.changed_raw()
                self.rejected("Missing or unexpected")
                self.payload["rows"][0]=saved

    def test_unregistered_source_column(self):
        self.profile["columns"]["value"]="other"
        self.rejected("Original field")

    def test_wrong_date_and_ambiguous_format(self):
        p=self.profile["periods"]["架空期0"]
        p["reference"]="04/05/1942"
        self.rejected("Ambiguous date")
        p["reference"]="1941-12-31"
        self.rejected("outside period")

    def test_future_period_vintage(self):
        self.entry["sources"][0]["released"]="1941-01-01"
        self.profile["semantic_sha256"]=s.digest(self.entry)
        self.rejected("after source release vintage")

    def test_period_overlap(self):
        r,p,raw=make_fixture("wages",True)
        e=r["entries"][0]
        label="1903-01-01/1953-12-31"
        p["periods"]["架空期1"].update(id=label,start="1903-01-01")
        e["coverage"]["gaps"][0]["period"]=label
        p["semantic_sha256"]=s.digest(e)
        with self.assertRaisesRegex(ValueError,"Overlapping"):
            o.normalize(r,p,raw)

    def test_fiscal_and_leap_bounds(self):
        t=dict(calendar="japan_fiscal",grain="quarterly",period_basis="interval")
        self.assertEqual(tuple(map(str,o.bounds("2019-Q4",t))),("2020-01-01","2020-03-31"))
        t.update(calendar="gregorian",grain="monthly")
        self.assertEqual(str(o.bounds("2024-02",t)[1]),"2024-02-29")
        with self.assertRaises(ValueError):
            o.bounds("2023-02-29",dict(t,grain="daily"))

    def test_irregular_v2_migration_explicit(self):
        r,p,raw=make_fixture("population",True)
        self.assertTrue(o.normalize(r,p,raw))
        r["schema_version"]=s.VERSION
        with self.assertRaisesRegex(ValueError,"schema mismatch"):
            o.normalize(r,p,raw)

    def test_staging_schema_has_no_release_binding(self):
        r,p,raw=make_fixture("population",True)
        sem,_,_,_=build_reference()
        r["bindings"]=sem["bindings"]
        with self.assertRaisesRegex(ValueError,"schema mismatch"):
            o.normalize(r,p,raw)

    def test_official_candidate_not_normalized(self):
        self.entry["classification"]="official_candidate"
        self.profile["semantic_sha256"]=s.digest(self.entry)
        self.rejected("classification mismatch|Synthetic translation")

    def test_synthetic_cannot_claim_reviewed_translations(self):
        self.entry["localized"]["en"]["state"]="verified"
        self.profile["semantic_sha256"]=s.digest(self.entry)
        self.rejected("Synthetic translation cannot claim")

    def test_bound_release_rights_are_required(self):
        sem,reg,blobs,reviews=build_reference()
        entry=sem["entries"][0]
        ds,ver=entry["dataset_id"],entry["semantic_version"]
        p=legacy_profile(entry)
        with self.assertRaises(ValueError):
            o.normalize_bound_release(reg,sem,ds,ver,blobs.__getitem__,p)
        reviews[(ds,ver)]["archive"]["expires"]="2000-01-01"
        with patch("nihonmetrics.rights.REVIEWS",reviews), self.assertRaises(ValueError):
            o.normalize_bound_release(reg,sem,ds,ver,blobs.__getitem__,p)

    def test_bound_exact_manifest_and_vintage(self):
        sem,reg,blobs,reviews=build_reference()
        a,b=sem["entries"][:2]
        ds=a["dataset_id"]
        with patch("nihonmetrics.rights.REVIEWS",reviews):
            old=o.normalize_bound_release(reg,sem,ds,"1",blobs.__getitem__,legacy_profile(a))
            new=o.normalize_bound_release(reg,sem,ds,"2",blobs.__getitem__,legacy_profile(b))
            with self.assertRaisesRegex(ValueError,"exact release semantics"):
                o.normalize_bound_release(reg,sem,ds,"2",blobs.__getitem__,legacy_profile(a))
        self.assertEqual(old[0]["observation_id"],new[0]["observation_id"])
        self.assertNotEqual(old[0]["vintage_id"],new[0]["vintage_id"])
        self.assertNotEqual(old[0]["manifest_sha256"],new[0]["manifest_sha256"])
        self.assertEqual((old[0]["integer_value"],new[0]["integer_value"]),(1,2))

    def test_bound_transform_cannot_change_verified_rows(self):
        sem,reg,blobs,reviews=build_reference()
        e=sem["entries"][0]
        p=legacy_profile(e)
        p["periods"]["1998"],p["periods"]["1999"]=p["periods"]["1999"],p["periods"]["1998"]
        with patch("nihonmetrics.rights.REVIEWS",reviews),self.assertRaisesRegex(ValueError,"changed verified"):
            o.normalize_bound_release(reg,sem,e["dataset_id"],"1",blobs.__getitem__,p)

    def test_profile_version_mismatch(self):
        self.profile["contract"]="2.0.0"
        self.rejected("Unsupported normalization contract")

    def test_duplicate_json_key_after_snapshot_pin(self):
        self.raw=self.raw.replace(b'"synthetic":true',b'"synthetic":true,"synthetic":true')
        self.profile["snapshot_sha256"]=self.entry["sources"][0]["snapshot_sha256"]=f.digest(self.raw)
        self.profile["semantic_sha256"]=s.digest(self.entry)
        self.rejected("Duplicate JSON key")

    def test_interval_inconsistent_bounds(self):
        r,p,raw=make_fixture("wages",True)
        p["periods"]["架空期0"]["end"]="1904-07-30"
        with self.assertRaisesRegex(ValueError,"Calendar bounds mismatch"):
            o.normalize(r,p,raw)

    def test_versioned_schema_only_adds_staging_extension(self):
        previous=deepcopy(s.SCHEMA)
        previous["title"]=s.STAGING_VALIDATOR.schema["title"]
        previous["properties"]["schema_version"]["const"]=s.STAGING_VERSION
        previous["properties"]["bindings"]["maxItems"]=0
        for k in ("frequency","grain"):
            previous["$defs"]["entry"]["properties"]["time"]["properties"][k]["enum"].append("irregular")
        self.assertEqual(previous,s.STAGING_VALIDATOR.schema)

    def test_bound_manifest_checksum_mismatch(self):
        sem,reg,blobs,reviews=build_reference()
        e=sem["entries"][0]
        url=reg["releases"][0]["base_uri"]+"manifest.json"
        blobs[url]+=b" "
        with patch("nihonmetrics.rights.REVIEWS",reviews),self.assertRaisesRegex(ValueError,"Manifest checksum"):
            o.normalize_bound_release(reg,sem,e["dataset_id"],"1",blobs.__getitem__,legacy_profile(e))

    def test_staging_physical_state_mismatch(self):
        rows=self.normalize()
        rows[0]["state"]="missing"
        with self.assertRaisesRegex(ValueError,"Physical value/state"):
            o.encode(rows,"csv.gz")

    def test_order_reproducible_but_snapshot_changes_vintage(self):
        original=self.normalize()
        self.payload["rows"].reverse()
        self.changed_raw()
        changed=self.normalize()
        self.assertEqual([x["observation_id"] for x in original],[x["observation_id"] for x in changed])
        self.assertTrue(all(a["vintage_id"]!=b["vintage_id"] for a,b in zip(original,changed)))

    def test_compression_canonical_and_no_other_format(self):
        rec=self.normalize()
        for fmt in ("csv.gz","parquet"):
            data=o.encode(rec,fmt)
            self.assertEqual(data,o.encode(rec,fmt))
            self.assertEqual(rec,o.decode(data,fmt))
        with self.assertRaisesRegex(ValueError,"Unsupported format"):
            o.encode(rec,"csv")
        with self.assertRaisesRegex(ValueError,"Noncanonical"):
            o.decode(o.encode(rec,"csv.gz")+b"\x00", "csv.gz")


if __name__ == "__main__":
    unittest.main()
