"""Versioned private population metric availability pack, not a release builder."""
import argparse
from copy import deepcopy
from dataclasses import dataclass
import re
import sys

from . import (censusbase2025_publication as census, federation as f,
               historical_publication as history, metrics, precensus1872_publication as precensus,
               publication as annual, rights, semantic as s)

VERSION = "1.0.0"
CONTRACT = "population-metric-availability-1.0.0"
LANGUAGES = ("en", "ja", "zh", "ko")


@dataclass(frozen=True)
class Edition:
    dataset: str
    registry_sha: str
    manifest_sha: str
    semantic_sha: str
    verifier: object


# Explicit immutable bindings, not discovery or a cross-edition series.
EDITIONS = {
    "population-totals-v1": Edition("demographics.estimates.total",
        "4c49c8855c4f35fdde122e7fdcc76360a5e5362d9aa47e0ba7a40881dba2ed3f",
        "89a4ba80bd3db5cbb3780109971a1a16b2de1e7f3fcd5317390d5b62b79646a4",
        "3cf9146e88c3b0dec66ad3de7462ecf7056b9b37595ee8dac7b43c9915ce0c5e", annual),
    "population-history-ja-corrected-v1": Edition("demographics.estimates.historical.jacorrected",
        "603c392d35fd9800e4df6d12821cc4bd6f355de31b1cff1280d656fef6b4fbd4",
        "e4574a805903e5a25989a135787528cf68d3a0c5abd1b3ff7cf246cd02d888fc",
        "9843a15aaf7a81d12e3a74cbf82f50812692566125239a0a3c2b00d9ce788456", history),
    "population-censusbase-2025-v1": Edition("demographics.estimates.censusbase2025",
        "f12d1e912d5574bb55fe157089e0209ee636f2045747f0921df761285ab6c46b",
        "09fbcc2b910d956f4b6a86561017453dbdb510aad2ab9f401a8308181e1ac055",
        "23ac96e5919429fb5daaa3f750b996c8c0bcc0df8263383b03df7fb57839eb14", census),
    "population-precensus-1872-v1": Edition("demographics.estimates.precensus1872",
        "8085dec9c895d4a8e101cc07fb8090ca5723a56ee19ddcfa44a2a401a4d128cb",
        "4e3eedbe572e79a36562380f56df69922ef11034a5e09a2a2f75fe0ae5fe6d30",
        "86dd6bbef53397ca040ec2d77a16c3c79a25c6abc9241a4ac1ae6671a949720a", precensus),
}

# Four-language draft metadata; formula strings are documentation, never evaluated.
# Label and definition pairs in EN/JA/ZH/KO; no new translation review is claimed.
_SPECS = (
    ("observed", "literal", "person", None, "source observation; no arithmetic",
     ("Observed population", "Exact admitted observation at the selected reference period, in its original population scope.",
      "観測人口", "選択した基準時点の収録済み人口値。原資料の対象人口の範囲を保持する。",
      "观测人口", "所选基准时点已获准使用的人口值，保留原始人口范围。",
      "관측 인구", "선택한 기준 시점의 승인된 인구 값으로 원자료의 인구 범위를 유지한다.")),
    ("coverage_count", "metadata", "observation_count", None, "count admitted rows in this edition only",
     ("Recorded observations", "Count of admitted rows in one edition; not a population measure or claim of uninterrupted coverage.",
      "収録観測数", "一つの版に収録された観測行数。人口指標でも連続した収録期間の主張でもない。",
      "收录观测数", "单一版本中已获准的记录行数，不是人口指标，也不表示连续覆盖。",
      "수록 관측 수", "한 판본에 승인된 관측 행 수이며 인구 지표나 연속 기간을 뜻하지 않는다.")),
    ("annual_change", "temporal", "person", "difference", "x(t) − x(t−1)",
     ("Annual signed change", "Difference in persons between explicitly comparable consecutive annual reference periods.",
      "年間人口増減", "比較が明示的に認められた連続する年次基準時点の人口差。",
      "年度人口增减", "明确允许比较的连续年度基准时点之间的人口差值。",
      "연간 인구 증감", "비교가 명시적으로 허용된 연속 연간 기준 시점의 인구 차이.")),
    ("annual_growth", "temporal", "percent", "yoy_growth", "100 × (x(t) − x(t−1)) / x(t−1)",
     ("Annual growth", "Signed percentage change from a strictly positive comparable preceding annual value.",
      "年間人口増減率", "比較可能で正の前年値を分母とした人口増減率。",
      "年度增长率", "以可比且为正的上年值为分母的人口增减百分率。",
      "연간 인구 증가율", "비교 가능한 양의 전년 값을 분모로 한 인구 증감률.")),
    ("baseline_change", "temporal", "person", None, "x(t) − x(b); explicit baseline b",
     ("Change from baseline", "Signed difference from an explicitly chosen comparable earlier baseline.",
      "基準年からの人口増減", "明示的に選んだ比較可能な基準年からの人口差。",
      "基准年人口变化", "相对于明确选定且可比的较早基准年的人口差值。",
      "기준연도 대비 인구 증감", "명시적으로 선택한 비교 가능한 이전 기준연도와의 인구 차이.")),
    ("population_index", "temporal", "index", "rebase", "100 × x(t) / x(b)",
     ("Population index", "Index relative to an explicitly chosen positive comparable baseline.",
      "人口指数", "明示的に選択した正の比較可能な基準人口を100とする指数。",
      "人口指数", "以明确选定、可比且为正的基准人口为100的指数。",
      "인구 지수", "명시적으로 선택한 비교 가능한 양의 기준 인구를 100으로 하는 지수.")),
    ("peak", "temporal", "person", None, "max x(t); explicit comparable complete interval",
     ("Peak within coverage", "Maximum observed population within an explicitly comparable interval, not an all-time maximum.",
      "収録範囲内の最大人口", "明示的に比較可能な区間内の最大観測人口。全歴史の最大値ではない。",
      "覆盖区间内峰值", "明确可比区间内的最大观测人口，并非历史最高值。",
      "수록 구간 내 최대 인구", "명시적으로 비교 가능한 구간의 최대 관측 인구이며 역대 최대치가 아니다.")),
    ("rolling_mean", "temporal", "person", "rolling_average", "sum(x(i))/w; complete trailing window",
     ("Trailing mean", "Arithmetic mean of an explicitly comparable complete trailing annual window.",
      "移動平均人口", "比較可能で欠測のない直近年次区間の算術平均。",
      "滚动平均人口", "明确可比且无缺失的最近年度窗口内的算术平均人口。",
      "이동평균 인구", "비교 가능하며 결측이 없는 최근 연간 구간의 산술평균.")),
    ("annualized_growth", "temporal", "percent", None, "100 × ((x(t)/x(b))^(1/n) − 1); n>0",
     ("Annualized growth", "Compound annual rate over an explicitly comparable complete interval with positive endpoints.",
      "年平均人口増減率", "両端が正で比較可能な欠測のない区間の複利年平均増減率。",
      "年化增长率", "端点均为正且明确可比的完整区间的复合年增长率。",
      "연평균 인구 증가율", "양 끝값이 양수인 명시적으로 비교 가능한 완전한 구간의 복리 연간 증가율.")),
    ("revision_change", "revision", "person", None, "x(revised,t) − x(previous,t)",
     ("Revision difference", "Difference between explicitly matched revision vintages of the same observation.",
      "改定差", "同一観測値の明示的に対応付けた改定版間の差。",
      "修订差值", "同一观测值在明确匹配的修订版本之间的差值。",
      "개정 차이", "동일 관측값의 명시적으로 대응된 개정 판본 간 차이.")),
    ("age65_share", "age", "percent", "share", "100 × population(65+) / population(all ages)",
     ("Age 65+ share", "Share aged 65 or older in an aligned positive all-age population, with age-unknown treatment defined.",
      "65歳以上人口割合", "年齢不詳の扱いを定義し、条件をそろえた正の総人口に占める65歳以上人口の割合。",
      "65岁及以上人口占比", "明确年龄不详处理方式后，65岁及以上人口占同范围正总人口的比例。",
      "65세 이상 인구 비율", "연령 미상 처리 방식이 정의된 동일 범위의 양의 전체 인구 중 65세 이상 비율.")),
    ("age15_64_share", "age", "percent", "share", "100 × population(15–64) / population(all ages)",
     ("Age 15–64 share", "Share aged 15 to 64 in an aligned positive all-age population, with age-unknown treatment defined.",
      "15～64歳人口割合", "年齢不詳の扱いを定義し、条件をそろえた正の総人口に占める15～64歳人口の割合。",
      "15至64岁人口占比", "明确年龄不详处理方式后，15至64岁人口占同范围正总人口的比例。",
      "15~64세 인구 비율", "연령 미상 처리 방식이 정의된 동일 범위의 양의 전체 인구 중 15~64세 비율.")),
    ("old_age_dependency", "age", "per_100_persons", "ratio", "100 × population(65+) / population(15–64)",
     ("Old-age dependency ratio", "Number aged 65+ per 100 persons aged 15–64, with aligned definitions and a positive denominator.",
      "老年人口指数", "定義をそろえた15～64歳人口（正の値）100人当たりの65歳以上人口。",
      "老年抚养比", "定义一致且15至64岁人口为正时，每百名15至64岁人口对应的65岁及以上人口。",
      "노년부양비", "정의가 일치하고 15~64세 인구가 양수일 때 해당 인구 100명당 65세 이상 인구.")),
    ("median_age", "age", "year", None, "official median or separately reviewed distribution method",
     ("Median age", "Official median age or a separately reviewed calculation from sufficient age distribution.",
      "年齢中央値", "公式の年齢中央値、または十分な年齢分布に基づく別途審査済みの算出値。",
      "年龄中位数", "官方年龄中位数，或依据充分年龄分布并经单独审核计算的值。",
      "중위연령", "공식 중위연령 또는 충분한 연령 분포를 바탕으로 별도 검토한 계산값.")),
)

_PREREQUISITES = {
    "literal": ["exact_admitted_reference_period", "observed_state"],
    "metadata": ["exact_admitted_row_inventory"],
    "temporal": ["same_definition_scope_unit_grain_geography_vintage", "explicit_comparison_evidence",
                 "complete_contiguous_interval", "valid_positive_divisor_where_applicable", "reviewed_precision",
                 "real_metric_profile", "metric_quality_and_language_review"],
    "revision": ["exact_same_observation_identity", "reviewed_revision_alignment", "explicit_cross_vintage_evidence",
                 "real_metric_profile", "metric_quality_and_language_review"],
    "age": ["admitted_age_breakdown", "age_unknown_treatment", "same_population_scope_geography_date_vintage",
            "positive_denominator_where_applicable", "explicit_semantic_relationship_and_join_evidence",
            "real_metric_profile", "metric_quality_and_language_review"],
}


def catalog():
    """Portable draft availability metadata, not an executable #21 registry."""
    items = []
    for name, kind, unit, operator, formula, strings in _SPECS:
        item = dict(id="population." + name, version=VERSION, kind=kind, unit=unit,
                    formula_description=formula, engine_operator=operator,
                    prerequisites=list(_PREREQUISITES[kind]),
                    localized={lang: dict(label=strings[2*i], definition=strings[2*i+1],
                                          review_state="draft", provenance="assistant-authored draft",
                                          human_review=None) for i,lang in enumerate(LANGUAGES)})
        # E.g. dependency needs a ×100 extension; a formula hint is never an execution grant.
        item["engine_compatibility"] = ("not_required" if kind in {"literal","metadata"} else
                                         "synthetic_arithmetic_only" if operator else "not_implemented")
        items.append(item)
    return dict(contract=CONTRACT, version=VERSION, engine_contract=metrics.VERSION,
                classification="draft_metric_catalog", publication=False,
                metrics=items)


def _select(rows, coverage, period):
    """Only called on production-verified rows by inspect_edition."""
    target = coverage["latest"] if period is None else period
    annual.require(type(target) is str and re.fullmatch(r"[0-9]{4}", target) is not None,
                   "Select an exact four-digit period")
    annual.require(len({r["period_id"] for r in rows}) == len(rows),
                   "Unexpected duplicate edition periods")
    matching = [r for r in rows if r["period_id"] == target]
    if not matching:
        return target, None, "PERIOD_NOT_ADMITTED"
    row = matching[0]
    if row["state"] != "observed":
        return target, None, "OBSERVATION_NOT_PRESENT"
    annual.require(type(row["value"]) is int and row["value"] >= 0 and
                   type(row["precision_persons"]) is int and row["precision_persons"] > 0 and
                   row["unit"] == "person", "Invalid literal observation")
    return target, deepcopy(row), None


def _availability(items, rows, coverage, period, policy, tag):
    target, row, missing = _select(rows, coverage, period)
    results = []
    for item in items:
        kind = item["kind"]
        value = None
        reasons = []
        if kind == "literal":
            value = row["value"] if row is not None else None
            reasons = [missing] if missing else []
        elif kind == "metadata":
            value = len(rows)
        elif kind == "temporal":
            reasons = ["REAL_METRIC_PROFILE_NOT_ADMITTED", "METRIC_REVIEW_NOT_RECORDED"]
            if policy is None:
                reasons.append("NO_EXPLICIT_COMPARISON_POLICY")
            elif (policy.get("automatic_comparisons") is not True or
                  policy.get("display_points_only") is True):
                reasons.append("RELEASE_COMPARISON_DENIED")
            if len(rows) < 2:
                reasons.append("INSUFFICIENT_OBSERVATIONS")
            if coverage["breaks"]:
                reasons.append("METHODOLOGY_BOUNDARIES_PRESENT")
            if coverage["gaps"]:
                reasons.append("COVERAGE_GAPS_PRESENT")
            if tag == "population-censusbase-2025-v1":
                reasons.append("NEW_CENSUS_BASE")
        elif kind == "revision":
            reasons = ["REAL_METRIC_PROFILE_NOT_ADMITTED", "NO_APPROVED_REVISION_ALIGNMENT",
                       "METRIC_REVIEW_NOT_RECORDED"]
        elif kind == "age":
            reasons = ["AGE_DETAIL_NOT_ADMITTED", "NO_APPROVED_SEMANTIC_RELATIONSHIP_OR_JOIN",
                       "REAL_METRIC_PROFILE_NOT_ADMITTED", "METRIC_REVIEW_NOT_RECORDED"]
        else:
            raise ValueError("Unknown catalog kind")
        if missing and kind not in {"literal","metadata"}:
            reasons.append(missing)
        results.append(dict(metric_id=item["id"], metric_version=item["version"],
                            definition_sha256=s.digest(item), kind=kind, unit=item["unit"],
                            status="unavailable" if reasons else "available_private",
                            value=value, reasons=reasons))
    return target, row, results


def inspect_edition(tag, bundle, *, period=None):
    """Validate the unchanged production bundle before exposing even one literal row.

    No caller-supplied registries, reviewers, calculation requests or policy overrides.
    The bundle contains registry.json and the four exact public release files.
    """
    annual.require(tag in EDITIONS, "Unregistered population edition")
    binding = EDITIONS[tag]
    record, read = history.local_reader(bundle)
    base = "https://github.com/nihonmetrics/demographics/releases/download/" + tag + "/"
    annual.require(f.digest(f.json_bytes(record)) == binding.registry_sha and
                   record["base_uri"] == base and record["dataset_id"] == binding.dataset and
                   record["version"] == "1" and record["manifest_sha256"] == binding.manifest_sha,
                   "Population registry pin mismatch")
    # Cache the exact verified manifest, never read a second changed copy.
    cache = {}
    def reader(uri):
        if uri not in cache:
            cache[uri] = read(uri)
        return cache[uri]
    verified = binding.verifier.validate(record, binding.dataset, "1", reader)
    manifest = annual.canonical(cache[base+"manifest.json"])
    entry = manifest["semantic"]
    annual.require(verified.publication is True and verified.dataset_id == binding.dataset and
                   verified.version == "1" and verified.manifest_sha256 == binding.manifest_sha and
                   manifest["semantic_sha256"] == binding.semantic_sha and s.digest(entry) == binding.semantic_sha,
                   "Population admission or semantic pin mismatch")
    policy = manifest.get("comparison_policy")
    coverage = deepcopy(entry["coverage"])
    draft = catalog()
    target, row, availability = _availability(draft["metrics"], verified.facts, coverage, period, policy, tag)
    source = None
    if row is not None:
        scope = rights.REVIEWS[(binding.dataset,"1")][row["source_id"]]["scope"]
        source = {k: deepcopy(scope[k]) for k in ("citation","publisher","source_url","table_id",
                  "released","revision","license","terms_url","terms_revision","terms_sha256",
                  "snapshot_sha256","transformation","api_credit")}
    return dict(contract=CONTRACT, version=VERSION, classification="private_availability_plan",
                publication=False, origin="nihonmetrics_inspection", edition=tag,
                registry_sha256=binding.registry_sha, manifest_sha256=binding.manifest_sha,
                semantic_sha256=binding.semantic_sha, manifest_url=base+"manifest.json",
                dataset_id=binding.dataset, data_version="1",
                catalog_sha256=f.digest(f.json_bytes(draft)), coverage=coverage,
                comparison_policy=deepcopy(policy), cross_edition_comparison=False,
                selected_period=target, selected_observation=row, source_attribution=source,
                source_semantics=dict(definition_ja=entry["definition_ja"], geography=entry["geography"],
                                      time=entry["time"], row_grain=entry["row_grain"]),
                edition_boundaries=deepcopy(manifest.get("boundaries", [])),
                scope_partitions=deepcopy(manifest.get("scope_partitions", [])),
                revision_notice=deepcopy(manifest.get("revision_notice")),
                artifacts=[dict(url=url,sha256=sha) for url,sha in verified.artifacts],
                upstream_review_pins=dict(rights=manifest["rights_review_sha256"],
                    staging=manifest["staging_plan_review_sha256"], quality=s.digest(verified.quality_review),
                    display=manifest["display_targets"]),
                availability=availability)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("catalog", help="emit draft metadata without numerical data")
    cmd = commands.add_parser("inspect", help="private local inspection of one reviewed edition")
    cmd.add_argument("edition", choices=sorted(EDITIONS))
    cmd.add_argument("bundle")
    cmd.add_argument("--period")
    args = parser.parse_args()
    try:
        result = catalog() if args.action == "catalog" else inspect_edition(args.edition, args.bundle, period=args.period)
        sys.stdout.buffer.write(f.json_bytes(result))
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(1, f"Population inspection denied: {error}\n")


if __name__ == "__main__":
    main()
