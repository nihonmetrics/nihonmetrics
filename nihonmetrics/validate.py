import csv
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

if __name__=="__main__": print(f"Validated {validate()} synthetic rows and metadata; no official data verified.")
