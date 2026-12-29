"""Source-grounded synthetic definitions, with no official claim or reviewed translations."""
from copy import deepcopy
import json
from pathlib import Path
from unittest.mock import patch

from nihonmetrics import federation as f, semantic as s
from tests.federation_fixture import build

ROOT = Path(__file__).resolve().parents[1] / "fixtures/semantic"
LANGS = ("en","ja","zh","ko")
TEXT = {
    "population": (("Residents","居住者数","居民人数","거주자 수"),
                   ("Number of residents in the fictional area at year end.",
                    "架空地域の年末居住者数。","虚构地区年末居民人数。","가상 지역의 연말 거주자 수.")),
    "transactions": (("Retail transactions","小売取引件数","零售交易次数","소매 거래 건수"),
                     ("Number of fictional retail transactions during a month.",
                      "架空の小売取引の月間件数。","虚构零售交易的月度次数。","가상 소매 거래의 월간 건수.")),
    "wages": (("Average monthly wage","月平均賃金","月平均工资","월평균 임금"),
              ("Fictional monthly gross wage bill divided by the covered employee count.",
               "架空の対象従業員の月間総賃金を対象従業員数で除した額。",
               "虚构的月度工资总额除以覆盖员工人数。","가상 월간 총임금을 대상 근로자 수로 나눈 금액.")),
    "period": (("Period","期間","期间","기간"),
               ("Reference calendar period.","参照暦期間。","参考日历期间。","기준 달력 기간.")),
    "geography": (("Geography","地域","地区","지역"),
                  ("Fictional geographic code.","架空の地域コード。","虚构的地理代码。","가상 지리 코드.")),
    "state": (("Observation status","観測状態","观测状态","관측 상태"),
              ("Observed or an explicit missing-value state.","観測値または明示的な欠測状態。",
               "观测值或明确的缺失状态。","관측값 또는 명시적인 결측 상태.")),
}


def text(kind):
    labels, definitions = TEXT[kind]
    localized = {}
    for lang,label,definition in zip(LANGS,labels,definitions):
        localized[lang] = dict(label=label,definition=definition,
            provenance=dict(method="synthetic",author="NihonMetrics fictional fixture",
                            created_at="2020-02-01",source_definition_sha256=s.digest(definitions[1])),
            state="draft",flags=["synthetic draft; no human review"],review=None)
    return dict(definition_ja=definitions[1],localized=localized)


def entry(dataset, version, scope, coverage, kind, parent=None):
    domain = dataset.split(".")[1]
    units = {"population":"person","transactions":"transaction","wages":"JPY/person"}
    unit = units[kind]
    measure = dict(kind="mean" if kind=="wages" else "count",unit=unit,
        population_id={"population":"mock.population.residents","transactions":"mock.economy.retailtransactions",
                       "wages":"mock.economy.employees"}[kind],
        population_definition_ja={"population":"架空地域の居住者。","transactions":"架空店舗の小売取引。",
                                  "wages":"架空事業所の対象従業員。"}[kind],
        denominator=None if kind!="wages" else dict(population_id="mock.economy.employees",
                      definition_ja="月間総賃金の対象従業員数。",unit="person"),
        basis=None, methodology_id="mock.method."+kind,
        methodology_ja={"population":"年末時点の人数を計数。","transactions":"月内の取引を計数。",
                        "wages":"対象従業員一人当たりの月間総賃金。"}[kind])
    roles = ("period","geography","value","state")
    fields = []
    for name,dtype,field_unit,concept,ja_label in zip(
        roles,("string","string","decimal" if kind=="wages" else "integer","string"),
        ("period","code",unit,"code"),("period","geography",kind,"state"),("期間","地域","件数","観測状態")):
        fields.append(dict(id=dataset+"."+name,name=name,role=name,datatype=dtype,unit=field_unit,
                           source_columns=[dict(source_id="archive",original_field=name,
                                                label_ja="月平均賃金" if name=="value" and kind=="wages" else ja_label)],
                           **text(concept)))
    return dict(dataset_id=dataset,domain=domain,classification="synthetic",semantic_version=version,
        previous_sha256=s.digest(parent) if parent else None,
        revision_note="Initial invented definition" if not parent else "New fictional source revision; same meaning",
        **text(kind),
        sources=[dict(id="archive",table_label_ja="架空統計表（実データではない）",
                      **{k:scope[k] for k in ("publisher","table_id","source_url","revision","released","retrieved","snapshot_sha256")},
                      rights_scope_sha256=s.digest(scope))],
        geography=dict(system="mock.geo",version="1",level="other",codes=["MOCK"]),
        time=dict(calendar="gregorian",grain=coverage["grain"],frequency=coverage["grain"],
                  period_basis="point" if kind=="population" else "interval"),
        coverage=dict(earliest=coverage["earliest"],latest=coverage["latest"],
                      gaps=[dict(period=p,geography="MOCK",reason=r) for p,r in sorted(coverage["gaps"].items())],breaks=[]),
        row_grain=[dataset+".period",dataset+".geography"],
        missingness=dict(zero_is_missing=False,states=s.STATES.copy()),fields=fields,
        indicators=[dict(id=dataset+(".mean" if kind=="wages" else ".count"),
                         value_field=dataset+".value",state_field=dataset+".state",measure=measure,**text(kind))])


WAGE_ROWS = [
    dict(period="2001-01",geography="MOCK",value="250000.00",state="observed"),
    dict(period="2001-02",geography="MOCK",value="0.00",state="observed"),
    dict(period="2001-03",geography="MOCK",value=None,state="unknown"),
    dict(period="2001-04",geography="MOCK",value=None,state="suppressed"),
]


def build_reference():
    registry, manifests, blobs, reviews = build()
    semantic = dict(schema_version=s.VERSION,binding_profile=s.BINDING_PROFILE,entries=[],bindings=[])
    prior = {}
    for record in registry["releases"]:
        dataset, version = record["dataset_id"],record["version"]
        manifest = manifests[(dataset,version)]
        item = entry(dataset,version,manifest["rights"]["sources"]["archive"],manifest["coverage"],
                     "population" if "demographics" in dataset else "transactions",prior.get(dataset))
        prior[dataset] = item
        semantic["entries"].append(item)
        semantic["bindings"].append(dict(dataset_id=dataset,data_version=version,
             manifest_sha256=record["manifest_sha256"],semantic_version=version,semantic_sha256=s.digest(item)))
    # A more complex mean with denominator is a semantic-only test candidate.
    scope = deepcopy(manifests[("mock.economy.counts","1")]["rights"]["sources"]["archive"])
    scope.update(table_id="mock.economy.wages",source_url="https://source.example.invalid/wages",
                 revision="mock-wages-1",snapshot_sha256=f.digest(f.json_bytes(WAGE_ROWS)))
    coverage = dict(grain="monthly",earliest="2001-01",latest="2001-04",gaps={})
    scope.update(coverage=f.json_bytes(coverage).decode().strip(),gaps="{}",
                 citation="Fictional wage fixture, no actual source approval")
    semantic["entries"].append(entry("mock.economy.wages","1",scope,coverage,"wages"))
    return semantic, registry, blobs, reviews


def verify_reference():
    candidate, registry, blobs, reviews = build_reference()
    pinned = s.load_json(ROOT/"registry-v2.json")
    if candidate != pinned:
        raise ValueError("Semantic reference differs from committed pins")
    entries,_ = s.validate_registry(pinned)
    s.validate_observations(entries[("mock.economy.wages","1")],WAGE_ROWS)
    with patch("nihonmetrics.rights.REVIEWS",reviews):
        verified = [f.resolve_semantic(registry,pinned,r["dataset_id"],r["version"],blobs.__getitem__)
                    for r in registry["releases"]]
    return pinned, verified


if __name__ == "__main__":
    registry, verified = verify_reference()
    print("Verified",len(registry["entries"]),"synthetic semantic versions and",
          len(verified),"immutable release bindings; no official data or human verification.")
