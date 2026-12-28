"""Freeze and replay elapsed-time bounds for additional radiant reads."""

import argparse
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TOPUP = HERE.with_name("nist-room-radiant-topup-v1")
sys.path.insert(0, str(TOPUP))
import run_topup as parent
from run_topup import OWNER, digest, encode, need, read
from topup import budgets
from spacing import search

RECEIPT = OWNER / "docs/results/2026/11-27/nist-room-radiant-topup-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "spacing.py", "run_spacing.py", "audit_spacing.py", "tests/test_spacing.py")


def claim(path, data):
    with path.open("xb") as stream:
        stream.write(encode(data))


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned first top-up receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and all(digest(OWNER / path) == h for path, h in receipt["files_sha256"].items()),
         "accepted unchanged top-up inputs")
    parent_plan = read(TOPUP / "protocol.json")
    parent.check_freeze(parent_plan, receipt["freeze_sha256"])
    prior_path = TOPUP / "results/study.json"
    prior = read(prior_path)
    need(prior["study"] == receipt["study"] == parent_plan["study"]
         and prior["freeze_sha256"] == receipt["freeze_sha256"], "same top-up outcome")
    model, margins, tree, _ = parent.bind(parent_plan)
    freeze = {"study": plan["study"], "before_first_spacing_capture": True,
              "parent_receipt_sha256": pin, "parent_study_sha256": digest(prior_path),
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plan, model, margins, tree, prior, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned spacing method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, study_pin):
    need(read(OUT / "first-attempt.json") == marker, "original spacing capture")
    path = OUT / "study.json"
    need(digest(path) == study_pin, "externally pinned spacing outcome")
    return read(path)


def evaluate(plan, model, margins, tree, prior, pin):
    results = {}
    for year in ("year1", "year2"):
        rows, calendars, _, _ = model.period(year)
        hourly = parent.parent.previous.stats_for(rows, rows, model.rooms)
        expected = prior["scores"][year]
        issue_hash = sha256(encode([t.isoformat() for t in rows])).hexdigest()
        need(issue_hash == expected["issue_sha256"] and encode(hourly) == encode(expected["hourly"]),
             "same scored forecast rows and hourly reference")
        for phase, calendar in calendars.items():
            original = expected["phases"][str(phase)]
            baseline = list(parent.parent.requests(calendar, model.tapes[year], tree))
            first = parent.score(rows, baseline, model.rooms, hourly, margins)
            need(encode(first) == encode(original["baseline"]), "same preserved original requests")
            ceilings, costs, candidates = budgets(rows, hourly, model.rooms, baseline, margins)
            inherited = original["hindsight"]
            need(ceilings == inherited["ceilings"] and costs == inherited["baseline_costs"],
                 "same four initial cost limits")
            times, gains = zip(*sorted(candidates), strict=True)
            needed = [cost - cap for cost, cap in zip(costs, ceilings, strict=True)]
            card = search(plan, times, gains, needed, inherited["extra_issues"])
            results[f"{year}/{phase}"] = card | {"scored_issues": len(rows), "candidate_extra_issues": len(times),
                                                "required_gain": needed, "issue_sha256": issue_hash}
    return {"study": plan["study"], "freeze_sha256": pin, "calendars": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *data, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh spacing study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = evaluate(*data, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical spacing replay")
    print(digest(path))


if __name__ == "__main__":
    main()
