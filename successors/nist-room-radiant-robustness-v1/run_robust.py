"""Seal, capture and replay the archived radiant-reading uncertainty study."""

import argparse
from datetime import datetime
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
import sys

from robustness import costs, endpoint_error, fixed_limit, schedule_slack

HERE = Path(__file__).resolve().parent
PARENT = HERE.with_name("nist-room-radiant-19h-v1")
sys.path.insert(0, str(PARENT))
import run_19h as parent
from run_19h import OWNER, claim, digest, encode, examine, need, previous, read, requests
from cadence import reading

RECEIPT = OWNER / "docs/results/2026/11-27/nist-room-radiant-19h-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "robustness.py", "run_robust.py", "audit_robust.py",
          "tests/test_robustness.py")
SCALE = 1000000


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned 19 h verification receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS"
         and all(digest(OWNER / name) == sha for name, sha in receipt["files_sha256"].items()),
         "accepted 19 h source and outcome")
    former, model, margins, tree, _, prior, frozen = parent.bind()
    marker = parent.admit(frozen, receipt["freeze_sha256"])
    study_path = str((PARENT / "results/study.json").relative_to(OWNER))
    parent_pin = receipt["files_sha256"][study_path]
    accepted = parent.recorded(marker, parent_pin)
    hours = plan["search_spacing_h"]
    need(accepted["calendar"] == former["calendar"] == plan["calendar"]
         and accepted["decision"]["status"] == "feasible" and accepted["spacing_bracket_h"] == [hours, hours + 1]
         and plan["fixed_witness_spacings_h"] == [hours - 1, hours], "same archived gap and predecessor")
    witnesses = {str(hours - 1): prior["records"][str(hours - 1)]["extra_issues"],
                 str(hours): accepted["decision"]["extra_issues"]}
    freeze = {"study": plan["study"], "parent_receipt_sha256": pin, "parent_study_sha256": parent_pin,
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plan, model, margins, tree, accepted, witnesses, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned uncertainty method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "original uncertainty capture")
    file = OUT / "study.json"
    need(digest(file) == pin, "externally pinned uncertainty result")
    return read(file)


def inputs(plan, model, margins, tree, accepted):
    year, phase = plan["calendar"].split("/")
    rows, calendars, _, _ = model.period(year)
    baseline = set(requests(calendars[int(phase)], model.tapes[year], tree))
    issue_pin = sha256(encode([t.isoformat() for t in rows])).hexdigest()
    need(issue_pin == accepted["issue_sha256"], "same archived issue roster")
    reference = previous.stats_for(rows, rows, model.rooms)
    cutoffs = [(reference[r]["p95_K"] + margins[1]) * SCALE for r in model.rooms]
    ceilings = [v for r in model.rooms
                for v in (int((reference[r]["MAE_K"] + margins[0]) * len(rows) * SCALE), len(rows) * 5 // 100)]
    return year, rows, baseline, (cutoffs, ceilings)


def affine_readings(model, year, rows):
    from memory import dot, features

    table = model.radiant.table(model.radiant_plan, year)
    weights, denominator = model.coefficients
    need(model.card["memory"] and not model.card["exchange"], "uncoupled one-step radiant slope")
    affines = {}
    for issue, (_, nominal) in rows.items():
        tape = model.tapes[year][issue]
        sensors = [reading(table, issue, model.offset, model.limits, i)[0]
                   for i in range(len(model.rooms))]
        history = [t if v is None else v for t, v in zip(tape.start, sensors, strict=True)]
        terms = []
        for i, sensor in enumerate(sensors):
            if sensor is None:
                need(nominal[i] == rows[issue][0][i], "unchanged driver fallback")
                terms.append(None)
                continue
            term = (dot(features(tape.start, tape.drivers, history, i, True, False), weights),
                    denominator, weights[5 * i + 4], tape.start[i] - tape.target[i])
            need(term[3] + round(Q(term[0], denominator)) == nominal[i], "exact nominal radiant prediction")
            terms.append(term)
        affines[issue] = terms
    return affines


def magnitudes(rows, affines, radius):
    return {t: tuple(abs(nominal[i]) if term is None else endpoint_error(*term, radius)
                     for i, term in enumerate(affines[t]))
            for t, (_, nominal) in rows.items()}


def search(plan, radiants, drivers, baseline, limits, weights, inherited):
    times = tuple(t for t in drivers if t not in baseline)
    low, high = inherited, None
    trials = []
    probe = plan["maximum_radius_uK"]
    while probe > low:
        needed, gains = costs(drivers, radiants(probe), limits, baseline, drivers)
        result = examine(times, gains, needed, plan["search_spacing_h"], weights,
                         plan["maximum_search_nodes"])
        trials.append({"radius_uK": probe, "required_gain": needed, "decision": result})
        if result["status"] == "unresolved":
            break
        if result["status"] == "feasible":
            low = probe
        else:
            high = probe
        if high is None:
            break
        probe = (low + high) // 2
    return {"passes_uK": low, "excludes_uK": high, "trials": trials}


def evaluate(plan, model, margins, tree, accepted, witnesses, pin):
    year, rows, baseline, limits = inputs(plan, model, margins, tree, accepted)
    drivers = {t: tuple(map(abs, d)) for t, (d, _) in rows.items()}
    affines = affine_readings(model, year, rows)

    def radiants(radius):
        return magnitudes(rows, affines, radius)

    needed, _ = costs(drivers, radiants(0), limits, baseline, drivers)
    need(needed == accepted["required_gain"], "exact nominal four-budget problem")
    fixed = {}
    for hours, extra in witnesses.items():
        selected = baseline | {datetime.fromisoformat(t) for t in extra}
        def slack(radius):
            return schedule_slack(drivers, radiants(radius), limits, selected)
        fixed[hours] = fixed_limit(slack, plan["maximum_radius_uK"]) | {
            "nominal_slack": slack(0), "extra_requests": len(extra)}
    inherited = fixed[str(plan["search_spacing_h"])]["passes_uK"]
    weights = accepted["weights"]
    result = search(plan, radiants, drivers, baseline, limits, weights, inherited)
    return {"study": plan["study"], "freeze_sha256": pin, "issue_sha256": accepted["issue_sha256"],
            "calendar": plan["calendar"], "scored_issues": len(rows), "baseline_scored": len(baseline & rows.keys()),
            "admitted_by_room": {room: sum(terms[i] is not None for terms in affines.values())
                                 for i, room in enumerate(model.rooms)},
            "radiant_coefficients": [Q(model.coefficients[0][i * 5 + 4], model.coefficients[1])
                                     for i in range(len(model.rooms))],
            "fixed_witnesses": fixed, "search": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *bound, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh uncertainty study")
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
        need(path.read_bytes() == encode(result), "byte-identical uncertainty replay")
    print(digest(path))


if __name__ == "__main__":
    main()
