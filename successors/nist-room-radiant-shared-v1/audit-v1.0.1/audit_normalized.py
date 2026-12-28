"""Replay the original audit with its expected ordered room representation."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
FILES = ("README.md", "protocol.json", "audit_normalized.py", "tests/test_normalized.py")
sys.path.insert(0, str(HERE.parent))
from audit_shared import audit
from run_shared import bind, digest, encode, frozen, need, read
sys.path.pop(0)


def normalize(result):
    rooms = result["room_order"]
    need(isinstance(rooms, list) and all(isinstance(room, str) for room in rooms), "ordered room labels in the JSON record")
    return result | {"room_order": tuple(rooms)}


def manifest(plan):
    return {"audit": plan["audit"], "before_first_corrected_audit": True,
            "files_sha256": {name: digest(HERE / name) for name in FILES}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--audit-freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    parent_plan = read(HERE.parent / "protocol.json")
    parent_pin = plan["study_freeze_sha256"]
    frozen(parent_plan, parent_pin)
    original = HERE.parent / "results"
    failure = original / "first-audit-attempt.json"
    need(digest(failure) == plan["first_audit_attempt_sha256"] and read(failure)["status"] == "FAIL",
         "same preserved first audit failure")
    need(read(original / "first-attempt.json") == {"exclusive": True, "freeze_sha256": parent_pin}, "pinned exclusive attempt")

    def save(path, record):
        data = encode(record)
        if args.action == "replay":
            need(path.read_bytes() == data, f"byte-identical {path.name}")
        else:
            with path.open("xb") as handle:
                handle.write(data)

    freeze = HERE / "freeze.json"
    if args.action == "freeze":
        save(freeze, manifest(plan))
        print(digest(freeze))
        return
    pin = args.audit_freeze_sha256
    need(pin == digest(freeze) and read(freeze) == manifest(plan), "external pin and unchanged audit reader")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()
    save(out / "first-attempt.json", {"exclusive": True, "audit_freeze_sha256": pin})
    result = original / "study.json"
    counts = audit(parent_plan, bind(parent_plan), parent_pin, normalize(read(result)))
    found = digest(result)
    need(found == plan["study_sha256"], "same original scientific capture")
    report = {"status": "PASS", "audit": plan["audit"], "audit_freeze_sha256": pin,
              "study_sha256": found, "first_audit_attempt_sha256": digest(failure), **counts}
    save(out / "audit.json", report)
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
