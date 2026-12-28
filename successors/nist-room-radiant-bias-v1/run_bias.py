"""Pin four unchanged request schedules and bound a room-constant bias."""

import argparse
from datetime import datetime, timedelta
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.with_name("nist-room-radiant-radius-v1")
sys.path.insert(0, str(PARENT))
import run_radius as parent
from run_radius import OWNER, affine_readings, claim, digest, encode, inputs, need, read

RECEIPT = OWNER / "docs/results/2026/11-27/nist-room-radiant-radius-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "bias.py", "run_bias.py", "audit_bias.py", "tests/test_bias.py")


def bind():
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned integer radius receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()),
         "unchanged radius evidence")
    old, model, margins, tree, accepted, robust, method = parent.bind()
    marker = parent.admit(method, receipt["freeze_sha256"])
    path = PARENT / "results/study.json"
    result_pin = receipt["files_sha256"][str(path.relative_to(OWNER))]
    optimum = parent.recorded(marker, result_pin)
    branch = parent.parent.parent
    preceding_path = branch.TAIL / "results/study.json"
    need(digest(preceding_path) == read(branch.FREEZE)["parent_study_sha256"], "exact archived 18 h predecessor")
    preceding = read(preceding_path)
    need(plan["calendar"] == old["calendar"] == optimum["calendar"] == preceding["calendar"]
         and optimum["radius_bounds_uK"] == [5, 5] and optimum["count_search"]["minimum_count_bounds"] == [138, 138],
         "closed inherited radius and count optima")
    best, = (v["decision"]["extra_issues"] for v in optimum["count_search"]["trials"]
             if v["cap"] == 138 and v["decision"]["status"] == "feasible")
    schedules = {
        "archived_18h": (18, preceding["records"]["18"]["extra_issues"], robust["fixed_witnesses"]["18"]["passes_uK"]),
        "archived_19h": (19, accepted["decision"]["extra_issues"], robust["fixed_witnesses"]["19"]["passes_uK"]),
        "radius5_139_reads": (19, optimum["radius_decision"]["extra_issues"], 5),
        "radius5_138_reads": (19, best, 5),
    }
    need(list(schedules) == plan["schedules"], "complete unchanged schedule roster")
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": result_pin, "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return plan, model, margins, tree, accepted, schedules, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned coherent-bias method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker, "original coherent-bias capture")
    need(digest(path) == pin, "externally pinned coherent-bias result")
    return read(path)


def selection(rows, baseline, raw, spacing):
    extra = [datetime.fromisoformat(t) for t in raw]
    need(extra == sorted(set(extra)) and set(extra) <= rows.keys() - baseline
         and all(b - a >= timedelta(hours=spacing) for a, b in zip(extra, extra[1:])), "unchanged spaced extras")
    return baseline.union(extra)


def calculate(plan, model, margins, tree, accepted, schedules, pin):
    from bias import first_failure

    year, rows, baseline, (cutoffs, limits) = inputs(plan, model, margins, tree, accepted)
    affines = affine_readings(model, year, rows)
    maximum = plan["maximum_bias_uK"]
    cards = {}
    for label, (spacing, extra, prior_radius) in schedules.items():
        chosen = selection(rows, baseline, extra, spacing)
        results, first = {}, []
        for i, room in enumerate(model.rooms):
            active = [affines[t][i] for t in rows if t in chosen and affines[t][i] is not None]
            other = [abs(v[0][i]) for t, v in rows.items() if t not in chosen or affines[t][i] is None]
            fixed = sum(other), sum(v > cutoffs[i] for v in other)
            ceiling = limits[2*i:2*i+2]
            directions = {name: first_failure(active, fixed, cutoffs[i], ceiling, sign, maximum)
                          for name, sign in (("negative", -1), ("positive", 1))}
            results[room] = {"affected_reads": len(active), "directions": directions}
            for name, verdict in directions.items():
                failed = verdict["first_failed_magnitude_uK"]
                if failed is not None:
                    need(failed > 0, "original nominal witness still passes")
                    first.append((failed, room, name))
        cutoff = min(first)[0] - 1 if first else maximum
        need(cutoff >= prior_radius, "common offset contains no larger uncertainty than independent inputs")
        cards[label] = {
            "minimum_spacing_h": spacing, "added_reads": len(extra), "fixed_independent_radius_uK": prior_radius,
            "constant_bias_radius_uK": cutoff,
            "limiting_cases": [[r, d] for failed, r, d in sorted(first) if failed == cutoff + 1],
            "rooms": results,
        }
    return {"study": plan["study"], "freeze_sha256": pin, "calendar": plan["calendar"],
            "scored_issues": len(rows), "issue_sha256": accepted["issue_sha256"],
            "maximum_bias_uK": maximum, "schedules": cards}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *bound, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh coherent-bias study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = calculate(*bound, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical coherent-bias replay")
    print(digest(path))


if __name__ == "__main__":
    main()
