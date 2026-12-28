"""Freeze, capture and replay a Year 1-calibrated excursion decision."""

import argparse
from datetime import date
from fractions import Fraction as Q
from pathlib import Path
import sys

from gate import cutoff, first_errors, score

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nist-room-day-bands-v1")
sys.path.insert(0, str(PARENT))
import run as parent
from run import complete_days, digest, encode, load, require

RECEIPT = OWNER / "docs/results/2026/11-25/nist-room-day-bands-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("README.md", "protocol.json", "gate.py", "run_gate.py", "audit_gate.py", "tests/test_gate.py")
ARMS = ("age_aware", "timely_drivers")
BUDGETS = ("1/20", "1/10", "1/5")
METHODS = ("shared", "per_room")


def bind():
    plan = load(HERE / "protocol.json")
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned parent day-band receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in receipt["sha256"].items()),
            "unchanged day-band artifact hashes")
    parent_freeze = load(PARENT / "freeze.json")
    require(all(digest(PARENT / name) == h for name, h in parent_freeze["files_sha256"].items()),
            "unchanged inherited day-band code and cohort")
    parent_plan = load(PARENT / "protocol.json")
    parents = parent.upstream(parent_plan)
    outcome = PARENT / "results/study.json"
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": digest(outcome), "files_sha256": {p: digest(HERE / p) for p in FILES}}
    return parent_plan, parents, load(outcome), freeze


def samples(plan, parents, predecessor):
    indexed, arms, reconciled, raw_rows = parent.index_scores(plan, *parents)
    require(set(ARMS) <= set(arms), "same frozen forecast arms")
    dry = {"calibration": ("year1", "calibration_target_dates"),
           "matched_transfer": ("year2", "primary_transfer_target_dates"),
           "full_transfer": ("year2", "transfer_target_dates")}
    selected, disposition = {}, {}
    for name, (year, bounds) in dry.items():
        selected[name], disposition[name] = complete_days(indexed[year], *map(date.fromisoformat, plan[bounds]))
    require(disposition == predecessor["admission"], "same complete calendar-day denominators")
    rooms = tuple(group for group in indexed["year1"] if group.lead == 1)
    require(len(rooms) == 2, "both archived one-hour rooms")
    return selected, rooms, disposition, reconciled, raw_rows


def limits(first, mode, level, ranker):
    budget = Q(level) / (len(first) if mode == "per_room" else 1)
    return {room: ranker(values, budget) for room, values in first.items()}


def outcome(plan, frozen, pin, samples_data, *, breakpoints=first_errors, ranker=cutoff, scoring=score):
    selected, rooms, disposition, reconciled, raw = samples_data
    limit = Q(plan["diagnostic_excursion_K"])
    cards = {}
    for arm in ARMS:
        cards[arm] = {}
        for mode in METHODS:
            critical = breakpoints(selected["calibration"], rooms, arm, limit, mode == "per_room")
            cards[arm][mode] = {}
            for alpha in BUDGETS:
                thresholds = limits(critical, mode, alpha, ranker)
                active = {k: v["strict_cutoff_K"] for k, v in thresholds.items()}
                scores = {part: scoring(days, rooms, arm, limit, active) for part, days in selected.items()}
                cards[arm][mode][alpha] = {"calibration_thresholds": thresholds, "scores": scores}
    comparators = {}
    for kind in ("marginal", "joint_day"):
        groups = frozen["arms"]["age_aware"]["comparisons"][kind]["scores"]["matched_transfer"]["groups"]
        comparators[kind] = {g.name: {k: groups[g.name].get(k, 0) for k in ("inside_declarations", "missed_excursions")}
                             for g in rooms}
    return {"study": "en04/nist-room-excursion-gate/1.0.0", "freeze_sha256": pin, "admission": disposition,
            "parent_metric_groups_reconciled": reconciled, "year2_channel_rows": raw,
            "decisions": cards, "parent_matched_one_hour_comparators": comparators}


def admit(freeze, pin):
    require(digest(FREEZE) == pin and load(FREEZE) == freeze, "externally pinned excursion method")
    return {"freeze_sha256": pin, "exclusive_first_capture": True}


def claim(path, doc):
    with path.open("xb") as stream:
        stream.write(encode(doc))


def recorded(first, pin):
    path = OUT / "study.json"
    require(load(OUT / "first-attempt.json") == first and digest(path) == pin, "externally pinned excursion result")
    return load(path)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, parents, predecessor, freeze = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh excursion decision study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    first = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", first)
    else:
        recorded(first, args.study_sha256)
    result = outcome(plan, predecessor, args.freeze_sha256, samples(plan, parents, predecessor))
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        require(path.read_bytes() == encode(result), "byte-identical excursion replay")
    print(digest(path))


if __name__ == "__main__":
    main()
