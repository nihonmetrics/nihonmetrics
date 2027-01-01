"""Private, exact JA correction draft. Never admits or publishes the new identity."""
import argparse
from copy import deepcopy
from pathlib import Path

from . import federation as f, population_history as h, semantic as s
from .rights import require

# The authoritative definition is part of semantic meaning. A same-ID
# successor is not supported; do not weaken the semantic registry rule.
DATASET = h.DATASET + ".jacorrected"
INDICATOR = DATASET + ".count"
VERSION = "1"
ADAPTER = h.ADAPTER + "-ja-corrected"
BASE = "https://private.invalid/bureau-2024np-table2-ja-corrected-v1/"
OLD_JA = "公表表の全国範囲。JPは変換で付与する候補コードで、PDFの原字段ではない。"
NEW_JA = "公表された表の対象範囲は全国。JPは変換時に付与した候補コードであり、PDFの原表にある項目ではない。"
REVISION = "JA geography wording correction; exact prior cohort, separate semantic identity. No new source vintage."
# Only the new canonical identity and the pins derived from it may change
# in the normalized records. All factual and original provenance fields
# must match the previous reviewed rows byte-for-byte in canonical form.
CHANGED_ROW_FIELDS = {"dataset_id", "indicator_id", "value_field_id", "state_field_id",
                      "observation_id", "vintage_id", "semantic_sha256",
                      "rights_scope_sha256", "mapping_sha256"}


def decode_source(blob):
    """Same exact pinned PDF decoder, distinct canonical indicator mapping."""
    payload, locators = h.decode_source(blob)
    require(set(payload["measures"]) == {h.INDICATOR}, "Unexpected historical measure")
    return dict(payload, measures={INDICATOR:payload["measures"][h.INDICATOR]}), locators


def corrected_definition(entry):
    """Only the identified canonical JA text and its language provenance change."""
    entry = deepcopy(entry)
    geography = next(field for field in entry["fields"] if field["role"] == "geography")
    require(geography["definition_ja"] == OLD_JA and
            geography["localized"]["ja"]["definition"] == OLD_JA,
            "Expected exact original Japanese geography definition")
    geography["definition_ja"] = NEW_JA
    geography["localized"]["ja"]["definition"] = NEW_JA
    for tr in geography["localized"].values():
        require(tr["review"] is None and tr["state"] != "verified",
                "Do not transfer or discard a reviewed translation")
        tr["provenance"]["source_definition_sha256"] = s.digest(NEW_JA)
    geography["localized"]["ja"]["provenance"]["author"] = "NihonMetrics draft JA wording correction"
    return entry


def draft_metadata(old_entry, old_stage, old_mapping):
    """New ID/version under the unchanged contract, never a same-ID rewrite."""
    from . import historical_publication as hp, multisource as m
    hp.profile(old_entry,old_stage,old_mapping)
    entry = corrected_definition(old_entry)
    entry.update(dataset_id=DATASET,revision_note=REVISION + " Prior semantic SHA-256: " + hp.SEMANTIC_SHA)
    def rekey(ident):
        require(ident.startswith(h.DATASET+"."), "Unexpected historical canonical ID")
        return DATASET + ident[len(h.DATASET):]
    for field in entry["fields"]:
        field["id"] = rekey(field["id"])
    entry["row_grain"] = [rekey(ident) for ident in entry["row_grain"]]
    for indicator in entry["indicators"]:
        for key in ("id","value_field","state_field"):
            indicator[key] = rekey(indicator[key])
    mapping = deepcopy(old_mapping)
    mapping.update(adapter=ADAPTER,units={INDICATOR:mapping["units"][h.INDICATOR]})
    mapping["interpretation"].update(canonical_meaning=s.meaning(entry),
                                     meaning_sha256=s.digest(s.meaning(entry)))
    mapping["profile"].update(dataset_id=DATASET,measures={INDICATOR:mapping["profile"]["measures"][h.INDICATOR]})
    scope = deepcopy(old_stage["rights"]["sources"][h.SOURCE])
    scope["coverage"] = m.scoped_coverage(mapping)
    entry["sources"][0]["rights_scope_sha256"] = s.digest(scope)
    mapping["profile"]["semantic_sha256"] = s.digest(entry)
    require(scope["coverage"] == m.scoped_coverage(mapping), "Correction scope hash cycle")
    return entry,scope,mapping


def compare_rows(old_rows, new_rows):
    from . import historical_publication as hp
    require(len(old_rows)==len(new_rows)==len(h.YEARS), "Correction changed row inventory")
    for year,old,new in zip(h.YEARS,old_rows,new_rows):
        require(old.keys()==new.keys() and old["period_id"]==str(year) and
                {k for k in old if old[k]!=new[k]}==CHANGED_ROW_FIELDS,
                "Unexpected factual, lineage or identity difference in correction")
        require(new["dataset_id"]==DATASET and new["indicator_id"]==INDICATOR and
                hp.annotations(int(old["period_id"]))==hp.annotations(int(new["period_id"])),
                "Correction changed cohort or marker")
    return [{"period_id": row["period_id"], **hp.annotations(int(row["period_id"]))} for row in new_rows]


def prepare(root):
    """Revalidate A/B of the OLD draft, replay exact source for a NEW unapproved draft."""
    from . import historical_publication as hp, multisource as m, publication as p, rights
    verified=m.validate_local_bundle(root,h.DATASET,"1")
    require(verified.manifest_sha256==hp.STAGE_SHA and verified.semantic_sha256==hp.SEMANTIC_SHA
            and verified.classification=="official_candidate_staging" and not verified.publication,
            "Not the exact reviewed historical predecessor")
    root=Path(root).resolve()
    prior=p.canonical((root/"registry.json").read_bytes())
    entries,records=m.check_registry(prior)
    old_entry=entries[(h.DATASET,"1")]
    old_dir=root/"releases"/h.DATASET/"1"
    old_stage=p.canonical((old_dir/"manifest.json").read_bytes())
    descriptors=old_stage["raw"][h.SOURCE]
    def get(kind):
        item=descriptors[kind]
        f.safe_path(item["path"])
        path=(old_dir/item["path"]).resolve()
        require(path.is_relative_to(old_dir),"Unsafe predecessor asset")
        blob=path.read_bytes()
        require(f.descriptor(item["path"],blob)==item,"Predecessor asset changed")
        return blob
    snapshot,terms,old_mapping=get("snapshot"),get("terms"),p.canonical(get("mapping"))
    entry,scope,mapping=draft_metadata(old_entry,old_stage,old_mapping)
    periods,series,expected=m.inventory(entry,old_stage["coverage"])
    rows=m.select_rows(entry,m.replay_source(entry,entry["sources"][0],scope,mapping,snapshot,
        periods,series,VERSION),expected,{})
    old_rows=[dict(zip(m.COLUMNS,x)) for x in verified.rows]
    annotations=compare_rows(old_rows,rows)
    blobs={descriptors["snapshot"]["path"]:snapshot,descriptors["terms"]["path"]:terms,
           "mapping.json":f.json_bytes(mapping)}
    artifacts={}
    for fmt,(form,compression) in f.FORMATS.items():
        path="staging."+fmt
        blob=m.encode(rows,fmt)
        require(m.decode(blob,fmt)==rows and m.encode(rows,fmt)==blob,"Correction round-trip failure")
        blobs[path]=blob
        artifacts[fmt]=f.descriptor(path,blob)|dict(rows=len(rows),format=form,compression=compression,schema=m.CONTRACT)
    stage=deepcopy(old_stage)
    stage.update(dataset_id=DATASET,semantic_sha256=s.digest(entry),rights=dict(dataset_id=DATASET,version=VERSION,
        sources={h.SOURCE:scope}),revision_note=REVISION + " Prior stage SHA-256: " + hp.STAGE_SHA,
        raw={h.SOURCE:dict(snapshot=descriptors["snapshot"],terms=descriptors["terms"],
                           mapping=f.descriptor("mapping.json",blobs["mapping.json"]))},artifacts=artifacts)
    blobs["manifest.json"]=f.json_bytes(stage)
    record=dict(records[(h.DATASET,"1")],dataset_id=DATASET,base_uri=BASE,
                semantic_sha256=s.digest(entry),manifest_sha256=f.digest(blobs["manifest.json"]))
    registry=dict(contract=m.CONTRACT,semantic=dict(prior["semantic"],entries=[entry],bindings=[]),releases=[record])
    m.check_registry(registry)
    combined=dict(prior,semantic=dict(prior["semantic"],entries=prior["semantic"]["entries"]+[entry]),
                  releases=prior["releases"]+[record])
    m.check_registry(combined,previous=prior)
    # This entry point is strictly a private pre-review builder. Do not
    # claim the predecessor's approvals or accept an unexpectedly changed state.
    require((DATASET,VERSION) not in rights.REVIEWS and (DATASET,VERSION) not in m.PLAN_REVIEWS,
            "Correction already has review records; stop pre-review preparation")
    denials={}
    for name,call in (
        ("rights",lambda:rights.check_rights(stage["rights"])),
        ("plan",lambda:m.plan_review(record,stage,entry)),
        ("staging",lambda:m.validate_release(registry,DATASET,VERSION,lambda u:blobs[u.removeprefix(BASE)])),
        ("historical_public_profile",lambda:hp.profile(entry,stage,mapping)),
        ("display",lambda:p.verified_display(entry))):
        try:
            call()
        except ValueError as error:
            denials[name]=str(error)
        else:
            raise ValueError("Unexpected approval: "+name)
    require(denials["rights"]=="No exact audited source inventory" and
            denials["plan"]=="No trusted exact staging plan review" and
            denials["staging"]==denials["rights"],"Unexpected correction staging gate result")
    require(sum(x["observation_type"]=="census_benchmark" for x in annotations)==5 and
            sum(x["methodology_boundary"]!="none" for x in annotations)==10,
            "Correction changed methodology boundaries")
    qa=dict(publication=False,classification="private_unapproved_localization_correction",
            predecessor=dict(dataset_id=h.DATASET,version="1",semantic_sha256=hp.SEMANTIC_SHA,
                manifest_sha256=hp.STAGE_SHA,preserved=True),
            dataset_id=DATASET,version=VERSION,semantic_sha256=s.digest(entry),
            manifest_sha256=record["manifest_sha256"],mapping_sha256=s.digest(mapping),
            rights_scope_sha256=s.digest(scope),registry_sha256=f.digest(f.json_bytes(registry)),
            rows=len(rows),census_benchmarks=5,methodology_boundaries=10,
            changed_row_fields=sorted(CHANGED_ROW_FIELDS),annotations=annotations,
            artifacts=artifacts,gate_denials=denials)
    return registry,blobs,qa,p.display_targets(entry)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reviewed_private_stage",type=Path)
    parser.add_argument("new_private_output",type=Path)
    args=parser.parse_args()
    registry,blobs,qa,targets=prepare(args.reviewed_private_stage)
    out=args.new_private_output
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    dest=out/"releases"/DATASET/VERSION
    dest.mkdir(mode=0o700,parents=True)
    for path,blob in {"registry.json":f.json_bytes(registry),"qa.json":f.json_bytes(qa),
                      "language-review-targets.json":f.json_bytes(dict(status="prospective draft only",targets=targets)),
                      **{str(dest.relative_to(out)/k):v for k,v in blobs.items()}}.items():
        with (out/path).open("xb") as file:
            file.write(blob)
        (out/path).chmod(0o600)
    print(f"PRIVATE unapproved draft: {qa['rows']} unchanged facts, 5 benchmarks, 10 boundaries; manifest {qa['manifest_sha256']}. No admission or publication.")


if __name__=="__main__":
    main()
