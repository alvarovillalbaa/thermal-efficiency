"""Read-only, deterministic reassessment of retained data; outputs JSON to stdout."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT/"src"), str(HERE)]

from surrogate_v2 import evaluate_surrogate, fit_surrogate
from thermal_efficiency.surrogate import evaluate_surrogate as evaluate_v1


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assess():
    spec = json.loads((HERE/"protocol.json").read_text())
    original_protocol = json.loads((ROOT/spec["baseline_protocol"]).read_text())
    retained = json.loads((ROOT/spec["baseline_data"]).read_text())["surrogate"]
    protocol = {**original_protocol, "protocol_id": spec["protocol_id"],
                "correction_protocol_sha256": sha(HERE/"protocol.json")}
    model = fit_surrogate(retained["calibration_data"], protocol)
    held = retained["holdout_data"]
    result = evaluate_surrogate(model, held)
    challenges = {}
    for name in spec["challenge_cases"]:
        rows = deepcopy(held)
        if name == "unregistered_group":
            rows[0]["group"] = "unregistered"
        elif name == "missing_registered_group":
            rows = [r for r in rows if r["group"] != protocol["holdout_groups"][-1]]
        elif name == "reordered_intervals":
            rows[0], rows[1] = rows[1], rows[0]
        elif name == "duplicate_interval":
            rows.insert(0, deepcopy(rows[0]))
        elif name == "duration_mismatch":
            rows[0]["dt_h"] /= 2
        elif name == "state_discontinuity":
            rows[1]["temperature_c"] += 1
        elif name == "nonfinite_target":
            rows[0]["next_temperature_c"] = float("nan")
        else:
            raise ValueError("unknown registered challenge")
        try:
            evaluate_surrogate(model, rows)
        except ValueError as exc:
            challenges[name] = {"rejected": True, "reason": str(exc)}
        else:
            raise AssertionError(f"challenge accepted: {name}")
        try:
            evaluate_v1(retained["model"], rows)
        except ValueError:
            challenges[name]["legacy_rejected"] = True
        else:
            challenges[name]["legacy_rejected"] = False
    files = [HERE/"protocol.json", *sorted(HERE.glob("*.py")),
             *sorted((HERE/"tests").glob("*.py")),
             ROOT/spec["baseline_protocol"], ROOT/spec["baseline_data"],
             *sorted((ROOT/"src/thermal_efficiency").glob("*.py"))]
    return {"protocol_id": spec["protocol_id"], "stage": spec["stage"],
            "source_sha256": {str(p.relative_to(ROOT)): sha(p) for p in files},
            "original_assessment": retained["assessment"], "strict_assessment": result,
            "challenge_results": challenges, "calibration_rows": len(retained["calibration_data"]),
            "fresh_holdout": False, "empirical_validation": False,
            "control_authority": "none", "frozen_v1_modified": False}


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit("usage: assess.py [--check]")
    result = assess()
    if sys.argv[1:] == ["--check"]:
        expected = json.loads((HERE/"results/assessment.json").read_text())
        if result != expected:
            raise SystemExit("reassessment differs from recorded result")
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
