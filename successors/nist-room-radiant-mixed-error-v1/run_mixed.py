"""Bind the accepted NIST schedules and certify their mixed-error frontiers."""

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.with_name("nist-room-radiant-bias-v1")
sys.path.insert(0, str(PARENT))
import run_bias as parent
from run_bias import OWNER, affine_readings, claim, digest, encode, inputs, need, read, selection
from mixed import search_side, summarize_failure

RECEIPT = OWNER / "docs/results/2026/11-27/nist-room-radiant-bias-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "mixed.py", "run_mixed.py", "audit_mixed.py", "tests/test_mixed.py")
SIGNS = {"negative": -1, "positive": 1}


def bind():
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned bias receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()),
         "unchanged bias evidence")
    old, model, margins, tree, accepted, schedules, sealed = parent.bind()
    marker = parent.admit(sealed, receipt["freeze_sha256"])
    prior = (PARENT / "results/study.json").relative_to(OWNER).as_posix()
    pin = receipt["files_sha256"][prior]
    results = parent.recorded(marker, pin)
    need(plan["calendar"] == old["calendar"] == results["calendar"] and list(schedules) == old["schedules"],
         "same calendar and four fixed request rosters")
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": pin, "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return plan, model, margins, tree, accepted, schedules, results, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned mixed-error method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    file = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker, "original mixed-error capture")
    need(digest(file) == pin, "externally pinned mixed-error study")
    return read(file)


def terms_for(model, rows, affines, chosen, calibration):
    cutoffs, budgets = calibration
    for i, name in enumerate(model.rooms):
        active = [affines[t][i] for t in rows if t in chosen and affines[t][i] is not None]
        inactive = [abs(r[0][i]) for t, r in rows.items() if t not in chosen or affines[t][i] is None]
        cutoff = cutoffs[i]
        fixed = sum(inactive), sum(v > cutoff for v in inactive)
        yield name, (active, fixed, cutoff, budgets[2 * i:2 * i + 2])


def evaluate(plan, model, margins, tree, accepted, schedules, previous, pin):
    year, rows, baseline, calibration = inputs(plan, model, margins, tree, accepted)
    affines = affine_readings(model, year, rows)
    cards = {}
    for label, (spacing, extra, jitter_limit) in schedules.items():
        chosen = selection(rows, baseline, extra, spacing)
        room_terms = dict(terms_for(model, rows, affines, chosen, calibration))
        before = previous["schedules"][label]["constant_bias_radius_uK"]
        last = before
        records = []
        for jitter in range(jitter_limit + 2):
            maximum = min(last + 1, before + 1 - jitter)
            need(maximum >= 0, "constant-bias failure lies in the tested rectangle")
            directions = {room: {
                name: search_side(*values, jitter, sign, maximum) for name, sign in SIGNS.items()
            } for room, values in room_terms.items()}
            limit, witnesses = summarize_failure(directions)
            need((limit is None) == (jitter > jitter_limit), "unchanged independent-error axis")
            if not jitter:
                need(limit == before, "unchanged constant-bias axis")
            records.append({"jitter_uK": jitter, "max_centered_bias_uK": limit,
                            "search_through_magnitude_uK": maximum, "limiting_room_and_sign": witnesses,
                            "directions": directions})
            last = limit
        cards[label] = {"minimum_spacing_h": spacing, "added_reads": len(extra),
                        "inherited_independent_radius_uK": jitter_limit,
                        "affected_by_room": {room: len(v[0]) for room, v in room_terms.items()},
                        "frontier": records}
    return {"study": plan["study"], "calendar": plan["calendar"], "freeze_sha256": pin,
            "scored_issues": len(rows), "issue_sha256": accepted["issue_sha256"], "schedules": cards}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *context, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh mixed-error study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = evaluate(*context, args.freeze_sha256)
    file = OUT / "study.json"
    if args.action == "capture":
        claim(file, result)
    else:
        need(file.read_bytes() == encode(result), "byte-identical mixed-error replay")
    print(digest(file))


if __name__ == "__main__":
    main()
