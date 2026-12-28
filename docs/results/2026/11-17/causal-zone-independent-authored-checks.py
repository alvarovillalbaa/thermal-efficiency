"""Exposed pre-freeze authored integration checks; never loads matrix.json.

The outer harness imports the two implementations only to exchange invented
two-quarter fixtures.  The independent checker itself has no primary imports.
No registered weather case or registered cap search is evaluated here.
"""

import argparse
from copy import deepcopy
from decimal import Context, Decimal
from fractions import Fraction
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys


def load(name, path, expected):
    actual = sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise AssertionError(f"reviewed authored-check input source changed: {path.name}")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def run(primary, checker):
    audit = checker.Audit()
    fixtures = []
    for label, outdoor, gain, ow, gw in [
            ("constant", "0", "1", "0", "0"),
            ("structural-off", "15", "1", "0", "0"),
            ("box", "0", "1", "1", ".2")]:
        card = dict(primary.DEFAULT_CARD, checkpoint_indices=[2])
        forcing = {"case_id": "authored-"+label, "rows": [
            {"index": i, "outdoor_c": outdoor, "internal_kw": gain,
             "outdoor_halfwidth_K": ow, "internal_halfwidth_kw": gw} for i in range(2)]}
        solution = primary.minimum_cap(card, forcing)
        checker.check_analysis(card, forcing, solution, audit, primary.SOURCE_SHA256)
        for path in checker.PATHS:
            for arm in checker.ARMS:
                rollout = primary.rollout(card, forcing, solution, path, arm)
                result = checker.check_rollout(card, forcing, solution, rollout, audit, primary.SOURCE_SHA256)
                assert result["status"] == "finite_supported", result
        fixtures.append(label)

    card = dict(primary.DEFAULT_CARD, checkpoint_indices=[2])
    forcing = {"case_id": "authored-transient-command", "rows": [
        {"index": i, "outdoor_c": "0", "internal_kw": "0",
         "outdoor_halfwidth_K": "0", "internal_halfwidth_kw": "0"} for i in range(2)]}
    parameters, rows = primary._inputs(card, forcing)
    exp = primary.exp_multiplier_bounds(card)
    first = primary._command(parameters, rows[0], 0, Fraction(20), Fraction(0), Fraction(0),
                             (Fraction("19.85"), Fraction("19.85")), Fraction(13), exp,
                             (Fraction(20), Fraction(20)))
    assert first["status"] == "finite_supported", first
    checker.check_command(card, forcing["rows"][0], first,
                          (Decimal("19.85"), Decimal("19.85")), "13", "center", audit)
    interval = tuple(primary.number(v) for v in first["next_temperature_interval_c"])
    second = primary._command(parameters, rows[1], 1, primary.number(first["temperature_after_c"]),
                              Fraction(0), Fraction(0), (Fraction(20), Fraction(20)),
                              Fraction(13), exp, interval)
    assert second["status"] == "finite_supported", second
    checker.check_command(card, forcing["rows"][1], second, (Decimal(20), Decimal(20)),
                          "13", "center", audit)
    assert first["next_temperature_interval_c"] == second["temperature_before_interval_c"]
    fixtures.append("transient-cumulative-two-command")

    # Peer-discovered boundary family: the valid wider target must be accepted;
    # changing the obligation back to the passive equilibrium must not allow the
    # positive command or its .20kW auxiliary charge to escape under1e-40.
    precise = Context(prec=160)
    upper = precise.add(Decimal("19.8"), Decimal("1e-60"))
    card = dict(primary.DEFAULT_CARD, checkpoint_indices=[1])
    forcing = {"case_id": "authored-passive-upper-boundary", "rows": [
        {"index": 0, "outdoor_c": "14.8", "internal_kw": "1",
         "outdoor_halfwidth_K": "0", "internal_halfwidth_kw": "0"}]}
    valid = primary.policy_command(card, forcing, 0, "19.8", "14.8", "1",
        {"interval": ["19.5", str(upper)], "event_cap_kw": "13"})
    assert valid["status"] == "finite_supported", valid
    checker.check_command(card, forcing["rows"][0], valid, (Decimal("19.5"), upper),
                          "13", "center", audit)
    refusals = []
    for widen in (False, True):
        forged = deepcopy(valid)
        forged["exact_next_inner_membership"] = False
        if widen:
            after = precise.add(Decimal(forged["next_temperature_interval_c"][1]), Decimal("1e-100"))
            forged["next_temperature_interval_c"][1] = str(after)
            forged["temperature_residual_c"] = str(precise.subtract(after, Decimal("19.8")))
        else:
            forged["temperature_residual_c"] = str(precise.subtract(Decimal(forged["next_temperature_interval_c"][1]), Decimal("19.8")))
        try:
            checker.check_command(card, forcing["rows"][0], forged,
                                  (Decimal("19.5"), Decimal("19.8")), "13", "center", audit)
        except AssertionError as exc:
            if str(exc) not in ("independent inward admissible heat containment",
                                "no phantom positive heat on an exactly off policy branch"):
                raise
            refusals.append({"widened_endpoint": widen, "reason": str(exc)})
        else:
            raise AssertionError("passive-boundary forged positive heat accepted")
    fixtures.append("valid-wide-boundary-and-two-narrowed-obligation-tampers")
    return {"status": "PASS", "authored_fixture_groups": fixtures,
            "comparisons": audit.comparisons,
            "maximum_absolute_numeric_difference": str(audit.maximum_absolute_difference),
            "expected_tamper_refusals": refusals, "registered_matrix_read": False,
            "registered_case_solves": 0,
            "outer_harness_primary_import": "authored input/output generation only",
            "independent_checker_primary_import": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-checker-sha256", required=True)
    parser.add_argument("--expected-core-sha256", required=True)
    args = parser.parse_args()
    owner = Path(__file__).resolve().parents[4]
    stage = owner/"successors/causal-zone-envelope-v1"
    primary = load("_authored_causal_primary", stage/"causal_zone.py", args.expected_core_sha256)
    checker = load("_authored_causal_independent", stage/"independent_check.py", args.expected_checker_sha256)
    result = run(primary, checker)
    result.update(core_sha256=args.expected_core_sha256, checker_sha256=args.expected_checker_sha256,
                  harness_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
    print(json.dumps(result, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
