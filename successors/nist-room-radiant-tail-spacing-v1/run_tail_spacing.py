"""Freeze and replay exact tail-constrained spacing decisions."""

import argparse
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SPACING = HERE.with_name("nist-room-radiant-spacing-v1")
sys.path.insert(0, str(SPACING))
import run_spacing as parent
from run_spacing import OWNER, claim, digest, encode, need, read
from run_risk import previous, requests
from topup import budgets
from tail import decide

RECEIPT = OWNER / "docs/results/2026/11-27/nist-room-radiant-spacing-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "tail.py", "run_tail_spacing.py", "audit_tail_spacing.py",
          "tests/test_tail.py")


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned spacing receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and all(digest(OWNER / n) == h for n, h in receipt["files_sha256"].items()),
         "accepted unchanged spacing outputs")
    old_plan, model, margins, tree, _, metadata = parent.bind()
    marker = parent.admit(metadata, receipt["freeze_sha256"])
    outcome_path = str((SPACING / "results/study.json").relative_to(OWNER))
    prior = parent.recorded(marker, receipt["files_sha256"][outcome_path])
    need(prior["study"] == old_plan["study"] == receipt["study"], "same spacing lineage")
    panel = prior["calendars"][plan["calendar"]]
    gaps = plan["elapsed_spacings_h"]
    need(plan["hard_tail_axis"] == 1 and gaps == list(range(panel["largest_feasible_h"] + 1, panel["first_excluded_h"]))
         and all(panel["trials"][str(g)]["status"] == "unresolved" for g in gaps), "scope is the open parent gaps")
    freeze = {"study": plan["study"], "before_first_tail_spacing_capture": True,
              "parent_receipt_sha256": pin, "parent_study_sha256": receipt["files_sha256"][outcome_path],
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plan, model, margins, tree, panel, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned tail-spacing method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "original tail-spacing capture")
    path = OUT / "study.json"
    need(digest(path) == pin, "externally pinned tail-spacing outcome")
    return read(path)


def evaluate(plan, model, margins, tree, panel, pin):
    year, phase = plan["calendar"].split("/")
    rows, calendars, _, _ = model.period(year)
    hourly = previous.stats_for(rows, rows, model.rooms)
    baseline = list(requests(calendars[int(phase)], model.tapes[year], tree))
    issue_hash = sha256(encode([t.isoformat() for t in rows])).hexdigest()
    limits, costs, candidates = budgets(rows, hourly, model.rooms, baseline, margins)
    needed = [value - cap for value, cap in zip(costs, limits, strict=True)]
    need(issue_hash == panel["issue_sha256"] and needed == panel["required_gain"]
         and len(candidates) == panel["candidate_extra_issues"] and len(rows) == panel["scored_issues"],
         "same archived issues and budgets")
    times, gains = zip(*sorted(candidates), strict=True)
    records = {str(g): decide(times, gains, needed, g, plan) for g in plan["elapsed_spacings_h"]}
    lo = max([panel["largest_feasible_h"], *(int(g) for g, c in records.items() if c["status"] == "feasible")])
    hi = min([panel["first_excluded_h"], *(int(g) for g, c in records.items() if c["status"] == "excluded")])
    need(lo < hi, "consistent monotone spacing results")
    return {"study": plan["study"], "freeze_sha256": pin, "calendar": plan["calendar"], "issue_sha256": issue_hash,
            "required_gain": needed, "spacing_bracket_h": [lo, hi], "exact_integer_maximum": lo + 1 == hi,
            "records": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *inputs, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh tail-spacing version")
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
        need(path.read_bytes() == encode(result), "byte-identical tail-spacing replay")
    print(digest(path))


if __name__ == "__main__":
    main()
