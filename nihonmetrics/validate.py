import argparse
import csv
from hashlib import sha256

from .rights import check_rights
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def check_schema(schema, obj, path="metadata"):
    types = {"object": dict, "array": list, "string": str, "boolean": bool, "integer": int, "number": (int,float)}
    if "type" in schema and not isinstance(obj, types[schema["type"]]):
        raise ValueError(f"{path}: expected {schema['type']}")
    if "enum" in schema and obj not in schema["enum"]:
        raise ValueError(f"{path}: invalid value")
    if isinstance(obj, dict):
        unknown = set(obj) - set(schema.get("properties", {}))
        if schema.get("additionalProperties") is False and unknown:
            raise ValueError(f"{path}: unexpected fields {unknown}")
        for field in schema.get("required", []):
            if field not in obj: raise ValueError(f"{path}: missing {field}")
        for field, item_schema in schema.get("properties", {}).items():
            if field in obj: check_schema(item_schema, obj[field], f"{path}.{field}")

def validate(root=ROOT):
    # A synthetic flag alone cannot vouch for arbitrary replacement inputs.
    for name, digest in (
        ("demo.csv", "fd76c8d05e2e3d7d38ea06ddc62434d57ca7eec1f38800f69535420cf5c0a712"),
        ("metadata.json", "e5f2769cdcb1222fbdf95612acbd2272d9badd9aa9ee057169e114ac81ec58f7"),
    ):
        if sha256((root / "fixtures" / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unreviewed synthetic fixture: {name}")
    schema=json.loads((root/"schema/indicator.schema.json").read_text(encoding="utf-8"))
    meta=json.loads((root/"fixtures/metadata.json").read_text(encoding="utf-8"))
    check_schema(schema,meta)
    if meta["synthetic"] is not True or meta["source"]["license_status"]!="synthetic-only": raise ValueError("Only synthetic data allowed in this scaffold")
    if meta["comparability"]["comparable_joins"]: raise ValueError("Unreviewed joins prohibited")
    rows=list(csv.DictReader((root/"fixtures/demo.csv").read_text(encoding="utf-8").splitlines()))
    keys=set()
    for row in rows:
        key=(row["indicator_id"],row["geography"],row["period"])
        if key in keys or row["synthetic"]!="true" or row["indicator_id"]!=meta["indicator_id"]: raise ValueError("Invalid fixture")
        keys.add(key)
        if int(row["value"])<0: raise ValueError("Count must be nonnegative")
    if not rows: raise ValueError("Empty fixture")
    return len(rows)


def unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return obj


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--rights", type=Path, help="check a release rights request")
    mode.add_argument("--semantic", type=Path, help="check a semantic registry (metadata only)")
    mode.add_argument("--source-candidates", type=Path, help="validate metadata-only population candidates")
    mode.add_argument("--observations", type=Path, nargs=3, metavar=("REGISTRY", "MAPPING", "RAW"),
                      help="validate a trusted synthetic staging batch and compressed round trips")
    mode.add_argument("--multisource", nargs=3, metavar=("BUNDLE", "DATASET", "VERSION"),
                      help="offline v2 exact-reviewed multi-source staging bundle (never publish)")
    args = parser.parse_args()
    try:
        if args.rights:
            check_rights(json.loads(args.rights.read_text(encoding="utf-8"),
                                    object_pairs_hook=unique_fields))
            print("Rights preflight passed. Publication remains disabled.")
        elif args.semantic:
            from . import semantic
            entries, bindings = semantic.validate_registry(semantic.load_json(args.semantic))
            print(f"Validated {len(entries)} semantic versions and {len(bindings)} binding records. "
                  "Metadata only; publication remains disabled.")
        elif args.source_candidates:
            from .source_candidates import validate_directory
            records = validate_directory(args.source_candidates)
            print(f"Validated {len(records)} population source candidates; no acquisition or publication approved.")
        elif args.multisource:
            from . import multisource
            root, dataset, version = args.multisource
            verified = multisource.validate_local_bundle(root,dataset,version)
            print(f"Validated {len(verified.rows)} staged observations; manifest "
                  f"{verified.manifest_sha256}. Publication disabled.")
        elif args.observations:
            from . import observations, semantic
            registry, mapping, raw = args.observations
            records = observations.normalize(semantic.load_json(registry), semantic.load_json(mapping), raw.read_bytes())
            for fmt in ("csv.gz", "parquet"):
                encoded = observations.encode(records, fmt)
                if observations.decode(encoded, fmt) != records or observations.encode(records, fmt) != encoded:
                    raise ValueError("Staging encoding mismatch")
            print(f"Validated {len(records)} synthetic staging observations and both compressed round trips. No publication.")
        else:
            print(f"Validated {validate()} synthetic rows and metadata. No official data verified.")
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
