"""Freeze and replay a joint subset search at the remaining 19 h case."""

import argparse
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TAIL = HERE.with_name("nist-room-radiant-tail-spacing-v1")
sys.path.insert(0, str(TAIL))
import run_tail_spacing as parent
from run_tail_spacing import OWNER, claim, digest, encode, need, read
from run_risk import previous, requests
from topup import budgets
from schedule_tree import choose_weights, examine

RECEIPT = OWNER / "docs/results/2026/11-27/nist-room-radiant-tail-spacing-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "schedule_tree.py", "run_19h.py", "audit_19h.py", "tests/test_schedule_tree.py")


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned first tail-spacing receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and all(digest(OWNER / n) == h for n, h in receipt["files_sha256"].items()),
         "accepted unchanged parent comparison")
    old, model, margins, tree, panel, parent_freeze = parent.bind()
    marker = parent.admit(parent_freeze, receipt["freeze_sha256"])
    prior_path = str((TAIL / "results/study.json").relative_to(OWNER))
    prior = parent.recorded(marker, receipt["files_sha256"][prior_path])
    h = plan["spacing_h"]
    need(prior["calendar"] == old["calendar"] == plan["calendar"]
         and prior["spacing_bracket_h"] == [h - 1, h + 1] and prior["records"][str(h)]["status"] == "unresolved",
         "exactly the remaining archived gap")
    freeze = {"study": plan["study"], "before_first_branch_capture": True, "parent_receipt_sha256": pin,
              "parent_study_sha256": receipt["files_sha256"][prior_path],
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plan, model, margins, tree, panel, prior, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned 19 h method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "original 19 h capture")
    path = OUT / "study.json"
    need(digest(path) == pin, "externally pinned 19 h outcome")
    return read(path)


def evaluate(plan, model, margins, tree, panel, prior, pin):
    year, phase = plan["calendar"].split("/")
    rows, calendars, _, _ = model.period(year)
    hourly = previous.stats_for(rows, rows, model.rooms)
    baseline = list(requests(calendars[int(phase)], model.tapes[year], tree))
    issue_pin = sha256(encode([t.isoformat() for t in rows])).hexdigest()
    ceilings, costs, candidates = budgets(rows, hourly, model.rooms, baseline, margins)
    needed = [cost - cap for cost, cap in zip(costs, ceilings, strict=True)]
    need(needed == panel["required_gain"] == prior["required_gain"]
         and issue_pin == panel["issue_sha256"] == prior["issue_sha256"], "matched four-budget problem")
    times, gains = zip(*sorted(candidates), strict=True)
    h = plan["spacing_h"]
    weights = choose_weights(prior["records"][str(h)]["trials"], plan["tight_parent_weights"])
    result = examine(times, gains, needed, h, weights, plan["maximum_search_nodes"])
    lo, hi = prior["spacing_bracket_h"]
    if result["status"] == "feasible":
        lo = h
    elif result["status"] == "excluded":
        hi = h
    return {"study": plan["study"], "freeze_sha256": pin, "calendar": plan["calendar"],
            "issue_sha256": issue_pin, "weights": weights, "required_gain": needed,
            "spacing_h": h, "spacing_bracket_h": [lo, hi], "decision": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *inputs, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh 19 h version")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = evaluate(*inputs, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical 19 h replay")
    print(digest(path))


if __name__ == "__main__":
    main()
