"""Freeze and replay the December-trained radiant request tree."""

import argparse
from datetime import datetime
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys

from risk_policy import HOUR, block_delta, fit, inputs, requests, tail_cutoffs


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
TRIGGER = HERE.with_name("nist-room-radiant-trigger-v1")
SHARED = HERE.with_name("nist-room-radiant-shared-v1")
RECEIPTS = OWNER / "docs/results/2026/11-26"
METHOD = ("README.md", "protocol.json", "risk_policy.py", "run_risk.py",
          "audit_risk.py", "tests/test_risk.py")

sys.path.insert(0, str(TRIGGER))
import run_trigger as previous
from run_trigger import digest, encode, need, read
from trigger import MICRO, deltas
sys.path.pop(0)


def bind(plan):
    evidence = {}
    for role in ("trigger", "shared"):
        path = RECEIPTS / f"nist-room-radiant-{role}-verification.json"
        need(digest(path) == plan[f"{role}_receipt_sha256"], f"pinned {role} verification")
        receipt = read(path)
        need(receipt["status"] == "PASS", f"verified {role} evidence")
        for name, pin in receipt["files_sha256"].items():
            need(digest(OWNER / name) == pin, f"unchanged {name}")
        evidence[role] = receipt
    need(evidence["shared"]["source"]["trigger_receipt_sha256"] == plan["trigger_receipt_sha256"],
         "matched shared hindsight input")
    parent_plan = read(TRIGGER / "protocol.json")
    previous.frozen(parent_plan, evidence["trigger"]["freeze_sha256"])
    bound, _ = previous.bind(parent_plan)
    return parent_plan, bound


def manifest(plan):
    return {"study": plan["study"], "before_training_or_score_calculation": True,
            "files_sha256": {name: digest(HERE / name) for name in METHOD}}


def check_freeze(plan, pin):
    saved = HERE / "freeze.json"
    need(pin == digest(saved) and read(saved) == manifest(plan), "external pin and exact frozen method")


def calibration(plan, model, margins, pin):
    rows, calendars, _, _ = model.period("train")
    boundary = datetime.fromisoformat(plan["validation_start_utc"])
    tape = model.tapes["train"]
    fit_blocks = [(block, values)
                  for calendar in calendars.values()
                  for block in calendar
                  if block[1] + HOUR < boundary and all(t in rows for t in block)
                  if (values := inputs(tape, block[0])) is not None]
    fit_times = sorted({t for block, _ in fit_blocks for t in block})
    need(len(fit_times) >= 2 * plan["minimum_leaf_blocks"], "enough pre-validation fit issues")
    allowance = margins[1] * MICRO
    cutoffs = tail_cutoffs(rows, fit_times, allowance)
    need(all(x.denominator == 1 for x in cutoffs), "integer microK tail limits")
    cutoffs = tuple(map(int, cutoffs))
    cards = [("fixed_second", None, None, {"first": False})]
    for depth in plan["depths"]:
        for weight in plan["tail_penalty_mK"]:
            examples = [(values, block_delta(rows, block, cutoffs, weight * 1000))
                        for block, values in fit_blocks]
            tree = fit(examples, depth, plan["minimum_leaf_blocks"])
            cards.append((f"depth{depth}/tail{weight}", depth, weight, tree))

    validation = {}
    for phase, calendar in calendars.items():
        admitted = [block for block in calendar if block[0] >= boundary]
        times = {issue for block in admitted for issue in block}
        subset = {t: value for t, value in rows.items() if t in times}
        need(bool(subset), "nonempty chronological validation")
        validation[str(phase)] = admitted, subset, previous.stats_for(subset, subset, model.rooms)

    trials = []
    for name, depth, weight, tree in cards:
        panels, relative, maes = {}, [], []
        for phase, (calendar, subset, hourly) in validation.items():
            scheduled = list(requests(calendar, tape, tree))
            panels[phase] = previous.action_stats(subset, scheduled, model.rooms)
            for room, score in panels[phase]["rooms"].items():
                gap = deltas(score, hourly[room])
                relative.extend((gap["MAE_K"] / margins[0], gap["p95_K"] / margins[1]))
                maes.append(score["MAE_K"])
        trials.append({"name": name, "depth": depth, "tail_penalty_mK": weight, "tree": tree,
                       "validation": panels, "worst_margin_ratio": max(relative), "sum_MAE_K": sum(maes)})
    selected = min(trials, key=lambda trial: (trial["worst_margin_ratio"], trial["sum_MAE_K"]))
    return {"study": plan["study"], "freeze_sha256": pin, "selection": selected["name"],
            "fit_blocks_pooled": len(fit_blocks), "fit_distinct_issues": len(fit_times),
            "fit_cutoffs_microK": dict(zip(model.rooms, cutoffs, strict=True)),
            "validation": {p: {"issues": len(s), "hourly": hourly}
                           for p, (_, s, hourly) in validation.items()}, "trials": trials}


def evaluate(plan, model, margins, pin, selection, selection_pin):
    prior = read(TRIGGER / "results/study.json")
    shared = read(SHARED / "results/study.json")
    tree = next(t["tree"] for t in selection["trials"] if t["name"] == selection["selection"])
    scores, penalties = {}, []
    for year in ("year1", "year2"):
        rows, calendars, _, _ = model.period(year)
        old = prior["scores"][year]
        issue_pin = sha256(encode([t.isoformat() for t in rows])).hexdigest()
        need(len(rows) == old["pairs"] and issue_pin == old["issue_sha256"], "same full test issue roster")
        hourly = previous.stats_for(rows, rows, model.rooms)
        drivers = previous.stats_for(rows, (), model.rooms)
        need(encode(hourly) == encode(old["hourly"]) and encode(drivers) == encode(old["always_drivers"]),
             "exact upstream hourly and driver-only controls")
        panels = {}
        for phase, calendar in calendars.items():
            inherited = old["phases"][str(phase)]
            for index, key in enumerate(("first", "second")):
                fixed = previous.action_stats(rows, [block[index] for block in calendar], model.rooms)
                need(encode(fixed) == encode(inherited[key]), "exact upstream fixed schedule")
            chosen = list(requests(calendar, model.tapes[year], tree))
            action = previous.action_stats(rows, chosen, model.rooms)
            room_gaps = {room: deltas(metric, hourly[room]) for room, metric in action["rooms"].items()}
            passes = {room: gap["MAE_K"] <= margins[0] and gap["p95_K"] <= margins[1]
                      for room, gap in room_gaps.items()}
            penalties.extend(room_gaps.values())
            panels[str(phase)] = {"selected": action, "penalty_K": room_gaps, "within_both_limits": passes,
                                  "prior_trigger": inherited["selected"]}
        scores[year] = {"issues": len(rows), "issue_sha256": issue_pin, "hourly": hourly, "phases": panels}
    passed = sum(ok for year in scores.values() for phase in year["phases"].values()
                 for ok in phase["within_both_limits"].values())
    return {"study": plan["study"], "freeze_sha256": pin, "selection_sha256": selection_pin,
            "selected": selection["selection"], "scores": scores,
            "shared_hindsight_passes_all_calendars": shared["primary"]["original_margins_all_calendars_witnessed"],
            "primary": {"criterion_met": passed == len(penalties), "panels_passing": passed,
                        "panels_total": len(penalties),
                        "worst_penalties_K": {k: max(gap[k] for gap in penalties) for k in penalties[0]}}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    parent_plan, bound = bind(plan)
    folder = HERE / "results"

    def save(path, obj):
        body = encode(obj)
        if args.action == "replay":
            need(path.read_bytes() == body, f"byte-identical {path.name}")
        else:
            with path.open("xb") as file:
                file.write(body)

    if args.action == "freeze":
        save(HERE / "freeze.json", manifest(plan))
        print(digest(HERE / "freeze.json"))
        return
    pin = args.freeze_sha256
    check_freeze(plan, pin)
    if args.action == "capture":
        folder.mkdir()
    save(folder / "first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    margins = tuple(map(Q, parent_plan["margins_K"]))
    model = previous.RoomModel(parent_plan, bound)
    choice = calibration(plan, model, margins, pin)
    choice_path = folder / "calibration.json"
    save(choice_path, choice)
    outcome = folder / "study.json"
    save(outcome, evaluate(plan, model, margins, pin, choice, digest(choice_path)))
    print(json.dumps({"status": "PASS", "study_sha256": digest(outcome)}))


if __name__ == "__main__":
    main()
