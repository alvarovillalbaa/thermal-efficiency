"""Capture and replay the two integer optima on the archived NIST calendar."""

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.with_name("nist-room-radiant-robustness-v1")
sys.path.insert(0, str(PARENT))
import run_robust as parent
from run_robust import OWNER, affine_readings, claim, costs, digest, encode, examine, inputs, magnitudes, need, read

RECEIPT = OWNER / "docs/results/2026/11-27/nist-room-radiant-robustness-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "run_radius.py", "audit_radius.py", "tests/test_radius.py")


def bind():
    plan = read(HERE / "protocol.json")
    receipt_pin = plan["parent_receipt_sha256"]
    need(digest(RECEIPT) == receipt_pin, "pinned first uncertainty receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS"
         and all(digest(OWNER / p) == sha for p, sha in receipt["files_sha256"].items()),
         "unchanged accepted uncertainty artifacts")
    old, model, margins, tree, accepted, _, parent_freeze = parent.bind()
    marker = parent.admit(parent_freeze, receipt["freeze_sha256"])
    prior_path = str((PARENT / "results/study.json").relative_to(OWNER))
    prior_pin = receipt["files_sha256"][prior_path]
    prior = parent.recorded(marker, prior_pin)
    exclude = plan["excluded_radius_uK"]
    need(plan["calendar"] == old["calendar"] == prior["calendar"]
         and plan["spacing_h"] == old["search_spacing_h"]
         and prior["search"]["excludes_uK"] == exclude and prior["search"]["passes_uK"] < exclude - 1
         and plan["count_weight_reference"] in accepted["weights"], "same open uncertainty boundary")
    freeze = {"study": plan["study"], "parent_receipt_sha256": receipt_pin, "parent_study_sha256": prior_pin,
              "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return plan, model, margins, tree, accepted, prior, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned radius method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "original radius capture")
    path = OUT / "study.json"
    need(digest(path) == pin, "externally pinned radius result")
    return read(path)


def minimize_count(examine_cap, witness, maximum_trials):
    """Keep tightening until one below an actual witness is excluded."""
    best = len(witness["extra_issues"])
    lower, attempts = 0, []
    for _ in range(maximum_trials):
        if best == 0:
            break
        cap = best - 1
        trial = examine_cap(cap)
        attempts.append({"cap": cap, "decision": trial})
        if trial["status"] == "excluded":
            lower = best
            break
        if trial["status"] == "unresolved":
            break
        next_count = len(trial["extra_issues"])
        need(next_count <= cap, "witness satisfies added-read cap")
        best = next_count
    return {"minimum_count_bounds": [lower, best], "trials": attempts}


def evaluate(plan, model, margins, tree, accepted, prior, pin):
    year, rows, baseline, limits = inputs(plan, model, margins, tree, accepted)
    driver = {t: tuple(map(abs, driver)) for t, (driver, _) in rows.items()}
    times = tuple(t for t in rows if t not in baseline)
    radius = plan["excluded_radius_uK"] - 1
    radiant = magnitudes(rows, affine_readings(model, year, rows), radius)
    needed, gains = costs(driver, radiant, limits, baseline, rows)
    vectors = accepted["weights"]
    hours, cap_nodes = plan["spacing_h"], plan["maximum_search_nodes_per_trial"]
    witness = examine(times, gains, needed, hours, vectors, cap_nodes)
    result = {"study": plan["study"], "freeze_sha256": pin, "calendar": plan["calendar"],
              "issue_sha256": accepted["issue_sha256"], "spacing_h": hours,
              "radius_probe_uK": radius, "required_gain": needed,
              "radius_decision": witness, "count_search": None,
              "radius_bounds_uK": [prior["search"]["passes_uK"], radius]}
    if witness["status"] == "excluded":
        result["radius_bounds_uK"][1] -= 1
    if witness["status"] == "feasible":
        result["radius_bounds_uK"][0] = radius
        count_vectors = [[*weight, 0] for weight in vectors]
        count_vectors.extend([*plan["count_weight_reference"], q] for q in plan["count_penalties"])
        count_vectors.append([0, 0, 0, 0, 1])
        count_gains = [(*g, -1) for g in gains]

        def examine_cap(cap):
            return examine(times, count_gains, [*needed, -cap], hours, count_vectors, cap_nodes)

        result["count_search"] = minimize_count(examine_cap, witness, plan["maximum_count_trials"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *bound, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh radius study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = evaluate(*bound, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical radius replay")
    print(digest(path))


if __name__ == "__main__":
    main()
