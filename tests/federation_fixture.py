"""Build synthetic releases from immutable checked-in source fixtures.

The only mock approvals live in this test harness. No official source access.
"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from nihonmetrics import federation as f

ROOT = Path(__file__).resolve().parents[1] / "fixtures/federation"
DATASETS = {"mock.demographics.counts": "annual", "mock.economy.counts": "monthly"}
TERMS = b"Fictional test terms: only for the synthetic test harness. No government source.\n"
LANG = {
    "en": ("Period", "Geography", "Count", "Observation status"),
    "ja": ("期間", "地域", "件数", "観測状態"),
    "zh": ("期间", "地区", "计数", "观测状态"),
    "ko": ("기간", "지역", "건수", "관측 상태"),
}
DESCRIPTIONS = {
    "en": "Invented test field; no real statistics.",
    "ja": "架空のテスト項目。実際の統計ではありません。",
    "zh": "虚构测试字段，非真实统计。",
    "ko": "가상의 테스트 필드이며 실제 통계가 아닙니다.",
}


def catalog():
    datasets = {}
    for dataset, grain in DATASETS.items():
        fields = {}
        for i, (name, dtype, unit, definition) in enumerate(zip(
            f.COLUMNS, ("string", "string", "int64", "string"),
            ("period", "code", "count", "code"),
            ("Calendar period", "Fictional geography", "Invented count", "Missingness status"),
        )):
            fields[name] = dict(id=dataset+"."+name, type=dtype, unit=unit, definition=definition,
                original_ja=LANG["ja"][i], original_field=name,
                localized={lang: dict(label=labels[i], description=DESCRIPTIONS[lang],
                    translation_provenance="Synthetic fixture draft v1", human_review=False)
                           for lang, labels in LANG.items()})
        datasets[dataset] = dict(domain=dataset.split(".")[1], indicator_id=dataset+".count",
                                 grain=grain, geography="MOCK", fields=fields)
    return dict(version=f.CONTRACT, datasets=datasets)


def row(period, value, state="observed"):
    return dict(period=period, geography="MOCK", value=value, state=state)


# Explicitly invented historic series, including true zero and suppression.
SPECS = (
    ("mock.demographics.counts", "1", "1998", "2002", {"2000": "mock archive unavailable"},
     [row("1998", 1), row("1999", 0), row("2001", None, "suppressed"), row("2002", 5)],
     [("1998", "2000"), ("2001", "2002")], "Initial invented archive"),
    ("mock.demographics.counts", "2", "1998", "2002", {"2000": "mock archive unavailable"},
     [row("1998", 2), row("1999", 0), row("2001", None, "suppressed"), row("2002", 5)],
     [("1998", "2000"), ("2001", "2002")], "Mock source revised the 1998 count"),
    ("mock.economy.counts", "1", "2000-11", "2001-02", {"2000-12": "mock archive unavailable"},
     [row("2000-11", 8), row("2001-01", 9), row("2001-02", None, "not_available")],
     [("2000-11", "2001-02")], "Initial invented monthly archive"),
)


def build():
    cat = catalog()
    registry = dict(contract=f.CONTRACT, catalog=cat, releases=[])
    blobs, reviews, manifests = {}, {}, {}
    today = datetime.now(timezone.utc).date()
    for dataset, rev, earliest, latest, gaps, rows, partitions, note in SPECS:
        key = dataset, rev
        base = "https://" + dataset.split(".")[1] + ".example.invalid/releases/" + rev + "/"
        raw_bytes = (ROOT / (dataset+"-v"+rev+".raw.json")).read_bytes()
        if raw_bytes != f.json_bytes(rows):
            raise ValueError("Mock immutable source fixture changed")
        terms_bytes = (ROOT / "mock-terms.txt").read_bytes()
        if terms_bytes != TERMS:
            raise ValueError("Mock terms evidence changed")
        scope = dict(publisher="Fictional publisher", table_id=dataset, revision="mock-"+rev,
            source_url="https://source.example.invalid/"+dataset+"/"+rev, released="2020-01-01",
            retrieved="2020-02-01T00:00:00Z", snapshot_sha256=f.digest(raw_bytes),
            terms_url="https://source.example.invalid/mock-terms", terms_revision="mock-1",
            terms_sha256=f.digest(TERMS), license="PDL-1.0",
            citation="Fictional test source only: "+dataset+" "+rev,
            transformation="Synthetic identity transform v1", route="download", api_credit=None)
        coverage = dict(grain=DATASETS[dataset], earliest=earliest, latest=latest, gaps=gaps)
        scope.update(coverage=f.json_bytes(coverage).decode().strip(), gaps=f.json_bytes(gaps).decode().strip())
        reviews[key] = {"archive": dict(status="approved", reviewer="Fictional test reviewer",
            reviewed=str(today), expires=str(today+timedelta(days=30)), exceptions="cleared",
            evidence_url="https://review.example.invalid/mock", redistribution=True,
            adaptation=True, compatible=True, scope=deepcopy(scope))}
        parent = next((r["manifest_sha256"] for r in registry["releases"]
                       if r["dataset_id"] == dataset and int(r["version"]) == int(rev)-1), None)
        raw = {"archive": {}}
        for name, path, blob in (("snapshot", "raw-snapshot.json", raw_bytes),
                                 ("terms", "raw-terms.txt", TERMS)):
            raw["archive"][name] = f.descriptor(path, blob)
            blobs[base+path] = blob
        manifest = dict(contract=f.CONTRACT, synthetic=True, dataset_id=dataset, version=rev,
            domain=cat["datasets"][dataset]["domain"], previous_sha256=parent,
            catalog_sha256=f.catalog_digest(cat, dataset),
            dependencies=dict(core=f.CONTRACT, catalog=f.CONTRACT, encoder=f.ENCODER,
                              transform="mock-identity-v1", joins=[], datasets=[]),
            coverage=coverage, revision_note=note, rights=dict(dataset_id=dataset, version=rev,
                                                               sources={"archive": scope}),
            raw=raw, partitions=[])
        for start, end in partitions:
            portion = [r for r in rows if start <= r["period"] <= end]
            assets = {}
            for fmt, (format_name, compression) in f.FORMATS.items():
                path = "data-"+start+"_"+end+"."+fmt
                content = f.encode(portion, fmt)
                assets[fmt] = f.descriptor(path, content) | dict(rows=len(portion), format=format_name,
                                                                compression=compression, schema=f.CONTRACT)
                blobs[base+path] = content
            manifest["partitions"].append(dict(start=start, end=end, artifacts=assets))
        encoded = f.json_bytes(manifest)
        blobs[base+"manifest.json"] = encoded
        manifests[key] = manifest
        registry["releases"].append(dict(dataset_id=dataset, version=rev, base_uri=base,
                                         manifest_sha256=f.digest(encoded), previous_sha256=parent))
    return registry, manifests, blobs, reviews


def verify_reference():
    registry, manifests, blobs, reviews = build()
    pinned = f.parse((ROOT/"registry.json").read_bytes())
    if registry != pinned:
        raise ValueError("Reference registry differs from committed immutable pins")
    for key, manifest in manifests.items():
        path = ROOT / (key[0]+"-v"+key[1]+".json")
        if manifest != f.parse(path.read_bytes()):
            raise ValueError("Reference manifest differs from committed immutable pins")
    with patch("nihonmetrics.rights.REVIEWS", reviews):
        return [f.resolve(pinned, r["dataset_id"], r["version"], blobs.__getitem__)
                for r in pinned["releases"]]


if __name__ == "__main__":
    verified = verify_reference()
    print("Verified", len(verified), "synthetic releases:",
          sum(len(r.rows) for r in verified), "rows across versions;",
          sum(len(r.downloads) for r in verified), "compressed artifacts. No official data.")
