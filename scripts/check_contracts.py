"""Use the installed FND-01 validator without vendoring it or installing deps."""

import argparse
import copy
import json
from pathlib import Path
import sys

from study import ROOT, encode, sha


def check(contracts_repo):
    sys.path.insert(0, str(contracts_repo.resolve()/"src"))
    from research_contracts import validate, validate_bundle
    from jsonschema import Draft202012Validator
    count = 0
    for path in sorted((ROOT/"results/contracts").glob("*.json")):
        if path.name == "bundle.json":
            continue
        doc = json.loads(path.read_text())
        kind = "artifact" if path.name.endswith(".artifact.json") else "result" if path.name.endswith(".result.json") else path.stem
        errors = validate(doc, kind, root=ROOT)
        if errors:
            raise ValueError(f"{path.name}: {errors}")
        count += 1
    bundle = json.loads((ROOT/"results/contracts/bundle.json").read_text())
    errors = validate_bundle(bundle, root=ROOT)
    if errors:
        raise ValueError(errors)
    tampered = copy.deepcopy(bundle)
    tampered["result"]["arm_id"] = "unknown-arm"
    assert validate_bundle(tampered, root=ROOT), "must reject wrong arm"
    doc = json.loads((ROOT/"results/contracts/ledger.artifact.json").read_text())
    doc["payload_sha256"] = "0"*64
    assert validate(doc, "artifact", root=ROOT), "must reject tampered digest"
    doc["payload_path"] = "../escape.json"
    assert validate(doc, "artifact", root=ROOT), "must reject escaped locator"
    schemas = {}
    for p in sorted((ROOT/"schemas").glob("*.json")):
        schema = json.loads(p.read_text())
        Draft202012Validator.check_schema(schema)
        schemas[p.stem] = Draft202012Validator(schema)
    for name in ("process", "heating", "cooling"):
        e = json.loads((ROOT/f"results/{name}-envelope.json").read_text())
        schemas["thermal-envelope.schema"].validate(e)
        schemas["thermal-input.schema"].validate(e["model"])
    result = {"fnd01_envelopes": count, "linked_bundle": "PASS", "tamper_rejections": 3,
              "domain_schemas": len(schemas), "contracts_source_hashes": {str(p.relative_to(contracts_repo)): sha(p) for p in sorted((contracts_repo/"src/research_contracts").rglob("*.py"))},
              "dependency_use": "Existing read-only JSON Schema dependencies; no install or environment mutation"}
    p = ROOT/"docs/results/2026/11-04/contracts.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(encode(result))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--contracts-repo", type=Path, required=True)
    args = p.parse_args()
    check(args.contracts_repo)
