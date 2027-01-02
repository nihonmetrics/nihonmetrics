"""Synthetic metadata checks; no official numeric values, real fetches or approvals."""
from copy import deepcopy
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from nihonmetrics import federation as f, publication_calendar as c


def at(day, hour="09:00:00"):
    return f"{day}T{hour}+09:00"


class CalendarTests(unittest.TestCase):
    def setUp(self):
        self.calendar=c.calendar()
        self.terms=self.calendar["terms_projection"]

    def check(self, product, when="2027-01-03", row=None, **kwargs):
        """Fixture stand-in for a metadata-only read; no real approval is implied."""
        params=dict(outcome="ok",terms=deepcopy(self.terms),etag=None)
        params.update(kwargs)
        if row is None and params["outcome"]=="ok":
            row=deepcopy(self.calendar["products"][product]["baseline"])
        if params["outcome"]=="ok" and "section_sha256" not in params:
            params["section_sha256"]=(
                self.calendar["products"][product]["baseline_section_sha256"]
                if row==self.calendar["products"][product]["baseline"] else c.digest({"synthetic_section":row}))
        return c.envelope(product,at(when),row,**params)

    def annual(self, **changes):
        # INVENTED future listing; never a claim of publication or data.
        row=c.metadata(c.ANNUAL,"2026-10-01","2026-10-01",[2025],"2027-04-15",
                       "https://www.stat.go.jp/data/jinsui/2026np/index.html","SYNTHETIC annual listing",
                       table_catalog_id="000000000001")
        return row|changes

    def revision(self):
        return c.metadata(c.REVISION,"2020-11-01","2025-09-01",[2020,2025],"2027-05-01",
                          "https://www.stat.go.jp/data/jinsui/2-99.html","SYNTHETIC correction")

    def transition(self,state,check):
        old=deepcopy(state)
        result=c.apply(state,check)
        self.assertEqual(state,old)
        self.assertFalse(result["acquisition"])
        self.assertFalse(result["publication"])
        self.assertEqual(result["state"]["current_immutable_releases"],old["current_immutable_releases"])
        c.validate_state(result["state"])
        return result

    def test_pinned_calendar_metadata_and_distinct_products(self):
        cal=c.calendar()
        self.assertEqual(f.json_bytes(cal),f.json_bytes(c.calendar()))
        self.assertEqual(cal["version"],"1.0.0")
        self.assertEqual(cal["timezone"],"Asia/Tokyo")
        self.assertEqual(set(cal["products"]),{c.ANNUAL,c.BASE,c.PROVISIONAL,c.FINAL,c.REVISION})
        self.assertEqual(len(cal["immutable_releases"]),4)
        self.assertFalse(cal["publication"])
        self.assertTrue(all(c.instant(x["published_at_jst"]) for x in cal["immutable_releases"].values()))
        self.assertEqual(cal["products"][c.ANNUAL]["release_tags"],["population-totals-v1"])
        self.assertEqual(cal["products"][c.BASE]["release_tags"],["population-censusbase-2025-v1"])
        self.assertEqual(len(cal["archived_release_tags"]),2)
        for k in (c.PROVISIONAL,c.FINAL,c.REVISION):
            self.assertEqual(cal["products"][k]["release_tags"],[])
        cal["products"][c.ANNUAL]["baseline"]["listing_label"]="altered"
        self.assertNotEqual(cal,c.calendar())

    def test_rendered_fingerprint_is_deterministic_and_not_raw_hash(self):
        a="Invented section\n   【12†example】"
        b=" Invented section    【99†example】  "
        self.assertEqual(c.rendered_text_sha256(a),c.rendered_text_sha256(b))
        self.assertNotEqual(c.rendered_text_sha256(a),c.rendered_text_sha256("Invented section changed"))
        self.assertEqual(c.rendered_text_sha256(a),f.digest(b"Invented section example"))
        with self.assertRaises(ValueError):
            c.rendered_text_sha256("   ")

    def test_schedule_never_implies_observation(self):
        s=c.initial(c.ANNUAL)
        for when,expected in (("2027-03-31","expected_future"),("2027-04-01","expected_window"),
                              ("2027-04-30","expected_window"),("2027-05-01","overdue_unconfirmed")):
            p=c.plan(s,at(when))
            self.assertEqual(p["windows"][0]["status"],expected)
            self.assertIsNone(p["windows"][0]["confirmed_publication_date"])
            self.assertEqual(p["windows"][0]["reference_start"],"2026-10-01")
            self.assertEqual(s["history"][-1]["reference_start"],"2024-10-01")
            self.assertFalse(p["publication"])
        p=c.plan(c.initial(c.FINAL),at("2027-03-21"))
        self.assertEqual(p["windows"][-1]["reference_start"],"2026-10-01")
        self.assertEqual(p["windows"][-1]["status"],"expected_window")
        self.assertEqual(p["windows"][-1]["precision"],"late_month_planning")
        self.assertEqual(c.plan(c.initial(c.PROVISIONAL),at("2027-03-21"))["windows"][-1]["reference_start"],"2027-03-01")
        q=c.plan(c.initial(c.REVISION),at("2027-03-21"))
        self.assertEqual(q["windows"],[])
        self.assertIsNone(q["pending_notice"]["expected_publication_date"])
        self.assertEqual(q["pending_notice"]["status"],"announced_not_observed")

    def test_noop_determinism_exact_replay_and_poll_budget(self):
        s=c.initial(c.ANNUAL); check=self.check(c.ANNUAL)
        a=self.transition(s,check)
        self.assertEqual(f.json_bytes(a),f.json_bytes(c.apply(s,check)))
        self.assertEqual(a["status"],"unchanged")
        self.assertEqual(a["alerts"],[])
        self.assertFalse(a["review_required"])
        self.assertEqual(a["state"]["last_seen_sha256"],s["last_seen_sha256"])
        self.assertEqual(a["state"]["last_success_at"],check["checked_at"])
        self.assertEqual(a["state"]["next_check_at"],at("2027-01-10"))
        b=self.transition(a["state"],check)
        self.assertEqual(b["status"],"replayed_check")
        self.assertEqual(b["state"],a["state"])
        self.assertEqual(b["alerts"],[])
        early=self.transition(a["state"],self.check(c.ANNUAL,"2027-01-04"))
        self.assertEqual(early["status"],"not_due")
        self.assertEqual(early["state"],a["state"])
        self.assertFalse(c.plan(a["state"],at("2027-01-04"))["due"])
        self.assertTrue(c.plan(a["state"],at("2027-01-10"))["due"])

    def test_new_edition_is_metadata_candidate_only_and_deduplicated(self):
        s=c.initial(c.ANNUAL)
        row=self.annual()
        r=self.transition(s,self.check(c.ANNUAL,"2027-04-16",row))
        self.assertEqual(r["status"],"new_edition_candidate")
        self.assertTrue(r["review_required"])
        self.assertEqual(len(r["alerts"]),1)
        self.assertEqual(r["state"]["history"][-1],row)
        self.assertEqual(r["state"]["last_seen_sha256"],c.digest(row))
        self.assertEqual(c.plan(r["state"],at("2027-04-17"))["windows"][0]["status"],"observed_metadata")
        self.assertEqual(r["state"]["current_immutable_releases"],s["current_immutable_releases"])
        b=self.transition(r["state"],self.check(c.ANNUAL,"2027-04-23",row))
        self.assertEqual(b["status"],"unchanged")
        self.assertEqual(b["alerts"],[])
        self.assertEqual(len(b["state"]["history"]),2)
        self.assertEqual(b["state"]["current_immutable_releases"],s["current_immutable_releases"])

    def test_late_march_monthly_final_is_not_annual_edition(self):
        annual=c.initial(c.ANNUAL)
        monthly=c.initial(c.FINAL)
        # INVENTED March metadata, using the same October reference period.
        row=c.metadata(c.FINAL,"2026-10-01","2026-10-01",[2025],"2027-03-25",
                       "https://www.stat.go.jp/data/jinsui/pdf/202703.pdf","SYNTHETIC monthly")
        check=self.check(c.FINAL,"2027-03-25",row)
        result=self.transition(monthly,check)
        self.assertEqual(result["status"],"new_edition_candidate")
        self.assertEqual(result["state"]["current_immutable_releases"],{})
        with self.assertRaisesRegex(ValueError,"product/contract"):
            c.apply(annual,check)
        forged=row|{"product_id":c.ANNUAL}
        denied=self.transition(annual,self.check(c.ANNUAL,"2027-03-25",forged))
        self.assertEqual(denied["status"],"identity_mismatch")
        self.assertEqual(denied["state"]["history"],annual["history"])
        self.assertEqual(c.plan(annual,at("2027-03-25"))["windows"][0]["status"],"expected_future")

    def test_intercensal_notice_and_observed_revision_separate(self):
        s=c.initial(c.REVISION)
        self.assertEqual(c.plan(s,at("2027-05-01"))["pending_notice"]["status"],"announced_not_observed")
        # Distinct monthly supplement from the census rebase is not the announced correction.
        wrong=self.revision()|{"reference_start":"2025-10-01","reference_end":"2026-05-01"}
        self.assertEqual(self.transition(s,self.check(c.REVISION,"2027-05-02",wrong))["status"],"identity_mismatch")
        r=self.transition(s,self.check(c.REVISION,"2027-05-02",self.revision()))
        self.assertEqual(r["status"],"revision_candidate")
        self.assertEqual(c.plan(r["state"],at("2027-05-03"))["pending_notice"]["status"],
                         "observed_metadata_requires_review")
        self.assertEqual(r["state"]["current_immutable_releases"],{})

    def test_revision_rename_and_stale_listing_do_not_roll_back(self):
        r=self.transition(c.initial(c.ANNUAL),self.check(c.ANNUAL,"2027-04-16",self.annual()))
        revised=self.annual(publication_date="2027-04-20",explicit_revision="SYNTHETIC correction")
        a=self.transition(r["state"],self.check(c.ANNUAL,"2027-04-23",revised))
        self.assertEqual(a["status"],"revision_candidate")
        moved=revised|{"entry_url":"https://www.e-stat.go.jp/stat-search/files?stat_infid=000000000001"}
        b=self.transition(a["state"],self.check(c.ANNUAL,"2027-04-30",moved))
        self.assertEqual(b["status"],"renamed_or_moved_candidate")
        replay=self.transition(b["state"],self.check(c.ANNUAL,"2027-05-07",revised,section_sha256=b["state"]["section_sha256"]))
        self.assertEqual(replay["status"],"source_regressed_or_replayed")
        self.assertEqual(replay["state"]["last_seen_sha256"],b["state"]["last_seen_sha256"])
        older=c.metadata(c.ANNUAL,"2023-10-01","2023-10-01",[2020],"2024-04-12",
                         "https://www.stat.go.jp/data/jinsui/2023np/index.html","SYNTHETIC older",table_catalog_id="000000000002")
        old=self.transition(b["state"],self.check(c.ANNUAL,"2027-05-07",older))
        self.assertEqual(old["status"],"source_removed_or_regressed")
        self.assertEqual(old["state"]["history"],b["state"]["history"])

    def test_section_only_change_flagged_without_new_edition_and_replay_denied(self):
        s=c.initial(c.ANNUAL)
        alternative=c.digest({"synthetic_section":"older listing changed"})
        r=self.transition(s,self.check(c.ANNUAL,section_sha256=alternative))
        self.assertEqual(r["status"],"catalog_changed_candidate")
        self.assertEqual(r["state"]["history"],s["history"])
        self.assertEqual(r["state"]["section_sha256"],alternative)
        b=self.transition(r["state"],self.check(c.ANNUAL,"2027-01-10",section_sha256=alternative))
        self.assertEqual(b["status"],"unchanged")
        self.assertEqual(b["alerts"],[])
        old=self.transition(b["state"],self.check(c.ANNUAL,"2027-01-17"))
        self.assertEqual(old["status"],"catalog_section_replayed")
        self.assertEqual(old["state"]["section_sha256"],alternative)
        missing=self.transition(s,self.check(c.ANNUAL,section_sha256=None))
        self.assertEqual(missing["status"],"identity_mismatch")

    def test_conditional_not_modified_requires_bound_cache_and_current_terms(self):
        s=c.initial(c.ANNUAL)
        invalid=self.transition(s,self.check(c.ANNUAL,outcome="not_modified",etag='"synthetic"'))
        self.assertEqual(invalid["status"],"identity_mismatch")
        r=self.transition(s,self.check(c.ANNUAL,etag='"synthetic"'))
        p=c.plan(r["state"],at("2027-01-10"))
        self.assertEqual(p["conditional_headers"],{"If-None-Match":'"synthetic"'})
        b=self.transition(r["state"],self.check(c.ANNUAL,"2027-01-10",outcome="not_modified",etag='"synthetic"'))
        self.assertEqual(b["status"],"unchanged")
        self.assertEqual(b["state"]["history"],r["state"]["history"])
        changed=self.transition(r["state"],self.check(c.ANNUAL,"2027-01-10",outcome="not_modified",etag='"other"'))
        self.assertEqual(changed["status"],"identity_mismatch")
        rights=self.transition(r["state"],self.check(c.ANNUAL,"2027-01-10",outcome="not_modified",etag='"synthetic"',terms=None))
        self.assertEqual(rights["status"],"rights_evidence_mismatch")
        self.assertIsNone(rights["state"]["etag"])
        with self.assertRaisesRegex(ValueError,"conditional validator"):
            c.apply(s,self.check(c.ANNUAL,etag="x\r\nInjected"))

    def test_network_failure_backoff_dedup_and_recovery(self):
        s=c.initial(c.REVISION)
        first=self.transition(s,self.check(c.REVISION,outcome="network_error",terms=None))
        self.assertEqual(first["status"],"network_error")
        self.assertEqual(first["state"]["failures"],1)
        self.assertEqual(first["state"]["next_check_at"],at("2027-01-03","10:00:00"))
        self.assertEqual(len(first["alerts"]),1)
        too_early=self.check(c.REVISION,outcome="network_error",terms=None)
        too_early["checked_at"]=at("2027-01-03","09:30:00")
        self.assertEqual(self.transition(first["state"],too_early)["status"],"not_due")
        fail=self.check(c.REVISION,outcome="network_error",terms=None)
        fail["checked_at"]=at("2027-01-03","10:00:00")
        second=self.transition(first["state"],fail)
        self.assertEqual(second["state"]["next_check_at"],at("2027-01-03","12:00:00"))
        self.assertEqual(second["alerts"],[])
        recovered=self.transition(second["state"],self.check(c.REVISION,"2027-01-04"))
        self.assertEqual(recovered["status"],"unchanged")
        self.assertEqual(recovered["state"]["failures"],0)
        self.assertEqual(recovered["state"]["next_check_at"],at("2027-01-11"))
        self.assertEqual(recovered["state"]["history"],s["history"])
        self.assertIsNone(first["state"]["last_success_at"])

    def test_backoff_cap_and_removed_or_unavailable_not_noop(self):
        s=c.initial(c.BASE)
        t=c.instant(at("2027-01-03"))
        for i in range(8):
            check=self.check(c.BASE,outcome="network_error",terms=None)
            check["checked_at"]=c.stamp(t)
            r=self.transition(s,check)
            s=r["state"]
            target=c.instant(s["next_check_at"])
            self.assertLessEqual((target-t).total_seconds(),24*3600)
            t=target
        for outcome in ("removed","unavailable","identity_unverified","terms_unavailable"):
            s0=c.initial(c.BASE)
            r=self.transition(s0,self.check(c.BASE,outcome=outcome,terms=None))
            self.assertEqual(r["status"],outcome)
            self.assertEqual(r["state"]["history"],s0["history"])
            self.assertTrue(r["review_required"])

    def test_changed_rights_projection_fails_closed(self):
        s=c.initial(c.ANNUAL)
        for terms in (None,{},deepcopy(self.terms)):
            if terms==self.terms:
                terms[c.BUREAU_TERMS]["basis"]="SYNTHETIC_CHANGED"
            r=self.transition(s,self.check(c.ANNUAL,"2027-04-16",self.annual(),terms=terms))
            self.assertEqual(r["status"],"rights_evidence_mismatch")
            self.assertEqual(r["state"]["history"],s["history"])
            self.assertIsNone(r["state"]["last_success_at"])
        # Equality alone is insufficient (Python True == 1); canonical bytes must match.
        terms=deepcopy(self.terms);terms[c.BUREAU_TERMS]["cite_source"]=1
        self.assertEqual(self.transition(s,self.check(c.ANNUAL,"2027-04-16",self.annual(),terms=terms))["status"],
                         "rights_evidence_mismatch")

    def test_scope_identity_date_grain_base_and_route_denied(self):
        s=c.initial(c.ANNUAL)
        variants=[
            {"scope":"prefecture"},{"product_id":c.BASE},{"reference_start":"2026-09-01"},
            {"reference_end":"2026-10-02"},{"census_bases":[]},{"census_bases":[2020]},
            {"publication_date":"2027-05-01"},{"entry_url":"https://example.com/annual"},
            {"entry_url":"https://www.stat.go.jp/data/jinsui/pdf/202703.pdf"},
            {"entry_url":"https://www.e-stat.go.jp/stat-search/file-download?statInfId=1"},
            {"entry_url":"https://www.stat.go.jp@evil.example/data/jinsui/2026np/index.html"},
            {"entry_url":"https://www.stat.go.jp/data/jinsui/2025np/index.html"},
            {"listing_label":""},{"unexpected_value":123},{"table_catalog_id":None},
            {"table_catalog_id":"bad"},{"entry_url":"https://www.e-stat.go.jp/stat-search/files?stat_infid=000000000002"},
            {"published_at_jst":"2027-04-15T14:00:00Z"},{"published_at_jst":"2027-04-16T14:00:00+09:00"},
        ]
        for change in variants:
            with self.subTest(change=change):
                r=self.transition(s,self.check(c.ANNUAL,"2027-04-16",self.annual(**change)))
                self.assertEqual(r["status"],"identity_mismatch")
                self.assertEqual(r["state"]["history"],s["history"])
        check=self.check(c.ANNUAL,"2027-04-16",self.annual())
        check["catalog_url"]=c.INDEX+"#1"
        self.assertEqual(self.transition(s,check)["status"],"identity_mismatch")
        census=deepcopy(self.calendar["products"][c.BASE]["baseline"])
        census["product_id"]=c.ANNUAL
        self.assertEqual(self.transition(s,self.check(c.ANNUAL,"2027-04-16",census))["status"],"identity_mismatch")

    def test_overdue_alert_once_and_window_poll_cadence(self):
        s=c.initial(c.ANNUAL)
        before=self.transition(s,self.check(c.ANNUAL,"2027-03-29"))
        self.assertEqual(before["state"]["next_check_at"],at("2027-04-01","00:00:00"))
        during=self.transition(before["state"],self.check(c.ANNUAL,"2027-04-01"))
        self.assertEqual(during["state"]["next_check_at"],at("2027-04-02"))
        due=self.transition(during["state"],self.check(c.ANNUAL,"2027-05-01"))
        self.assertEqual(due["status"],"unchanged")
        self.assertEqual([x["reason"] for x in due["alerts"]],["overdue_unconfirmed"])
        later=self.transition(due["state"],self.check(c.ANNUAL,"2027-05-08"))
        self.assertEqual(later["alerts"],[])
        self.assertEqual(later["state"]["history"],s["history"])

    def test_timestamp_jst_conflicts_and_state_pins(self):
        s=c.initial(c.ANNUAL)
        for invalid in ("2027-01-03T00:00:00Z","2027-01-03T09:00:00","2027-01-03T09:00:00+08:00",
                        "2027-02-30T09:00:00+09:00"):
            check=self.check(c.ANNUAL);check["checked_at"]=invalid
            with self.assertRaises(ValueError):
                c.apply(s,check)
        check=self.check(c.ANNUAL)
        r=self.transition(s,check)
        conflict=deepcopy(check);conflict["etag"]='"different"'
        with self.assertRaisesRegex(ValueError,"Conflicting"):
            c.apply(r["state"],conflict)
        with self.assertRaisesRegex(ValueError,"regressed"):
            c.apply(r["state"],self.check(c.ANNUAL,"2027-01-02"))
        for field,value in (("calendar_sha256","0"*64),("current_immutable_releases",{}),
                            ("last_seen_sha256","0"*64),("history",s["history"]*2)):
            changed=deepcopy(r["state"]);changed[field]=value
            with self.assertRaises(ValueError):
                c.plan(changed,at("2027-01-10"))

    def test_cli_actual_entry_point_no_partial_output_and_duplicate_keys(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            def run(*args,check=True):
                return subprocess.run([sys.executable,"-m","nihonmetrics.publication_calendar",*args],
                                      capture_output=True,check=check)
            state=root/"state.json"; state.write_bytes(run("init",c.ANNUAL).stdout)
            check=root/"check.json"; check.write_bytes(f.json_bytes(self.check(c.ANNUAL)))
            result=run("apply",str(state),str(check))
            expected=c.apply(c.initial(c.ANNUAL),self.check(c.ANNUAL))
            self.assertEqual(result.stdout,f.json_bytes(expected))
            state.write_bytes(f.json_bytes(expected["state"]))
            self.assertEqual(json.loads(run("plan",str(state),"--at",at("2027-01-04")).stdout)["due"],False)
            check.write_text('{"contract":1,"contract":2}',encoding="utf-8")
            invalid=run("apply",str(state),str(check),check=False)
            self.assertNotEqual(invalid.returncode,0)
            self.assertEqual(invalid.stdout,b"")


if __name__=="__main__":
    unittest.main()
