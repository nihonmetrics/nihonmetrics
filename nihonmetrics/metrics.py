"""Synthetic-bound derived metric contract 1.0.0; no official or public output."""
import argparse
from fractions import Fraction
from pathlib import Path
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker

from . import comparability as c, federation as f, rights, semantic as s
from .rights import fields, require

VERSION = "1.0.0"
SCHEMA = s.load_json(Path(__file__).resolve().parents[1]/"schema/derived-metric-registry-v1.schema.json")
TWO_INPUT = {"ratio", "share", "per_capita"}
MAX_WINDOW = 600  # bounded replay; never silently trim a longer interval
POLICY = dict(missing="reject",gap="reject",edge="reject",zero_denominator="reject",
              negative_denominator="reject",alignment="exact",revision="pinned",
              aggregation="none_except_declared_rolling_average",comparability="exact_pair_review")
COORDINATE = c.GEO+c.TIME+("dimensions_json",)
PIN_FIELDS = set(c.PINS)-{"observation_id","vintage_id"}


def check_schema(value, kind=None):
    schema = SCHEMA if kind is None else {"$defs":SCHEMA["$defs"],"$ref":"#/$defs/"+kind}
    errors = sorted(Draft202012Validator(schema,format_checker=FormatChecker()).iter_errors(value),
                    key=lambda e:str(list(e.absolute_path)))
    require(not errors,"Metric "+(kind or "registry")+" schema mismatch: "+
            (errors[0].message if errors else ""))


def validate_registry(registry, previous=None):
    """Validate append-only definitions. No source, rights or calculation approval."""
    check_schema(registry)
    entries={}
    for metric in registry["metrics"]:
        key=(metric["metric_id"],metric["version"])
        require(key not in entries,"Duplicate metric version")
        if key[1]=="1":
            require(metric["previous_sha256"] is None,"Initial metric has predecessor")
        else:
            parent=entries.get((key[0],str(int(key[1])-1)))
            require(parent and metric["previous_sha256"]==s.digest(parent),"Missing or changed metric predecessor")
        s.validate_localized(metric,metric["metric_id"],metric["definition_ja"],metric["localized"])
        require(metric["policy"]==POLICY,"Unsupported metric policy")
        formula=metric["formula"]
        op=formula["operator"]
        roles={"primary","denominator"} if op in TWO_INPUT else {"primary"}
        require(metric["inputs"].keys()==roles,"Incorrect formula input roles")
        require((formula["window"] is not None)==(op=="rolling_average") and
                (formula["baseline_period"] is not None)==(op=="rebase"),"Unexpected or missing formula parameters")
        relation={"ratio":"same_unit","share":"part_of_whole","per_capita":"population"}.get(op,"none")
        require(formula["denominator_relationship"]==relation and
                (formula["relationship_note"] is not None)==(op in TWO_INPUT),"Missing or unsupported denominator relationship")
        primary=metric["inputs"]["primary"]
        for inp in metric["inputs"].values():
            pin=inp["anchor"]
            require(pin["dataset_id"].startswith("mock.") and pin["indicator_id"].startswith(pin["dataset_id"]+".")
                    and pin["semantic_schema_version"]==s.VERSION,
                    "Only immutable synthetic bound input supported")
            require(inp["coordinate"]["calendar"]=="gregorian" and
                    inp["coordinate"]["grain"] in {"annual","monthly"} and
                    inp["coordinate"]["frequency"]==inp["coordinate"]["grain"] and
                    inp["coordinate"]["dimensions_json"]=="{}",
                    "Unsupported metric geography, dimensions or grain profile")
            for url_key in ("source_url","terms_url"):
                url=inp["source_scope"][url_key]
                s.https(url)
                require(urlsplit(url).hostname.endswith(".example.invalid"),"Only fictional source and terms URLs supported")
            require(s.digest(inp["source_scope"])==pin["rights_scope_sha256"] and
                    all(inp["source_scope"][k]==pin[p] for k,p in
                        (("revision","source_revision"),("snapshot_sha256","snapshot_sha256"))),
                    "Metric attribution does not bind exact source rights scope")
        if op in TWO_INPUT:
            denom=metric["inputs"]["denominator"]
            require(primary["anchor"]["dataset_id"]!=denom["anchor"]["dataset_id"],
                    "Cross-series metrics require distinct bound datasets and exact #11 review")
            require(primary["coordinate"]==denom["coordinate"] and primary["unit"]==denom["unit"],
                    "Incompatible input unit, geography, dimensions or grain")
            if op=="per_capita":
                require(denom["unit"]=="person","Per-capita denominator must be person count")
        expected_unit={"yoy_growth":"percent","share":"percent","ratio":"dimensionless",
                       "per_capita":"dimensionless","rebase":"index"}.get(op,primary["unit"])
        require(metric["unit"]==expected_unit,"Incorrect output unit for formula")
        if op=="rebase":
            s.period_index(formula["baseline_period"],primary["coordinate"])
        entries[key]=metric
    if previous is not None:
        old=validate_registry(previous)
        require(all(entries.get(k)==v for k,v in old.items()),"Immutable metric history changed or removed")
    return entries


def coordinate(row):
    return {k:row[k] for k in COORDINATE}


def period_info(row):
    return {k:row[k] for k in c.PERIOD}


def make_input(rows, observation_id, scope):
    """Build a proposed pin from normalized rows and scope; never grants approval."""
    pin=c.endpoint(rows,observation_id)
    row=next(r for r in rows if r["observation_id"]==observation_id)
    return dict(anchor=pin,coordinate=coordinate(row),unit=row["unit"],source_scope=scope)


def value(row):
    require(row["state"]=="observed","Missing or non-observed metric operand")
    if row["datatype"]=="integer":
        require(type(row["integer_value"]) is int and row["decimal_value"] is None,"Invalid exact integer operand")
        return Fraction(row["integer_value"])
    # Bound v1 currently admits only integer counts. Keep exact numeric
    # arithmetic independent of decimal context for later supported profiles.
    literal=row["decimal_value"]
    require(row["datatype"]=="decimal" and row["integer_value"] is None and
            type(literal) is str and len(literal)<=128 and
            f.token(literal,r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?"),"Invalid exact decimal operand")
    return Fraction(literal)


def rounded(number, places):
    """Fixed-point decimal string, exact ties-to-even, no binary float or negative zero."""
    require(type(number) is Fraction and type(places) is int and 0<=places<=9,"Invalid rounding request")
    scale=10**places
    magnitude,remainder=divmod(abs(number.numerator)*scale,number.denominator)
    if 2*remainder>number.denominator or (2*remainder==number.denominator and magnitude%2):
        magnitude+=1
    whole,part=divmod(magnitude,scale)
    sign="-" if number<0 and magnitude else ""
    return sign+str(whole)+(f".{part:0{places}d}" if places else "")


def positive_denominator(number):
    require(number>0,"Zero or negative denominator")
    return number


def pair_request(left,right,operation):
    return dict(contract=c.VERSION,scope="synthetic_bound",operation=operation,alignment="exact",
                left=left,right=right)


def replay_input(spec,batch,semantic_registry,release_registry,reader):
    anchor,records=c.replay(spec["anchor"],batch,semantic_registry,release_registry,reader,"synthetic_bound")
    require(coordinate(anchor)==spec["coordinate"] and anchor["unit"]==spec["unit"],
            "Metric series coordinate or unit pin mismatch")
    scope=rights.REVIEWS[(anchor["dataset_id"],anchor["data_version"])][anchor["source_id"]]
    require(scope["scope"]==spec["source_scope"] and s.digest(scope["scope"])==anchor["rights_scope_sha256"],
            "Metric citation/rights evidence mismatch")
    # Never accept caller-prepared records as authoritative. The complete batch
    # has already replayed through #3/7/8/9. Select exactly one pinned series.
    series={}
    for row in records:
        if row["indicator_id"]!=anchor["indicator_id"] or coordinate(row)!=spec["coordinate"]:
            continue
        require(all(row[k]==anchor[k] for k in PIN_FIELDS) and row["unit"]==anchor["unit"] and
                row["measure_json"]==anchor["measure_json"] and row["denominator_json"]==anchor["denominator_json"],
                "Changed input series vintage, unit or definition")
        idx=s.period_index(row["period_id"],spec["coordinate"])
        require(idx not in series,"Ambiguous metric period")
        series[idx]=row
    return anchor,records,series,s.digest(scope)


def calculate(registry, request, semantic_registry, inputs, *, release_registry, reader):
    """Return one deterministic derived value, or raise without partial output.

    Registry, semantic/release registries, batch mappings and reader must be
    supplied from trusted immutable inputs. The request selects an exact
    definition and target only; caller approval flags or row values forbidden.
    """
    entries=validate_registry(registry)
    check_schema(request,"request")
    metric=entries.get((request["metric_id"],request["metric_version"]))
    require(metric and s.digest(metric)==request["metric_sha256"],"Unregistered or changed metric definition")
    fields(inputs,set(metric["inputs"]))
    require(release_registry is not None and callable(reader),"Immutable release registry and reader required")
    resolved={role:replay_input(spec,inputs[role],semantic_registry,release_registry,reader)
              for role,spec in metric["inputs"].items()}
    primary=metric["inputs"]["primary"]
    time=primary["coordinate"]
    idx=s.period_index(request["target_period"],time)
    formula=metric["formula"]
    op=formula["operator"]
    lineage=[]
    comparisons=[]

    def find(role,index):
        anchor,_,series,_=resolved[role]
        row=series.get(index)
        require(row is not None,"Metric period absent (edge, gap or unsupported period)")
        require(row["state"]=="observed","Missing or non-observed metric operand")
        require(c.reference_anchor(row)==c.reference_anchor(anchor),"Incompatible point reference convention")
        return row

    def selector(role,row):
        return {k:row[k] for k in c.PINS} | {
            "batch_sha256":metric["inputs"][role]["anchor"]["batch_sha256"]}

    def append(role,row,usage):
        lineage.append(dict(role=role,usage=usage,selector=selector(role,row),coordinate=coordinate(row),
            period=period_info(row),exact_value=str(row["integer_value"]) if row["datatype"]=="integer" else row["decimal_value"],
            unit=row["unit"],measure_json=row["measure_json"],denominator_json=row["denominator_json"],
            source_scope=metric["inputs"][role]["source_scope"],rights_review_sha256=resolved[role][3]))
        return value(row)

    def compare(left_role,left,right_role,right,operation):
        req=pair_request(selector(left_role,left),selector(right_role,right),operation)
        decision=c.evaluate(req,semantic_registry,inputs[left_role],inputs[right_role],
                            release_registry=release_registry,reader=reader)
        require(decision["left"]==left and decision["right"]==right and decision["publication"] is False and
                decision["request_sha256"]==s.digest(req),
                "Comparison replay changed during calculation")
        comparisons.append(dict(operation=operation,request_sha256=decision["request_sha256"],
            review_sha256=decision["review_sha256"],left_observation_id=left["observation_id"],
            right_observation_id=right["observation_id"]))

    target=find("primary",idx)
    require(target["period_id"]==request["target_period"],"Target period mismatch")
    if op in TWO_INPUT:
        other=find("denominator",idx)
        compare("primary",target,"denominator",other,"join")
        numerator=append("primary",target,"numerator")
        denominator=positive_denominator(append("denominator",other,"denominator"))
        if op=="share":
            require(0<=numerator<=denominator,"Share numerator outside declared part-of-whole bounds")
        if op=="per_capita":
            measure=f.parse(other["measure_json"])
            require(measure["kind"]=="count" and measure["unit"]=="person" and measure["denominator"] is None,
                    "Per-capita needs a person-count denominator")
        exact=numerator/denominator*(100 if op=="share" else 1)
    else:
        if op=="rebase":
            start=s.period_index(formula["baseline_period"],time)
        elif op=="rolling_average":
            start=idx-formula["window"]+1
        elif op=="yoy_growth":
            start=idx-(1 if time["grain"]=="annual" else 12)
        else:
            start=idx-1
        require(start<=idx,"Target precedes explicit baseline")
        series=resolved["primary"][2]
        require(idx-start+1<=MAX_WINDOW,"Metric interval exceeds bounded profile limit")
        require(idx-start+1<=len(series),"Metric period absent (edge, gap or unsupported period)")
        window=[find("primary",i) for i in range(start,idx+1)]
        if start!=idx:
            compare("primary",window[0],"primary",window[-1],"temporal")
        numbers=[]
        for n,row in enumerate(window):
            usage=("window" if op=="rolling_average" else "baseline_current" if start==idx else
                   "baseline" if n==0 else "current" if n==len(window)-1 else "continuity")
            numbers.append(append("primary",row,usage))
        base,current=numbers[0],numbers[-1]
        if op=="difference":
            exact=current-base
        elif op=="yoy_growth":
            exact=100*(current-base)/positive_denominator(base)
        elif op=="rolling_average":
            exact=sum(numbers,Fraction(0))/len(numbers)
        else:  # rebase; baseline itself is an observed, positive single row
            exact=100*current/positive_denominator(base)
    result=dict(contract=VERSION,classification="synthetic_derived",origin="nihonmetrics_calculated",
        publication=False,metric_id=metric["metric_id"],metric_version=metric["version"],
        metric_sha256=request["metric_sha256"],request_sha256=s.digest(request),
        target_period=period_info(target),coordinate=coordinate(target),formula=formula,unit=metric["unit"],
        state="observed",exact=dict(numerator=str(exact.numerator),denominator=str(exact.denominator)),
        rounded=dict(value=rounded(exact,metric["rounding"]["decimal_places"]),rounding=metric["rounding"]),
        lineage=lineage,comparisons=comparisons)
    check_schema(result,"result")
    return result


def local_bundle(root):
    """Trusted offline input bundle; no HTTP, executable code or review injection."""
    root=Path(root).resolve()
    sem=s.load_json(root/"semantic.json")
    registry=s.load_json(root/"release-registry.json")
    profiles=s.load_json(root/"profiles.json")
    require(type(profiles) is dict,"Invalid metric profiles")
    records=f.check_registry(registry)
    def reader(uri):
        found=[((dataset,version),record) for (dataset,version),record in records.items()
               if uri.startswith(record["base_uri"])]
        require(len(found)==1,"Unknown or ambiguous release asset URI")
        (dataset,version),record=found[0]
        path=uri[len(record["base_uri"]):]
        f.safe_path(path)
        directory=(root/"releases"/dataset/version).resolve()
        target=(directory/path).resolve()
        require(directory.is_relative_to(root) and target.is_relative_to(directory),"Metric asset path escapes bundle")
        return target.read_bytes()
    return sem,registry,{role:c.BatchInput(profile) for role,profile in profiles.items()},reader


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    actions=parser.add_subparsers(dest="action",required=True)
    actions.add_parser("validate").add_argument("registry",type=Path)
    compute=actions.add_parser("compute")
    compute.add_argument("registry",type=Path)
    compute.add_argument("request",type=Path)
    compute.add_argument("bundle",type=Path)
    args=parser.parse_args(argv)
    try:
        registry=s.load_json(args.registry)
        if args.action=="validate":
            entries=validate_registry(registry)
            print(f"Validated {len(entries)} synthetic derived metric definitions; no source admission or publication.")
        else:
            sem,release_registry,inputs,reader=local_bundle(args.bundle)
            answer=calculate(registry,s.load_json(args.request),sem,inputs,release_registry=release_registry,reader=reader)
            print(f.json_bytes(answer).decode(),end="")
    except (OSError,ValueError,TypeError,KeyError) as error:
        parser.error(str(error))


if __name__=="__main__":
    main()
