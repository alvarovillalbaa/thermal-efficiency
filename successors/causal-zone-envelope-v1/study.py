"""Exclusive, source-sealed six-case causal-zone study and exact replay.

Import and --self-test never load the registered matrix or execute the model.
The core owns mathematical certificates and causal finite rollout semantics;
this driver preserves every case and every scheduled rollout slot.
"""

import argparse
from collections import Counter
from copy import deepcopy
from decimal import Context, Decimal, DivisionByZero, InvalidOperation, Overflow, ROUND_HALF_EVEN, localcontext
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import types
import zlib


HERE = Path(__file__).resolve().parent
STUDY_ID = "EN04-causal-zone-envelope-v1"
SCHEMA = "en04-causal-zone-study/1.0.0"
MODEL_FILE = "causal_zone.py"
MANDATORY = ("card.json", "matrix.json", "protocol.json", "reference.md", "README.md",
             MODEL_FILE, "study.py", "independent_check.py", "tests/test_causal_zone.py")
PATHS = ("center", "cold_low", "warm_high", "alternating")
ARMS = ("capped", "uncapped")
CASE_IDS = tuple("heating-" + regime + "-" + uncertainty
                 for regime in ("mild", "cold", "warm") for uncertainty in ("nominal", "box"))
CASE_STATUSES = {"certified_bracket", "standby_feasible", "full_cap_infeasible",
                 "numerically_unresolved", "search_budget_exhausted"}
ROLLOUT_STATUSES = {"finite_supported", "finite_unresolved", "unavailable"}
MAX_DECODED_BYTES = 50 * 1024 * 1024
REFERENCE_ZLIB = "1.2.12"
RESULT_PATH = HERE / "results/study.json.gz"
LOADED_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
_DIFF_CONTEXT = Context(prec=110, rounding=ROUND_HALF_EVEN, Emin=-999999, Emax=999999,
                        capitals=1, clamp=0, flags=[], traps=[InvalidOperation, DivisionByZero, Overflow])
_NUMERIC_TEXT = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?\Z")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result


def strict_json(data):
    def constant(value):
        raise ValueError("nonfinite JSON constant: " + value)
    return json.loads(data, object_pairs_hook=_pairs, parse_constant=constant)


def serialize(value):
    """Fixed gzip metadata; unlike gzip.compress, OS header is runtime-stable."""
    data = canonical(value) + b"\n"
    require(len(data) <= MAX_DECODED_BYTES, "study JSON exceeds decoded byte budget")
    stream = io.BytesIO()
    with gzip.GzipFile(fileobj=stream, filename="", mode="wb", mtime=0, compresslevel=9) as output:
        output.write(data)
    return stream.getvalue()


def decode(data, maximum=MAX_DECODED_BYTES):
    require(len(data) <= MAX_DECODED_BYTES, "compressed input exceeds byte budget")
    with gzip.GzipFile(fileobj=io.BytesIO(data), mode="rb") as stream:
        raw = stream.read(maximum + 1)
    require(len(raw) <= maximum, "decoded input exceeds byte budget")
    return strict_json(raw)


def _file(relative, maximum=4 * 1024 * 1024):
    path = HERE / relative
    require(not path.is_symlink() and path.is_file(), "required regular stage file: " + relative)
    require(path.stat().st_size <= maximum, "stage input exceeds byte budget: " + relative)
    return path.read_bytes()


def verify_freeze(expected):
    require(isinstance(expected, str) and re.fullmatch(r"[0-9a-f]{64}", expected),
            "external raw freeze SHA256 required")
    raw = _file("freeze.json")
    require(sha(raw) == expected, "external freeze digest mismatch")
    freeze = strict_json(raw)
    require(freeze.get("study_id") == STUDY_ID, "unsupported frozen study")
    files = freeze.get("files")
    require(isinstance(files, dict) and set(files) == set(MANDATORY), "complete exact nine-file freeze required")
    verified = {}
    for name in MANDATORY:
        raw = _file(name)
        require(sha(raw) == files[name], "frozen source/input drift: " + name)
        verified[name] = raw
    require(sha(verified["study.py"]) == LOADED_SHA256, "loaded driver source drift")
    return files, verified


def _matrix_shape(card_raw, matrix, protocol):
    require(protocol.get("study_id") == matrix.get("study_id") == STUDY_ID, "study identity mismatch")
    require(protocol.get("scheduled_case_attempts") == 6 and protocol.get("steps") == 192
            and protocol.get("scheduled_rollout_slots") == 48, "registered denominator mismatch")
    require(protocol.get("realized_path_labels") == list(PATHS)
            and protocol.get("rollout_arms") == list(ARMS), "registered rollout identities differ")
    require(matrix.get("card_sha256") == sha(card_raw), "matrix/card raw binding mismatch")
    cases = matrix.get("cases")
    require(isinstance(cases, list) and [c.get("case_id") for c in cases] == list(CASE_IDS),
            "complete ordered six-case matrix required")
    for case in cases:
        require(case.get("case_id") == case.get("source_scenario_id", "") + "-" + case.get("uncertainty_id", ""),
                "case/source/uncertainty identity mismatch")
        forcing = case.get("forcing")
        require(isinstance(forcing, dict) and forcing.get("case_id") == case["case_id"]
                and isinstance(forcing.get("rows"), list) and len(forcing["rows"]) == 192,
                "complete matching 192-quarter forcing required")
    return cases


def _load_core(raw):
    # Execute the sealed bytes directly: no stale bytecode or sibling imports.
    name = "_en04_causal_zone_sealed_" + sha(raw)[:16]
    module = types.ModuleType(name)
    module.__file__ = str(HERE / MODEL_FILE)
    sys.modules[name] = module
    exec(compile(raw, module.__file__, "exec"), module.__dict__)
    return module


def _error(exc):
    return {"class": type(exc).__name__, "reason": str(exc)}


def _finite_gate(result, protocol):
    require(isinstance(result, dict) and result.get("status") in ROLLOUT_STATUSES,
            "unknown core rollout status")
    if result["status"] == "unavailable":
        return "unavailable"
    require(isinstance(result.get("trace"), list) and len(result["trace"]) <= 192,
            "bounded rollout trace required")
    if result["status"] == "finite_unresolved":
        return "finite_unresolved"
    require(len(result["trace"]) == 192, "supported finite rollout must retain every quarter")
    summary = result.get("summary")
    require(isinstance(summary, dict), "finite rollout summary required")
    with localcontext(_DIFF_CONTEXT):
        temperature = Decimal(protocol["finite_execution_temperature_support_c"])
        energy = Decimal(protocol["finite_execution_energy_balance_support_kwh"])
        for name, limit in (("max_temperature_residual_c", temperature),
                            ("max_checkpoint_error_c", temperature),
                            ("max_energy_balance_residual_kwh", energy)):
            value = Decimal(summary[name])
            require(value.is_finite() and value >= 0, "finite nonnegative rollout residual required")
            if value > limit:
                return "finite_unresolved"
    return "finite_supported" if summary.get("continuous_comfort_supported") is True else "finite_unresolved"


def _numeric_differences(capped, uncapped, path=()):
    """Signed capped-minus-uncapped summary leaves; units stay in field names."""
    differences = {}
    if isinstance(capped, dict) and isinstance(uncapped, dict):
        for key in sorted(set(capped) & set(uncapped)):
            differences.update(_numeric_differences(capped[key], uncapped[key], path + (key,)))
    elif isinstance(capped, str) and isinstance(uncapped, str):
        if _NUMERIC_TEXT.fullmatch(capped) and _NUMERIC_TEXT.fullmatch(uncapped):
            with localcontext(_DIFF_CONTEXT):
                value = Decimal(capped) - Decimal(uncapped)
            differences[".".join(path)] = "0" if value == 0 else str(value)
    return differences


def build_study(core, card, matrix, protocol, source_files, freeze_sha256, input_hashes):
    """Complete deterministic pipeline; callable with authored mock cores."""
    analyses, rollouts = [], []
    calls = 0
    for case in matrix["cases"]:
        solution = None
        analysis = {key: case[key] for key in ("case_id", "source_scenario_id", "uncertainty_id")}
        analysis["forcing_sha256"] = sha(canonical(case["forcing"]))
        try:
            solution = core.minimum_cap(card, case["forcing"])
            require(isinstance(solution, dict) and solution.get("status") in CASE_STATUSES,
                    "unknown core minimum-cap status")
            analysis.update(status=solution["status"], result=solution)
        except Exception as exc:
            analysis.update(status="error", error=_error(exc), result=solution)
            solution = None
        analyses.append(analysis)
        for path_name in PATHS:
            for arm in ARMS:
                slot = {"slot_id": case["case_id"] + ":" + path_name + ":" + arm,
                        "case_id": case["case_id"], "path_name": path_name, "arm": arm}
                if solution is None:
                    slot.update(status="unavailable", reason="case_analysis_failed", result=None)
                else:
                    result = None
                    try:
                        calls += 1
                        result = core.rollout(card, case["forcing"], solution, path_name, arm)
                        status = _finite_gate(result, protocol)
                        slot.update(status=status, result=result)
                    except Exception as exc:
                        slot.update(status="error", error=_error(exc), result=result)
                rollouts.append(slot)
    require(len(analyses) == 6 and len(rollouts) == 48, "complete output denominator required")
    case_counts = dict(sorted(Counter(r["status"] for r in analyses).items()))
    rollout_counts = dict(sorted(Counter(r["status"] for r in rollouts).items()))
    unresolved = any(r["status"] in {"error", "numerically_unresolved", "search_budget_exhausted"}
                     for r in analyses) or any(r["status"] in {"error", "finite_unresolved"} for r in rollouts)
    expected_unavailable = {r["case_id"] for r in analyses if r["status"] == "full_cap_infeasible"}
    unresolved |= any(r["status"] == "unavailable" and r["case_id"] not in expected_unavailable for r in rollouts)
    status = ("retained_errors_or_numerically_unresolved" if unresolved else
              "complete_with_certified_infeasible_cases" if expected_unavailable else "complete_supported")
    paired = []
    lookup = {(r["case_id"], r["path_name"], r["arm"]): r for r in rollouts}
    for case in matrix["cases"]:
        for name in PATHS:
            a, b = (lookup[(case["case_id"], name, arm)] for arm in ARMS)
            available = a["status"] == b["status"] == "finite_supported"
            paired.append({"case_id": case["case_id"], "path_name": name,
                "status": "available" if available else "unavailable",
                "capped_status": a["status"], "uncapped_status": b["status"],
                "capped_minus_uncapped_summary": _numeric_differences(
                    a["result"]["summary"], b["result"]["summary"]) if available else None})
    return {"schema": SCHEMA, "study_id": STUDY_ID, "status": status,
        "source_freeze_sha256": freeze_sha256, "source_files_sha256": source_files,
        "input_raw_sha256": input_hashes, "parent_source_refs": matrix.get("parent_source_refs"),
        "scheduled_case_attempts": 6, "attempted_cases": len(analyses), "case_status_counts": case_counts,
        "case_analyses": analyses, "scheduled_rollout_slots": 48, "retained_rollout_slots": len(rollouts),
        "core_rollout_calls": calls, "rollout_status_counts": rollout_counts, "rollouts": rollouts,
        "paired_analysis": {"scheduled_pairs": 24, "rows": paired,
            "interpretation": "Same realized forcing and causal projection rule, capped versus uncapped. Illustrative executions do not prove the robust certificate, supply independent units or establish an energy optimum."},
        "serialization": {"codec": "gzip", "compresslevel": 9, "mtime": 0, "filename": "",
                          "reference_zlib_runtime": REFERENCE_ZLIB},
        "evidence_class": "authored_software_sensitivity", "empirical_validation": False,
        "independent_measured_units": 0, "control_authority": "none", "energy_optimization_claim": False}


def self_test():
    """Ten authored driver/serialization checks; no real model or matrix read."""
    protocol = {"study_id": STUDY_ID, "scheduled_case_attempts": 6, "steps": 192,
        "scheduled_rollout_slots": 48, "realized_path_labels": list(PATHS), "rollout_arms": list(ARMS),
        "finite_execution_temperature_support_c": "1e-40",
        "finite_execution_energy_balance_support_kwh": "1e-40"}
    card = {"fixture": "authored_driver_only"}
    raw = canonical(card)
    cases = [{"case_id": name, "source_scenario_id": name.rsplit("-", 1)[0],
              "uncertainty_id": name.rsplit("-", 1)[1],
              "forcing": {"case_id": name, "rows": [{} for _ in range(192)]}} for name in CASE_IDS]
    matrix = {"study_id": STUDY_ID, "card_sha256": sha(raw), "cases": cases}

    class MockCore:
        mode = "normal"

        def minimum_cap(self, card, forcing):
            if self.mode == "analysis_error" and forcing["case_id"] == CASE_IDS[0]:
                raise ValueError("retained authored case failure")
            status = "full_cap_infeasible" if self.mode == "infeasible" and forcing["case_id"] == CASE_IDS[0] else "certified_bracket"
            return {"status": status, "fixture_only": True}

        def rollout(self, card, forcing, solution, path_name, arm):
            if solution["status"] == "full_cap_infeasible":
                return {"status": "unavailable", "trace": [], "reason": "no certified policy"}
            special = forcing["case_id"] == CASE_IDS[0] and path_name == PATHS[0] and arm == ARMS[0]
            if self.mode == "rollout_error" and special:
                raise RuntimeError("retained authored rollout failure")
            if self.mode == "partial_unresolved" and special:
                return {"status": "finite_unresolved", "trace": [{} for _ in range(17)], "summary": None}
            residual = "1e-30" if self.mode == "finite_unresolved" and special else "0"
            return {"status": "finite_supported", "trace": [{} for _ in range(192)],
                "summary": {"max_temperature_residual_c": residual, "max_checkpoint_error_c": "0",
                    "max_energy_balance_residual_kwh": "0", "continuous_comfort_supported": True,
                    "electrical_kwh": "2" if arm == "capped" else "1"}}

    core = MockCore()
    data = {"fixture": ["exact strings", 2, False, None]}
    compressed = serialize(data)
    assert compressed == serialize(data) and decode(compressed) == data
    assert compressed[3] == 0 and compressed[4:8] == b"\0"*4 and compressed[9] == 255
    for bad in [b'{"a":1,"a":2}', b'{"a":NaN}']:
        try:
            strict_json(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("strict JSON accepted malformed fixture")
    try:
        decode(compressed, maximum=1)
    except ValueError:
        pass
    else:
        raise AssertionError("decoded budget ignored")
    _matrix_shape(raw, matrix, protocol)
    normal = build_study(core, card, matrix, protocol, {}, "0"*64, {})
    assert normal["status"] == "complete_supported" and normal["retained_rollout_slots"] == 48
    assert len(normal["paired_analysis"]["rows"]) == 24
    assert normal["paired_analysis"]["rows"][0]["capped_minus_uncapped_summary"]["electrical_kwh"] == "1"
    for mode, status, unavailable in [("infeasible", "complete_with_certified_infeasible_cases", 8),
            ("analysis_error", "retained_errors_or_numerically_unresolved", 8),
            ("rollout_error", "retained_errors_or_numerically_unresolved", 0),
            ("finite_unresolved", "retained_errors_or_numerically_unresolved", 0),
            ("partial_unresolved", "retained_errors_or_numerically_unresolved", 0)]:
        core.mode = mode
        result = build_study(core, card, matrix, protocol, {}, "0"*64, {})
        assert result["status"] == status and result["retained_rollout_slots"] == 48
        assert result["rollout_status_counts"].get("unavailable", 0) == unavailable
        if mode == "partial_unresolved":
            first = result["rollouts"][0]
            assert first["status"] == "finite_unresolved" and len(first["result"]["trace"]) == 17
            assert first["result"]["summary"] is None and "error" not in first
    duplicate = deepcopy(matrix)
    duplicate["cases"][1] = deepcopy(duplicate["cases"][0])
    try:
        _matrix_shape(raw, duplicate, protocol)
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate case accepted")
    return {"status": "PASS", "authored_checks": 10, "registered_matrix_read": False,
            "model_calls": 0, "scope": "T2 mock-driver/strict-JSON/deterministic-gzip checks only"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--capture", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--self-test", action="store_true")
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args(argv)
    try:
        if args.self_test:
            require(args.freeze_sha256 is None, "self-test does not use a study freeze")
            print(json.dumps(self_test(), sort_keys=True))
            return 0
        files, verified = verify_freeze(args.freeze_sha256)
        require(not RESULT_PATH.exists() if args.capture else RESULT_PATH.is_file(),
                "first result already exists" if args.capture else "first result missing")
        card, matrix, protocol = (strict_json(verified[name]) for name in ("card.json", "matrix.json", "protocol.json"))
        _matrix_shape(verified["card.json"], matrix, protocol)
        core = _load_core(verified[MODEL_FILE])
        value = build_study(core, card, matrix, protocol, files, args.freeze_sha256,
                            {name: sha(verified[name]) for name in ("card.json", "matrix.json", "protocol.json")})
        output = serialize(value)
        if args.capture:
            RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
            with RESULT_PATH.open("xb") as stream:
                stream.write(output)
            compressed_match = None
        else:
            first = _file("results/study.json.gz", MAX_DECODED_BYTES)
            require(decode(first) == value, "decoded study replay differs")
            compressed_match = first == output
            if zlib.ZLIB_RUNTIME_VERSION == REFERENCE_ZLIB:
                require(compressed_match, "same-zlib compressed replay differs")
        print(json.dumps({"status": value["status"], "mode": "capture" if args.capture else "check",
            "case_status_counts": value["case_status_counts"], "rollout_status_counts": value["rollout_status_counts"],
            "bytes": len(output), "sha256": sha(output), "compressed_bytes_match": compressed_match,
            "zlib_runtime": zlib.ZLIB_RUNTIME_VERSION}, sort_keys=True))
        return 0 if value["status"].startswith("complete_") else 1
    except Exception as exc:
        print(json.dumps({"status": "driver_error", "error": _error(exc)}, sort_keys=True), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
