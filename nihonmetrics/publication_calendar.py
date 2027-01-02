"""Read-only, offline population publication-calendar and metadata detector.

A calendar predicts checking windows, never editions. A check envelope is a
metadata transcription from a permitted official read, not raw-source evidence
or a rights grant. No network, acquisition, release, or website write occurs.
"""
import argparse
from copy import deepcopy
from datetime import date, datetime, timedelta, timezone
import json
import re
import sys
from urllib.parse import parse_qs, urlsplit

from . import federation as f, population_metrics as population

CONTRACT = "population-publication-calendar-1.0.0"
STATE = "population-publication-watch-state-1.0.0"
CHECK = "population-publication-check-1.0.0"
JST = timezone(timedelta(hours=9))
INDEX = "https://www.stat.go.jp/data/jinsui/2.html"
METHOD = "https://www.stat.go.jp/data/jinsui/1.html#6"
BULLETIN = "https://www.stat.go.jp/data/jinsui/pdf/202612.pdf"
BUREAU_TERMS = "https://www.stat.go.jp/info/riyou.html"
ESTAT_TERMS = "https://www.e-stat.go.jp/en/terms-of-use"
ANNUAL = "national-annual-oct1"
BASE = "national-census-base"
PROVISIONAL = "national-monthly-provisional"
FINAL = "national-monthly-final"
REVISION = "national-intercensal-monthly"

# Factual projection of the official policies read on 2027-01-02 JST.
# Includes SHA-256 of the rendered terms sections (not original HTTP bytes).
# Not a reviewed data-rights scope or legal clearance.
_TERMS = {
    BUREAU_TERMS: {
        "basis": "PDL-1.0", "stated_adoption": "2025-03-07",
        "rendered_terms_sha256": "95a99b535f7bba07475bdf3f43c89f64c17e9b8f1f8a1ae192a9ed8d5c1d4f3a",
        "cite_source": True, "disclose_processing": True,
        "third_party_and_exceptions_check": True,
        "separate_rules_excluded": True, "numeric_facts_distinguished": True,
    },
    ESTAT_TERMS: {
        "basis": "e-Stat-GJSTU-2.0", "stated_adoption": "2016-01-29",
        "rendered_terms_sha256": "3ce5b5104237e1b9f8daacd713637e3b6d2105242c501c6366cacc0c368e51a0",
        "cite_source": True, "disclose_processing": True,
        "third_party_and_exceptions_check": True,
        "separate_rules_excluded": True, "numeric_facts_distinguished": True,
        "api_and_gis_separate_terms": True,
    },
}


def digest(value):
    return f.digest(f.json_bytes(value))


def rendered_text_sha256(text):
    """Fingerprints a separately selected rendered section, not HTTP bytes.

    Strip renderer link ordinals (retain visible link text), collapse whitespace,
    and hash UTF-8. Caller must exclude navigation and renderer line prefixes.
    """
    require(type(text) is str and 0<len(text)<=1_000_000,"Invalid rendered metadata section")
    normalized=re.sub(r"【[0-9]+†([^】]*)】",r"\g<1>",text)
    normalized=re.sub(r"\s+"," ",normalized).strip()
    require(bool(normalized),"Empty rendered metadata section")
    return f.digest(normalized.encode("utf-8"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(value, names):
    require(type(value) is dict and set(value) == set(names), "Unexpected metadata fields")


def day(value):
    require(type(value) is str and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value), "Invalid ISO date")
    return date.fromisoformat(value)


def instant(value):
    require(type(value) is str and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+09:00", value),
            "Timestamp must be explicit JST (+09:00), seconds precision")
    return datetime.fromisoformat(value)


def stamp(value):
    return value.astimezone(JST).isoformat(timespec="seconds")


def metadata(product, start, end, bases, published, url, label, revision=None, *,
             table_catalog_id=None, published_at_jst=None):
    """Canonical metadata envelope, no source values or quality approval."""
    return dict(product_id=product, scope="national", reference_start=start, reference_end=end,
                census_bases=bases, publication_date=published, entry_url=url,
                listing_label=label, explicit_revision=revision, table_catalog_id=table_catalog_id,
                published_at_jst=published_at_jst)


def window(start, end, ref_start, ref_end, evidence, precision):
    return dict(start_jst=start, end_jst=end, reference_start=ref_start,
                reference_end=ref_end, evidence_url=evidence, precision=precision,
                confirmed_publication_date=None)


def product_specs():
    # Dates are source reference periods, not inferred observations. Late-month
    # windows use days 21..end only as an internal checking convention.
    months = (("2027-01-21","2027-01-31","2027-01-01","2026-08-01"),
              ("2027-02-21","2027-02-28","2027-02-01","2026-09-01"),
              ("2027-03-21","2027-03-31","2027-03-01","2026-10-01"))
    def month_windows(i):
        return [window(row[0],row[1],row[i],row[i],BULLETIN+"#page=5","late_month_planning")
                for row in months]
    annual_2024 = metadata(ANNUAL,"2024-10-01","2024-10-01",[2020],"2025-04-14",
                           "https://www.stat.go.jp/data/jinsui/2024np/index.html",
                           "2024 national annual October 1 estimates",table_catalog_id="000040268910",
                           published_at_jst="2025-04-14T14:00:00+09:00")
    census_2025 = metadata(BASE,"2025-10-01","2025-10-01",[2025],"2026-11-20",
                           "https://www.e-stat.go.jp/stat-search/files?layout=datalist&lid=000001495006&page=1",
                           "2025 Census-base national Table 1",table_catalog_id="000040526742",
                           published_at_jst="2026-11-20T14:00:00+09:00")
    monthly = lambda pid, ref, label: metadata(pid,ref,ref,[2025],"2026-12-21",BULLETIN,label)
    old_revision = metadata(REVISION,"2015-11-01","2020-09-01",[2015,2020],"2022-02-03",
                            "https://www.stat.go.jp/data/jinsui/2-6.html",
                            "2015 and 2020 Census intercensal national monthly correction")
    return {
        ANNUAL: dict(frequency="annual", catalog_url=INDEX+"#2", methodology_url=METHOD,
                     baseline=annual_2024, windows=[window("2027-04-01","2027-04-30",
                         "2026-10-01","2026-10-01",METHOD,"normal_month_not_exact")],
                     release_tags=["population-totals-v1"], pending_notice=None),
        BASE: dict(frequency="irregular", catalog_url=INDEX+"#2", methodology_url=METHOD,
                   baseline=census_2025, windows=[], release_tags=["population-censusbase-2025-v1"],
                   pending_notice=None),
        PROVISIONAL: dict(frequency="monthly", catalog_url=INDEX+"#1", methodology_url=METHOD,
                          baseline=monthly(PROVISIONAL,"2026-12-01","December 2026 provisional monthly estimate"),
                          windows=month_windows(2), release_tags=[], pending_notice=None),
        FINAL: dict(frequency="monthly", catalog_url=INDEX+"#1", methodology_url=METHOD,
                    baseline=monthly(FINAL,"2026-07-01","July 2026 final monthly estimate"),
                    windows=month_windows(3), release_tags=[], pending_notice=None),
        REVISION: dict(frequency="irregular", catalog_url=INDEX+"#3", methodology_url=METHOD,
                       baseline=old_revision, windows=[], release_tags=[],
                       pending_notice=dict(reference_start="2020-11-01",reference_end="2025-09-01",
                           census_bases=[2020,2025], evidence_url=BULLETIN+"#page=2",
                           expected_publication_date=None, status="announced_not_observed")),
    }


def calendar():
    specs = product_specs()
    # Actual immutable release publication timestamps from GitHub, not source dates.
    published = {
        "population-totals-v1":"2027-01-01T09:52:30+09:00",
        "population-history-ja-corrected-v1":"2027-01-01T16:33:57+09:00",
        "population-censusbase-2025-v1":"2027-01-02T11:56:04+09:00",
        "population-precensus-1872-v1":"2027-01-02T16:16:28+09:00",
    }
    releases = {tag: dict(dataset_id=edition.dataset, version="1", manifest_sha256=edition.manifest_sha,
                          registry_sha256=edition.registry_sha, published_at_jst=published[tag],
                          release_url="https://github.com/nihonmetrics/demographics/releases/tag/"+tag)
                for tag,edition in population.EDITIONS.items()}
    section_pins = {
        INDEX+"#1":"db28207affaadfa095ccabb1ed0857dfca0b53223989e6eb0c86d13baddacd57",
        INDEX+"#2":"beef7bbdbe929e865a0aa532a96f66717f33232503300cdebe3ffd716f424a46",
        INDEX+"#3":"d8d3e239dd7492bc638164fccd2804b9dad6524ebdf59362b869e5745635b9b6",
    }
    for item in specs.values():
        item["baseline_section_sha256"] = section_pins[item["catalog_url"]]
        item["source_authority"] = "Statistics Bureau of Japan"
        item["baseline_evidence_date_jst"] = "2027-01-02"
        item["terms_projection_sha256"] = digest(_TERMS)
        item["fallback_interval_days"] = 7
    return dict(contract=CONTRACT, version="1.0.0", timezone="Asia/Tokyo",
                classification="read_only_metadata_calendar", acquisition=False, publication=False,
                terms_projection=deepcopy(_TERMS), terms_projection_sha256=digest(_TERMS),
                text_fingerprint_profile="rendered-section-whitespace-normalized-v1",
                products=specs, immutable_releases=releases,
                archived_release_tags=["population-history-ja-corrected-v1","population-precensus-1872-v1"],
                excluded_product_note="November 2026 monthly supplement for October 2025–May 2026 is not the announced intercensal correction.")


def _spec(product):
    specs = calendar()["products"]
    require(type(product) is str and product in specs, "Unknown product identity")
    return specs[product]


def _link(product, url, start):
    require(type(url) is str and len(url) <= 400 and not re.search(r"[\s\\]",url), "Invalid entry URL")
    u=urlsplit(url)
    require(u.scheme=="https" and not u.fragment and u.netloc in {"www.stat.go.jp","www.e-stat.go.jp"},
            "Unverified entry authority")
    if u.netloc=="www.e-stat.go.jp":
        require(product in {ANNUAL,BASE} and u.path=="/stat-search/files", "Not an official metadata catalog")
        q=parse_qs(u.query,strict_parsing=True)
        require(set(q) in ({"stat_infid"},{"layout","lid","page"}) and
                all(len(v)==1 and re.fullmatch(r"[A-Za-z0-9]+",v[0]) for v in q.values()) and
                ("stat_infid" not in q or q["stat_infid"][0].isdigit()) and
                ("lid" not in q or (q["lid"][0].isdigit() and q["layout"]==["datalist"] and q["page"][0].isdigit())),
                "Unrecognized official catalog identifier")
    else:
        require(not u.query, "Unexpected catalog query")
        if product in {ANNUAL, BASE}:
            require(u.path==f"/data/jinsui/{start.year}np/index.html", "Wrong annual entry identity")
        elif product in {PROVISIONAL, FINAL}:
            require(re.fullmatch(r"/data/jinsui/pdf/\d{4}(?:0[1-9]|1[0-2])\.pdf",u.path),
                    "Not an ordinary monthly bulletin")
        else:
            require(re.fullmatch(r"/data/jinsui/2-\d+\.html",u.path), "Not a revision index entry")


def validate_metadata(product, value, now):
    fields(value, {"product_id","scope","reference_start","reference_end","census_bases",
                   "publication_date","entry_url","listing_label","explicit_revision",
                   "table_catalog_id","published_at_jst"})
    require(value["product_id"]==product and value["scope"]=="national", "Product/scope mismatch")
    start,end,published=map(day,(value["reference_start"],value["reference_end"],value["publication_date"]))
    require(start <= end <= published <= now.date(), "Unverified/future publication or reference date")
    if value["published_at_jst"] is not None:
        published_at=instant(value["published_at_jst"])
        require(published_at.date()==published and published_at<=now,"Publication timestamp mismatch")
    bases=value["census_bases"]
    require(type(bases) is list and all(type(y) is int and 1920 <= y <= end.year+1 and y%5==0 for y in bases),
            "Unknown or invalid explicit Census base")
    table=value["table_catalog_id"]
    if product in {ANNUAL,BASE}:
        require(type(table) is str and re.fullmatch(r"[0-9]{12}",table),"Exact national Table 1 catalog ID required")
        require(start==end and (start.month,start.day)==(10,1) and len(bases)==1,
                "Not an annual October 1 observation")
        if product==ANNUAL:
            require(start.year%5!=0 and 0<start.year-bases[0]<=4, "Census benchmark or unsupported annual base")
        else:
            require(start.year==bases[0], "Not a distinct Census-base benchmark")
    elif product in {PROVISIONAL,FINAL}:
        require(table is None,"Monthly bulletin is not the annual Table 1")
        require(start==end and start.day==1 and len(bases)==1 and bases[0]<=start.year,
                "Not an ordinary monthly first-day estimate")
    else:
        require(table is None,"Intercensal index entry is not the annual Table 1")
        require(len(bases)==2 and bases[1]==bases[0]+5 and
                start==date(bases[0],11,1) and end==date(bases[1],9,1),
                "Not a national intercensal monthly range")
    _link(product,value["entry_url"],start)
    query=parse_qs(urlsplit(value["entry_url"]).query)
    require("stat_infid" not in query or query["stat_infid"]==[table],"Catalog file identity mismatch")
    for key in ("listing_label","explicit_revision"):
        text=value[key]
        require((key=="explicit_revision" and text is None) or
                (type(text) is str and text==text.strip() and 0<len(text)<=180 and
                 not any(ord(c)<32 for c in text)), "Invalid metadata label")
    return value


def reference(value):
    return value["reference_start"],value["reference_end"]


def release_bindings(product):
    c=calendar()
    return {tag:c["immutable_releases"][tag] for tag in c["products"][product]["release_tags"]}


def initial(product):
    spec=_spec(product)
    return dict(contract=STATE, calendar_sha256=digest(calendar()), product_id=product,
                current_immutable_releases=release_bindings(product),
                history=[deepcopy(spec["baseline"])], last_seen_sha256=digest(spec["baseline"]),
                section_history=[spec["baseline_section_sha256"]], section_sha256=spec["baseline_section_sha256"],
                last_checked_at=None, last_success_at=None, last_check_sha256=None,
                next_check_at=None, failures=0, etag=None, status="pinned_baseline_unchecked", alerted=[])


def _etag(value):
    return value is None or (type(value) is str and len(value)<=256 and
                             re.fullmatch(r'(?:W/)?"[!#-~]*"',value) is not None)


def _sha(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}",value) is not None


def validate_state(state):
    product=state.get("product_id") if type(state) is dict else None
    base=initial(product)
    fields(state,base)
    require(state["contract"]==STATE and state["calendar_sha256"]==base["calendar_sha256"] and
            state["current_immutable_releases"]==base["current_immutable_releases"], "State pin mismatch")
    history=state["history"]
    require(type(history) is list and 0<len(history)<=2048 and history[0]==base["history"][0],
            "State history missing pinned baseline")
    checked=instant(state["last_checked_at"]) if state["last_checked_at"] is not None else None
    success=instant(state["last_success_at"]) if state["last_success_at"] is not None else None
    now=checked or datetime(2027,1,2,23,59,59,tzinfo=JST)
    seen=set()
    for row in history:
        validate_metadata(product,row,now)
        h=digest(row)
        require(h not in seen,"Duplicate history fingerprint")
        seen.add(h)
    require(all(reference(a)<=reference(b) for a,b in zip(history,history[1:])) and
            state["last_seen_sha256"]==digest(history[-1]), "State history regressed or fingerprint changed")
    sections=state["section_history"]
    require(type(sections) is list and 0<len(sections)<=2048 and sections[0]==base["section_sha256"] and
            all(_sha(h) for h in sections) and len(sections)==len(set(sections)) and
            state["section_sha256"]==sections[-1], "State section fingerprint mismatch")
    require(type(state["failures"]) is int and 0<=state["failures"]<=32 and _etag(state["etag"]),
            "Invalid cache/backoff state")
    alerts=state["alerted"]
    require(type(alerts) is list and len(alerts)<=4096 and all(_sha(x) for x in alerts) and
            len(alerts)==len(set(alerts)), "Invalid alert history")
    if checked is None:
        require(state==base, "Unchecked state must equal pinned initial state")
    else:
        require(checked.date()>=day(_spec(product)["baseline_evidence_date_jst"]) and
                _sha(state["last_check_sha256"]) and instant(state["next_check_at"])>=checked and
                (success is None or success<=checked) and (state["etag"] is None or success is not None) and
                (len(history)==1 or (success is not None and day(history[-1]["publication_date"])<=success.date())) and
                (len(sections)==1 or success is not None),
                "Inconsistent check/cache timestamps")
    return state


def windows(state, now):
    spec=_spec(state["product_id"])
    seen={reference(r) for r in state["history"]}
    result=[]
    for w in spec["windows"]:
        start,end=day(w["start_jst"]),day(w["end_jst"])
        if (w["reference_start"],w["reference_end"]) in seen:
            status="observed_metadata"
        elif now.date()<start:
            status="expected_future"
        elif now.date()<=end:
            status="expected_window"
        else:
            status="overdue_unconfirmed"
        result.append(deepcopy(w)|{"status":status})
    pending=deepcopy(spec["pending_notice"])
    if pending is not None and any(reference(r)==(pending["reference_start"],pending["reference_end"])
                                   and r["census_bases"]==pending["census_bases"] for r in state["history"]):
        pending["status"]="observed_metadata_requires_review"
    return result,pending


def _next(state, now):
    ws,_=windows(state,now)
    interval=1 if any(w["status"]=="expected_window" for w in ws) else 7
    target=now+timedelta(days=interval)
    for w in ws:
        if w["status"]=="expected_future":
            # Internal poll time only, not claimed publication day/time.
            start=datetime.combine(day(w["start_jst"]),datetime.min.time(),tzinfo=JST)
            target=min(target,start)
    return stamp(target)


def plan(state, at):
    validate_state(state)
    now=instant(at)
    require(now.date()>=day(_spec(state["product_id"])["baseline_evidence_date_jst"]) and
            (state["last_checked_at"] is None or now>=instant(state["last_checked_at"])), "Plan timestamp regressed")
    ws,notice=windows(state,now)
    due=state["next_check_at"] is None or now>=instant(state["next_check_at"])
    return dict(contract=CONTRACT, product_id=state["product_id"], planned_at_jst=at,
                last_checked_at=state["last_checked_at"],last_success_at=state["last_success_at"],
                last_status=state["status"],last_seen_sha256=state["last_seen_sha256"],
                section_sha256=state["section_sha256"], current_immutable_releases=deepcopy(state["current_immutable_releases"]),
                due=due, next_check_at=state["next_check_at"], windows=ws, pending_notice=notice,
                catalog_url=_spec(state["product_id"])["catalog_url"],
                conditional_headers={"If-None-Match":state["etag"]} if due and state["etag"] else {},
                acquisition=False, publication=False)


def envelope(product, at, record=None, *, outcome="ok", terms=None, etag=None, section_sha256=None):
    """Construct a check from separately read official metadata; no I/O."""
    return dict(contract=CHECK, product_id=product, checked_at=at,
                catalog_url=_spec(product)["catalog_url"], outcome=outcome, record=record,
                terms_projection=terms, etag=etag, section_sha256=section_sha256)


def apply(state, check):
    """Pure transition; only private monitor state may change, never release pins."""
    validate_state(state)
    fields(check,{"contract","product_id","checked_at","catalog_url","outcome","record","terms_projection","etag","section_sha256"})
    product=state["product_id"]
    require(check["contract"]==CHECK and check["product_id"]==product, "Check product/contract mismatch")
    now=instant(check["checked_at"])
    when=check["checked_at"]
    require(now.date()>=day(_spec(product)["baseline_evidence_date_jst"]),"Check predates calendar evidence")
    request_sha=digest(check)
    result=lambda st,status,alerts: dict(state=st,status=status,alerts=alerts,
        acquisition=False,publication=False,
        review_required=status not in {"unchanged","replayed_check","not_due"} or bool(alerts))
    if state["last_checked_at"] is not None:
        previous=instant(state["last_checked_at"])
        require(now>=previous,"Check timestamp regressed")
        if now==previous:
            require(request_sha==state["last_check_sha256"],"Conflicting check at same timestamp")
            return result(deepcopy(state),"replayed_check",[])
    if state["next_check_at"] is not None and now<instant(state["next_check_at"]):
        return result(deepcopy(state),"not_due",[])
    require(check["outcome"] in {"ok","not_modified","network_error","unavailable","removed","identity_unverified","terms_unavailable"},
            "Unknown transport outcome")
    require(_etag(check["etag"]),"Invalid conditional validator")
    out=deepcopy(state)
    out.update(last_checked_at=when,last_check_sha256=request_sha)
    alerts=[]
    def alert(reason, identity):
        key=digest(dict(product=product,reason=reason,identity=identity))
        if key not in out["alerted"]:
            # Fail closed rather than truncate deduplication history.
            require(len(out["alerted"])<4096,"Alert history exhausted; versioned review needed")
            out["alerted"].append(key)
            alerts.append(dict(id=key,reason=reason,identity=identity))
    def block(reason, identity):
        alert(reason,identity)
        out.update(status=reason,etag=None,failures=min(out["failures"]+1,32))
        hours=min(2**min(out["failures"]-1,5),24)
        out["next_check_at"]=stamp(now+timedelta(hours=hours))
        return result(out,reason,alerts)
    if check["catalog_url"]!=_spec(product)["catalog_url"]:
        return block("identity_mismatch","catalog")
    if check["outcome"]!="ok" and (check["record"] is not None or check["section_sha256"] is not None):
        return block("identity_mismatch","unexpected_record_or_section")
    if check["outcome"] in {"network_error","unavailable","removed","identity_unverified","terms_unavailable"}:
        return block(check["outcome"],"transport")
    if type(check["terms_projection"]) is not dict or check["terms_projection"]!=_TERMS or digest(check["terms_projection"])!=digest(_TERMS):
        return block("rights_evidence_mismatch","terms_projection")
    if check["outcome"]=="not_modified":
        if state["last_success_at"] is None or state["etag"] is None or check["etag"]!=state["etag"]:
            return block("identity_mismatch","unbound_not_modified")
        status="unchanged"
    else:
        section=check["section_sha256"]
        if not _sha(section):
            return block("identity_mismatch","missing_section_fingerprint")
        section_changed=section!=out["section_sha256"]
        if section_changed and section in out["section_history"]:
            return block("catalog_section_replayed",section)
        try:
            row=validate_metadata(product,check["record"],now)
        except (ValueError, TypeError, KeyError):
            return block("identity_mismatch","record")
        pin=digest(row)
        last=out["history"][-1]
        if pin==out["last_seen_sha256"]:
            status="unchanged"
        elif pin in {digest(x) for x in out["history"]}:
            # A stale cached/listing response is not a successful fresh check.
            return block("source_regressed_or_replayed",pin)
        elif reference(row)<reference(last):
            return block("source_removed_or_regressed",pin)
        else:
            require(len(out["history"])<2048,"Metadata history exhausted; versioned review needed")
            status="revision_candidate" if product==REVISION or reference(row)==reference(last) else "new_edition_candidate"
            if reference(row)==reference(last) and row["entry_url"]!=last["entry_url"]:
                status="renamed_or_moved_candidate"
            out["history"].append(deepcopy(row))
            out["last_seen_sha256"]=pin
            alert(status,pin)
        if section_changed:
            require(len(out["section_history"])<2048,"Section history exhausted; versioned review needed")
            out["section_history"].append(section)
            out["section_sha256"]=section
            if status=="unchanged":
                status="catalog_changed_candidate"
                alert(status,section)
    out.update(status=status,last_success_at=when,failures=0,etag=check["etag"])
    ws,_=windows(out,now)
    for w in ws:
        if w["status"]=="overdue_unconfirmed":
            alert("overdue_unconfirmed",w["reference_start"]+"/"+w["reference_end"])
    out["next_check_at"]=_next(out,now)
    return result(out,status,alerts)


def _load(path):
    # Reject duplicate keys, non-finite constants and unbounded local inputs.
    def pairs(items):
        obj={}
        for k,v in items:
            require(k not in obj,"Duplicate JSON key")
            obj[k]=v
        return obj
    def bad(_):
        raise ValueError("Non-finite JSON constant")
    with open(path,"rb") as file:
        blob=file.read(4_000_001)
    require(len(blob)<=4_000_000,"Oversized metadata envelope")
    return json.loads(blob,object_pairs_hook=pairs,parse_constant=bad)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    cmd=parser.add_subparsers(dest="action",required=True)
    cmd.add_parser("calendar")
    fp=cmd.add_parser("fingerprint"); fp.add_argument("section")
    init=cmd.add_parser("init"); init.add_argument("product",choices=sorted(product_specs()))
    p=cmd.add_parser("plan"); p.add_argument("state"); p.add_argument("--at",required=True)
    a=cmd.add_parser("apply"); a.add_argument("state"); a.add_argument("check")
    args=parser.parse_args()
    try:
        if args.action=="calendar": value=calendar()
        elif args.action=="fingerprint":
            with open(args.section,encoding="utf-8") as file:
                section=file.read(1_000_001)
            value=dict(profile="rendered-section-whitespace-normalized-v1",
                       sha256=rendered_text_sha256(section),publication=False)
        elif args.action=="init": value=initial(args.product)
        elif args.action=="plan": value=plan(_load(args.state),args.at)
        else: value=apply(_load(args.state),_load(args.check))
        sys.stdout.buffer.write(f.json_bytes(value))
    except (ValueError,TypeError,KeyError,OSError,OverflowError) as error:
        parser.exit(1,f"Calendar inspection denied: {error}\n")


if __name__=="__main__":
    main()
