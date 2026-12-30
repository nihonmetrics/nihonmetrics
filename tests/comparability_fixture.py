"""Offline, invented comparison requests. Approvals are fictional test doubles."""
from copy import deepcopy
from datetime import timedelta
from unittest.mock import patch

from nihonmetrics import comparability as c, federation as f, observations as o, semantic as s
from tests.federation_fixture import SPECS
from tests.observations_fixture import legacy_profile, make_fixture
from tests.semantic_fixture import build_reference, entry

LEFT = "mock.demographics.counts"
PEER = "mock.economy.residents"


def bound_fixture():
    sem, registry, blobs, rights = build_reference()
    # A distinct mock domain with the same invented residents definition.
    # Different original table, revision, URI, raw bytes and observed value.
    old = registry["releases"][0]
    base = "https://peer.example.invalid/releases/1/"
    manifest = f.parse(blobs[old["base_uri"]+"manifest.json"])
    spec = deepcopy(registry["catalog"]["datasets"][LEFT])
    spec.update(domain="economy", indicator_id=PEER+".count")
    for name, item in spec["fields"].items():
        item["id"] = PEER+"."+name
    registry["catalog"]["datasets"][PEER] = spec
    rows = deepcopy(SPECS[0][5])
    rows[0]["value"] = 17
    raw = f.json_bytes(rows)
    scope = manifest["rights"]["sources"]["archive"]
    scope.update(table_id="mock-peer-table", revision="mock-peer-1",
                 source_url="https://source.example.invalid/mock-peer/1",
                 snapshot_sha256=f.digest(raw), citation="Fictional peer only; no official data")
    manifest.update(dataset_id=PEER, domain="economy", catalog_sha256=f.catalog_digest(registry["catalog"],PEER),
                    revision_note="Independent invented source")
    manifest["rights"]["dataset_id"] = PEER
    manifest["raw"]["archive"]["snapshot"] = f.descriptor("raw-snapshot.json",raw)
    blobs[base+"raw-snapshot.json"] = raw
    blobs[base+"raw-terms.txt"] = blobs[old["base_uri"]+"raw-terms.txt"]
    for part in manifest["partitions"]:
        portion = [r for r in rows if part["start"] <= r["period"] <= part["end"]]
        for fmt, descriptor in part["artifacts"].items():
            content = f.encode(portion,fmt)
            descriptor.update(f.descriptor(descriptor["path"],content))
            blobs[base+descriptor["path"]] = content
    mbytes = f.json_bytes(manifest)
    blobs[base+"manifest.json"] = mbytes
    record = dict(dataset_id=PEER, version="1", base_uri=base, manifest_sha256=f.digest(mbytes),previous_sha256=None)
    registry["releases"].append(record)
    item = entry(PEER,"1",scope,manifest["coverage"],"population")
    sem["entries"].append(item)
    sem["bindings"].append(dict(dataset_id=PEER,data_version="1",manifest_sha256=record["manifest_sha256"],
                                semantic_version="1",semantic_sha256=s.digest(item)))
    rights[(PEER,"1")] = deepcopy(rights[(LEFT,"1")])
    rights[(PEER,"1")]["archive"]["scope"] = deepcopy(scope)
    return sem, registry, blobs, rights


def bound_batch(sem, registry, blobs, dataset=LEFT, version="1"):
    entries, bindings = s.validate_registry(sem)
    item = entries[(dataset,bindings[(dataset,version)]["semantic_version"])]
    profile = legacy_profile(item)
    return c.BatchInput(profile), o.normalize_bound_release(registry,sem,dataset,version,blobs.__getitem__,profile)


def selected(rows, period, geography="MOCK", category=None):
    row = next(r for r in rows if r["period_id"] == period and r["geography_code"] == geography
               and (category is None or f'"{category}"' in r["dimensions_json"]))
    return c.endpoint(rows,row["observation_id"])


def request(left,right,operation="temporal",scope="synthetic_bound"):
    return dict(contract=c.VERSION,scope=scope,operation=operation,alignment="exact",left=left,right=right)


def evidence(req):
    today = s.date_today()
    return dict(contract=c.VERSION,request_sha256=s.digest(req),classification="synthetic_fixture",status="approved",
                reviewer="Fictional test reviewer (not a person or actual review)",
                evidence_url="https://review.example.invalid/comparability-test",
                reviewed=str(today),expires=str(today+timedelta(days=30)),
                rationale="Invented exact-pair test double, no official comparison clearance")


def verify_reference():
    sem, registry, blobs, rights = bound_fixture()
    decisions = []
    with patch("nihonmetrics.rights.REVIEWS",rights):
        a, ar = bound_batch(sem,registry,blobs)
        b, br = bound_batch(sem,registry,blobs,PEER)
        for req, other in (
            (request(selected(ar,"1998"),selected(ar,"1999")),a),
            (request(selected(ar,"1998"),selected(br,"1998"),"join"),b),
        ):
            with patch.object(c,"COMPARISON_REVIEWS",{s.digest(req):evidence(req)}):
                decision = c.evaluate(req,sem,a,other,release_registry=registry,reader=blobs.__getitem__)
                if decision != c.evaluate(req,sem,a,other,release_registry=registry,reader=blobs.__getitem__):
                    raise ValueError("Non-deterministic comparison decision")
                decisions.append(decision)
    sem, profile, raw = make_fixture()
    batch = c.BatchInput(profile,raw)
    rows = o.normalize(sem,profile,raw)
    req = request(selected(rows,"1942","MOCK-A","all"),selected(rows,"1943","MOCK-A","all"),
                  scope="synthetic_staging")
    with patch.object(c,"COMPARISON_REVIEWS",{s.digest(req):evidence(req)}):
        decisions.append(c.evaluate(req,sem,batch,batch))
    if any(x["publication"] for x in decisions):
        raise ValueError("Unexpected publication permission")
    return decisions


if __name__ == "__main__":
    verified = verify_reference()
    print(f"Verified {len(verified)} deterministic synthetic comparisons: "
          "bound temporal (true zero), exact cross-domain pair, and historical staging. No real approvals or publication.")
