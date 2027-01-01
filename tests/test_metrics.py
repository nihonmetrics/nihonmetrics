"""Synthetic-only calculations: actual rights and #11 gates with test doubles."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from fractions import Fraction
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nihonmetrics import comparability as c, federation as f, metrics as d, rights, semantic as s
from tests.metrics_fixture import (PRIMARY,DENOM,MONTHLY,VALUES,DENOMS,ROOT,build_inputs,metric,
                                   metric_registry,review_inventory,selection,verify_cli,write_bundle)


class DerivedMetricTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=build_inputs()

    def setUp(self):
        self.use_fixture(deepcopy(self.fixture))

    def use_fixture(self,fixture):
        self.sem,self.registry,self.blobs,self.rights,self.batches,self.records,self.specs=fixture
        self.metrics=metric_registry(self.specs)
        self.reviews=review_inventory(self.records)

    def item(self,op,dataset=PRIMARY,**kwargs):
        return metric(self.specs,op,dataset=dataset,**kwargs)

    def call(self,op,target,*,dataset=PRIMARY,item=None,req=None,registry=None,comparison=True,batches=None):
        item=self.item(op,dataset) if item is None else item
        registry=dict(contract=d.VERSION,metrics=[item]) if registry is None else registry
        req=selection(item,target) if req is None else req
        if batches is None:
            batches={role:self.batches[spec["anchor"]["dataset_id"]] for role,spec in item["inputs"].items()}
        with patch.object(rights,"REVIEWS",self.rights),patch.object(c,"COMPARISON_REVIEWS",self.reviews if comparison else {}):
            return d.calculate(registry,req,self.sem,batches,release_registry=self.registry,reader=self.blobs.__getitem__)

    def deny(self,message,op,target,**kwargs):
        with self.assertRaisesRegex(ValueError,message):
            self.call(op,target,**kwargs)

    def assert_result(self,result,exact,display,unit):
        self.assertEqual(result["classification"],"synthetic_derived")
        self.assertEqual(result["origin"],"nihonmetrics_calculated")
        self.assertFalse(result["publication"])
        self.assertEqual(result["exact"],{"numerator":str(exact.numerator),"denominator":str(exact.denominator)})
        self.assertEqual(result["rounded"]["value"],display)
        self.assertEqual(result["unit"],unit)
        d.check_schema(result,"result")

    def test_positive_negative_growth_and_difference(self):
        for op,period,number,display,unit in (
            ("yoy_growth","2001",20,"20.00","percent"),
            ("yoy_growth","2002",-25,"-25.00","percent"),
            ("yoy_growth","2003",-100,"-100.00","percent"),
            ("difference","2001",20,"20.00","person"),
            ("difference","2002",-30,"-30.00","person"),
            ("difference","2004",30,"30.00","person")):
            with self.subTest(op=op,period=period):
                r=self.call(op,period)
                self.assert_result(r,Fraction(number),display,unit)
                self.assertEqual([x["usage"] for x in r["lineage"]],["baseline","current"])
                self.assertEqual(r["comparisons"][0]["operation"],"temporal")

    def test_ratio_share_per_capita_and_true_zero(self):
        for op,number,display,unit in (
            ("ratio",Fraction(1,2),"0.50","dimensionless"),
            ("share",Fraction(50),"50.00","percent"),
            ("per_capita",Fraction(1,2),"0.50","dimensionless")):
            with self.subTest(op=op):
                r=self.call(op,"2002")
                self.assert_result(r,number,display,unit)
                self.assertEqual([x["usage"] for x in r["lineage"]],["numerator","denominator"])
                self.assertEqual(r["comparisons"][0]["operation"],"join")
                self.assert_result(self.call(op,"2003"),Fraction(0),"0.00",unit)

    def test_trailing_average_exact_fraction_and_full_lineage(self):
        r=self.call("rolling_average","2002")
        self.assert_result(r,Fraction(310,3),"103.33","person")
        self.assertEqual([x["period"]["period_id"] for x in r["lineage"]],["2000","2001","2002"])
        self.assertEqual([x["usage"] for x in r["lineage"]],["window"]*3)
        self.assertEqual(r["comparisons"][0]["operation"],"temporal")
        self.assert_result(self.call("rolling_average","2004"),Fraction(40),"40.00","person")

    def test_rebase_including_base_itself(self):
        r=self.call("rebase","2002")
        self.assert_result(r,Fraction(90),"90.00","index")
        self.assertEqual([x["usage"] for x in r["lineage"]],["baseline","continuity","current"])
        base=self.call("rebase","2000",comparison=False)
        self.assert_result(base,Fraction(100),"100.00","index")
        self.assertEqual(base["comparisons"],[])
        self.assertEqual(base["lineage"][0]["usage"],"baseline_current")
        self.assert_result(self.call("rebase","2003"),Fraction(0),"0.00","index")

    def test_monthly_yoy_requires_all_intervening_periods(self):
        r=self.call("yoy_growth","2001-01",dataset=MONTHLY)
        self.assert_result(r,Fraction(60),"60.00","percent")
        self.assertEqual(len(r["lineage"]),13)
        self.assertEqual(r["lineage"][0]["period"]["period_id"],"2000-01")
        self.assertEqual(r["lineage"][-1]["period"]["period_id"],"2001-01")
        self.assertEqual([x["usage"] for x in r["lineage"][1:-1]],["continuity"]*11)
        self.deny("period absent","yoy_growth","2000-12",dataset=MONTHLY)

    def test_exact_lineage_reproducible_and_bound_to_source(self):
        r=self.call("share","2002");repeated=self.call("share","2002")
        self.assertEqual(f.json_bytes(r),f.json_bytes(repeated))
        for item,dataset in zip(r["lineage"],(PRIMARY,DENOM)):
            pin=item["selector"]
            self.assertEqual(pin["manifest_sha256"],next(x["manifest_sha256"] for x in self.registry["releases"] if x["dataset_id"]==dataset))
            self.assertEqual(pin["semantic_sha256"],next(x["semantic_sha256"] for x in self.sem["bindings"] if x["dataset_id"]==dataset))
            self.assertEqual(item["source_scope"],self.rights[(dataset,"1")]["archive"]["scope"])
            self.assertEqual(item["rights_review_sha256"],s.digest(self.rights[(dataset,"1")]["archive"]))
            self.assertEqual(pin["batch_sha256"],s.digest(self.records[dataset]))
        req=d.pair_request(r["lineage"][0]["selector"],r["lineage"][1]["selector"],"join")
        self.assertEqual(r["comparisons"][0]["request_sha256"],s.digest(req))
        self.assertEqual(r["comparisons"][0]["review_sha256"],s.digest(self.reviews[s.digest(req)]))

    def test_zero_denominators_in_every_division_operator(self):
        for op in ("ratio","share","per_capita","yoy_growth"):
            self.deny("Zero or negative denominator",op,"2004")
        self.deny("Zero or negative denominator","rebase","2004",item=self.item("rebase",baseline="2003"))
        self.deny("Zero or negative denominator","rebase","2003",item=self.item("rebase",baseline="2003"),comparison=False)
        with self.assertRaisesRegex(ValueError,"Zero or negative"):
            d.positive_denominator(Fraction(-1))

    def test_share_requires_part_of_whole_bounds(self):
        self.use_fixture(build_inputs(primary=(100,250,*VALUES[2:])))
        self.deny("part-of-whole bounds","share","2001")
        self.assert_result(self.call("ratio","2001"),Fraction(5,4),"1.25","dimensionless")

    def test_missing_edge_and_unsupported_target(self):
        for op,target in (("difference","2000"),("rolling_average","2001"),("ratio","2007"),("yoy_growth","1999")):
            self.deny("period absent",op,target)
        self.deny("precedes explicit baseline","rebase","2001",item=self.item("rebase",baseline="2002"))
        self.deny("schema mismatch","ratio","latest")
        self.deny("Invalid annual period","ratio","2000-01")

    def test_gap_cannot_be_skipped_or_interpolated(self):
        self.use_fixture(build_inputs(gap="2001"))
        for op,target in (("difference","2002"),("rebase","2002"),("rolling_average","2002"),
                          ("ratio","2001"),("yoy_growth","2002")):
            self.deny("period absent",op,target)
        self.use_fixture(build_inputs(gap="2000-06"))
        self.deny("period absent","yoy_growth","2001-01",dataset=MONTHLY)

    def test_suppressed_endpoint_denominator_or_intervening_cell(self):
        self.use_fixture(build_inputs(primary=(100,None,*VALUES[2:])))
        for op,target in (("difference","2002"),("yoy_growth","2001"),("rolling_average","2002"),("rebase","2002")):
            self.deny("non-observed",op,target)
        self.use_fixture(build_inputs(denominator=(200,None,*DENOMS[2:])))
        for op in ("ratio","share","per_capita"):
            self.deny("non-observed",op,"2001")
        monthly=[100+i*5 for i in range(14)];monthly[5]=None
        self.use_fixture(build_inputs(monthly=monthly))
        self.deny("non-observed","yoy_growth","2001-01",dataset=MONTHLY)

    def test_unavailable_and_unsupported_missing_states(self):
        values=(100,None,*VALUES[2:])
        for state in ("not_available","not_applicable"):
            with self.subTest(state=state):
                self.use_fixture(build_inputs(primary=values,state_overrides={(PRIMARY,"2001"):state}))
                self.deny("non-observed","rolling_average","2002")
        # The immutable v1 bound profile cannot encode generic missing or unknown;
        # they are rejected at source replay, never silently coerced to zero.
        for state in ("missing","unknown"):
            with self.subTest(state=state),self.assertRaises(ValueError):
                build_inputs(primary=values,state_overrides={(PRIMARY,"2001"):state})

    def test_comparison_rejects_actual_methodology_mismatch_after_repin(self):
        peer=next(e for e in self.sem["entries"] if e["dataset_id"]==DENOM)
        peer["indicators"][0]["measure"]["methodology_id"]="mock.method.alternative"
        binding=next(b for b in self.sem["bindings"] if b["dataset_id"]==DENOM)
        binding["semantic_sha256"]=s.digest(peer)
        profile=deepcopy(self.batches[DENOM].profile)
        profile["semantic_sha256"]=binding["semantic_sha256"]
        # Rebuild exact synthetic pins, including test-only evidence. Actual #11
        # compatibility must still deny same-unit but different methodology.
        from nihonmetrics import observations as o
        with patch.object(rights,"REVIEWS",self.rights):
            rows=o.normalize_bound_release(self.registry,self.sem,DENOM,"1",self.blobs.__getitem__,profile)
        self.batches[DENOM]=c.BatchInput(profile)
        self.records[DENOM]=rows
        self.specs[DENOM]=d.make_input(rows,rows[0]["observation_id"],self.rights[(DENOM,"1")]["archive"]["scope"])
        self.reviews=review_inventory(self.records)
        self.deny("Incompatible measure","ratio","2002")

    def test_rights_missing_or_expired_even_with_pair_review(self):
        for key in ((PRIMARY,"1"),(DENOM,"1")):
            with self.subTest(key=key):
                old=self.rights.pop(key)
                self.deny("No exact audited","ratio","2002")
                self.rights[key]=old
        self.rights[(DENOM,"1")]["archive"]["expires"]=str(s.date_today())
        self.deny("Stale or inconsistent","ratio","2002")

    def test_no_reviews_or_wrong_pair_and_expired_review(self):
        self.deny("No trusted exact","ratio","2002",comparison=False)
        self.deny("No trusted exact","rolling_average","2002",comparison=False)
        def endpoint(dataset,period):
            return c.endpoint(self.records[dataset],next(r["observation_id"] for r in self.records[dataset] if r["period_id"]==period))
        req=d.pair_request(endpoint(PRIMARY,"2002"),endpoint(DENOM,"2002"),"join")
        wanted=s.digest(req)
        review=self.reviews.pop(wanted)
        self.deny("No trusted exact","ratio","2002")
        self.reviews[wanted]=dict(review,expires=str(s.date_today()))
        self.deny("Stale or inconsistent","ratio","2002")
        self.assertEqual(c.COMPARISON_REVIEWS,{})

    def test_changed_immutable_input_pins(self):
        for key in ("semantic_sha256","manifest_sha256","mapping_sha256","batch_sha256","observation_id","vintage_id","snapshot_sha256"):
            item=self.item("difference")
            item["inputs"]["primary"]["anchor"][key]="f"*64
            self.deny("pin mismatch|Observation selector|attribution","difference","2002",item=item)
        item=self.item("difference");item["inputs"]["primary"]["anchor"]["data_version"]="2"
        self.deny("Missing or mismatched","difference","2002",item=item)
        item=self.item("difference");item["inputs"]["primary"]["anchor"]["source_revision"]="wrong"
        self.deny("attribution","difference","2002",item=item)
        item=self.item("difference");item["inputs"]["primary"]["source_scope"]["citation"]="tampered"
        self.deny("attribution","difference","2002",item=item)

    def test_tampered_artifact_or_manifest(self):
        for uri in (next(k for k in self.blobs if PRIMARY in k and k.endswith(".parquet")),
                    next(k for k in self.blobs if PRIMARY in k and k.endswith("manifest.json")),
                    next(k for k in self.blobs if PRIMARY in k and k.endswith("raw-snapshot.json"))):
            with self.subTest(uri=uri),patch.dict(self.blobs,{uri:b"tampered"}):
                self.deny("checksum mismatch|Checksum mismatch","difference","2002")

    def test_unit_grain_geography_and_vintage_incompatibility(self):
        for key,value in (("geography_code","OTHER"),("geography_version","2"),("grain","monthly")):
            item=self.item("ratio");item["inputs"]["denominator"]["coordinate"][key]=value
            self.deny("Incompatible input|Unsupported metric","ratio","2002",item=item)
        item=self.item("ratio");item["inputs"]["denominator"]["unit"]="transaction"
        self.deny("Incompatible input","ratio","2002",item=item)
        item=self.item("ratio",dataset=MONTHLY)
        self.deny("Incompatible input","ratio","2001-01",item=item,dataset=MONTHLY)
        item=self.item("ratio")
        for role in ("primary","denominator"):item["inputs"][role]["coordinate"]["geography_code"]="FAKE"
        self.deny("coordinate or unit pin mismatch","ratio","2002",item=item)
        self.use_fixture(build_inputs(peer_released="2020-01-02"))
        self.deny("Incompatible source release vintage","ratio","2002")

    def test_no_unbound_inputs_same_series_join_or_official_promotion(self):
        item=self.item("ratio");item["inputs"]["denominator"]=deepcopy(item["inputs"]["primary"])
        self.deny("distinct bound datasets","ratio","2002",item=item)
        item=self.item("difference");item["inputs"]["primary"]["anchor"]["manifest_sha256"]=None
        self.deny("schema mismatch","difference","2002",item=item)
        self.deny("Bound requests","difference","2002",batches={"primary":c.BatchInput(self.batches[PRIMARY].profile,b"untrusted")})
        item=self.item("difference");item["classification"]="official"
        self.deny("schema mismatch","difference","2002",item=item)
        item=self.item("difference");item["inputs"]["primary"]["anchor"]["dataset_id"]="demographics.estimates.total"
        self.deny("immutable synthetic","difference","2002",item=item,batches={"primary":self.batches[PRIMARY]})

    def test_declarative_only_exact_request_and_semantic_versioning(self):
        item=self.item("difference")
        self.deny("schema mismatch","difference","2002",req=selection(item,"2002")|{"formula":"arbitrary code"})
        self.deny("changed metric definition","difference","2002",req=selection(item,"2002")|{"metric_sha256":"f"*64})
        self.deny("changed metric definition","difference","2002",req=selection(item,"2002")|{"metric_version":"2"})
        for change in ({"operator":"eval"},{"window":3},{"baseline_period":"2000"},{"denominator_relationship":"population"}):
            bad=deepcopy(item);bad["formula"].update(change)
            self.deny("schema mismatch|formula parameters|denominator relationship","difference","2002",item=bad)
        bad=deepcopy(item);bad["localized"]["ja"]["state"]="verified"
        self.deny("schema mismatch","difference","2002",item=bad)
        old={"contract":d.VERSION,"metrics":[item]}
        successor=deepcopy(item);successor.update(version="2",previous_sha256=s.digest(item),revision_note="Changed display rounding")
        successor["rounding"]["decimal_places"]=3
        new=dict(contract=d.VERSION,metrics=[item,successor])
        self.assertEqual(len(d.validate_registry(new,previous=old)),2)
        r=self.call("difference","2002",item=successor,registry=new)
        self.assert_result(r,Fraction(-30),"-30.000","person")
        with self.assertRaisesRegex(ValueError,"predecessor"):
            d.validate_registry(dict(contract=d.VERSION,metrics=[successor]))
        modified=deepcopy(old);modified["metrics"][0]["purpose"]="Changed original in place"
        with self.assertRaisesRegex(ValueError,"Immutable metric history"):
            d.validate_registry(modified,previous=old)

    def test_rounding_ties_exact_decimal_conversion_and_no_negative_zero(self):
        for value,places,expected in (
            (Fraction(1,8),2,"0.12"),(Fraction(3,8),2,"0.38"),
            (Fraction(-1,8),2,"-0.12"),(Fraction(-3,8),2,"-0.38"),
            (Fraction(-1,1000),2,"0.00"),(Fraction(5,2),0,"2"),
            (Fraction(7,2),0,"4"),(Fraction(1,3),9,"0.333333333"),
            (Fraction(2**63-1),2,"9223372036854775807.00")):
            with self.subTest(value=value):
                self.assertEqual(d.rounded(value,places),expected)
        v="12345678901234567890.01234567890123456789"
        row=dict(state="observed",datatype="decimal",integer_value=None,decimal_value=v)
        self.assertEqual(d.value(row),Fraction(v))
        for bad in (1.25,"1e3","NaN","1,000"):
            with self.assertRaisesRegex(ValueError,"Invalid exact decimal"):
                d.value(dict(row,decimal_value=bad))

    def test_machine_readable_fixture_and_actual_cli(self):
        self.assertEqual(s.load_json(ROOT/"registry.json"),self.metrics)
        result=verify_cli()
        self.assert_result(result,Fraction(20),"20.00","percent")
        # Run CLI against the same local files with no test-only pair evidence.
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            write_bundle(root,self.sem,self.registry,self.blobs,{"primary":self.batches[PRIMARY].profile})
            out,err=io.StringIO(),io.StringIO()
            with patch.object(rights,"REVIEWS",self.rights),patch.object(c,"COMPARISON_REVIEWS",{}),redirect_stdout(out),redirect_stderr(err):
                with self.assertRaises(SystemExit) as failure:
                    d.main(["compute",str(ROOT/"registry.json"),str(ROOT/"request.json"),str(root)])
            self.assertEqual(failure.exception.code,2)
            self.assertEqual(out.getvalue(),"")
            self.assertIn("No trusted exact",err.getvalue())
