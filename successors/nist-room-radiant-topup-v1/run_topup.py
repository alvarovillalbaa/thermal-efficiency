"""Freeze, capture, and replay additional shared radiant requests."""

import argparse
from datetime import datetime
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
RISK = HERE.with_name("nist-room-radiant-risk-v1")
RECEIPT = OWNER / "docs/results/2026/11-27/nist-room-radiant-risk-verification.json"
METHOD = ("README.md", "protocol.json", "topup.py", "run_topup.py", "audit_topup.py",
          "tests/test_topup.py")

sys.path.insert(0, str(RISK))
import run_risk as parent
from run_risk import digest, encode, need, read
from topup import additions, budgets, hindsight


def bind(plan):
    need(digest(RECEIPT) == plan["risk_receipt_sha256"], "pinned risk receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS", "verified risk lineage")
    for path, pin in receipt["files_sha256"].items():
        need(digest(OWNER / path) == pin, f"unchanged parent evidence {path}")
    risk_plan = read(RISK / "protocol.json")
    parent.check_freeze(risk_plan, receipt["freeze_sha256"])
    choice_path = RISK / "results/calibration.json"
    prior = read(RISK / "results/study.json")
    choice = read(choice_path)
    need(prior["selection_sha256"] == digest(choice_path)
         and prior["selected"] == choice["selection"], "same parent calibration")
    scope, bound = parent.bind(risk_plan)
    tree = next(t["tree"] for t in choice["trials"] if t["name"] == choice["selection"])
    return parent.previous.RoomModel(scope, bound), tuple(map(Q, scope["margins_K"])), tree, prior


def manifest(plan):
    return {"study": plan["study"], "risk_receipt_sha256": plan["risk_receipt_sha256"],
            "before_calibration_and_scoring": True,
            "files_sha256": {name: digest(HERE / name) for name in METHOD}}


def check_freeze(plan, pin):
    path = HERE / "freeze.json"
    need(digest(path) == pin and read(path) == manifest(plan), "external pin and exact frozen method")


def score(rows, chosen, rooms, hourly, margins):
    action = parent.previous.action_stats(rows, chosen, rooms)
    gaps = {room: parent.deltas(metric, hourly[room]) for room, metric in action["rooms"].items()}
    return {"action": action, "penalty_K": gaps,
            "within_both_limits": {r: g["MAE_K"] <= margins[0] and g["p95_K"] <= margins[1]
                                   for r, g in gaps.items()}}


def panel(rows, calendar, baseline, tape, risk, sample, rooms, hourly, margins, card, quota):
    extra = additions(calendar, baseline, tape, risk, sample, card["mode"], card["threshold_mK"], quota)
    return score(rows, sorted([*baseline, *extra]), rooms, hourly, margins) | {
        "extra_requests": len(extra), "extra_on_scored_issues": sum(t in rows for t in extra),
        "quota_cap": len(calendar) * quota.numerator // quota.denominator,
    }


def calibrate(plan, model, margins, tree, pin):
    rows, calendars, risk, sample = model.period("train")
    tape = model.tapes["train"]
    boundary = datetime.fromisoformat(plan["validation_start"])
    phases = {}
    for phase, calendar in calendars.items():
        calendar = [block for block in calendar if block[0] >= boundary]
        issues = {t for block in calendar for t in block}
        subset = {t: pair for t, pair in rows.items() if t in issues}
        need(bool(subset), "nonempty December calibration")
        baseline = list(parent.requests(calendar, tape, tree))
        phases[str(phase)] = subset, calendar, baseline, parent.previous.stats_for(subset, subset, model.rooms)

    cards = [{"mode": "available_drivers", "threshold_mK": 0}]
    cards += [{"mode": mode, "threshold_mK": threshold}
              for mode in ("gap_disagreement", "air_ramp") for threshold in plan["score_thresholds_mK"]]
    grid = {}
    for rate in plan["budget_fractions_per_two_hour_block"]:
        trials = []
        for card in cards:
            scores = {phase: panel(subset, cal, base, tape, risk, sample, model.rooms, hourly, margins,
                                   card, Q(rate)) for phase, (subset, cal, base, hourly) in phases.items()}
            gaps = [g for comparison in scores.values() for g in comparison["penalty_K"].values()]
            loss = max(max(g["MAE_K"] / margins[0], g["p95_K"] / margins[1]) for g in gaps)
            mae = sum(s["MAE_K"] for comparison in scores.values()
                      for s in comparison["action"]["rooms"].values())
            rank = (loss, mae, sum(s["extra_requests"] for s in scores.values()))
            trials.append({"card": card, "panels": scores, "rank": rank})
        best = min(trials, key=lambda t: t["rank"])
        grid[rate] = {"selected": best["card"], "trials": trials}
    return {"study": plan["study"], "freeze_sha256": pin, "by_quota": grid,
            "validation_issues": {phase: len(values[0]) for phase, values in phases.items()}}


def evaluate(plan, model, margins, tree, inherited, choice, pin, selection_pin):
    years = {}
    for year in ("year1", "year2"):
        rows, calendars, risk, sample = model.period(year)
        tape = model.tapes[year]
        hourly = parent.previous.stats_for(rows, rows, model.rooms)
        prior = inherited["scores"][year]
        issue_pin = sha256(encode([t.isoformat() for t in rows])).hexdigest()
        need(len(rows) == prior["issues"] and issue_pin == prior["issue_sha256"]
             and encode(hourly) == encode(prior["hourly"]), "same hourly comparator and issue roster")
        panels = {}
        for phase, calendar in calendars.items():
            phase = str(phase)
            need(set(rows) <= {t for block in calendar for t in block}, "every scored issue is on the calendar")
            baseline = list(parent.requests(calendar, tape, tree))
            original = score(rows, baseline, model.rooms, hourly, margins)
            need(encode(original["action"]) == encode(prior["phases"][phase]["selected"]),
                 "exact frozen tree requests and scores")
            ceilings, costs, gains = budgets(rows, hourly, model.rooms, baseline, margins)
            oracle = hindsight(plan, ceilings, costs, gains)
            extra = oracle.pop("extra")
            witness = score(rows, sorted([*baseline, *extra]), model.rooms, hourly, margins)
            need(all(witness["within_both_limits"].values()), "jointly feasible hindsight witness")
            oracle.update(extra_issues=[t.isoformat() for t in extra], witness=witness,
                          exact_minimum=len(extra) == oracle["lower_bound"], ceilings=ceilings, baseline_costs=costs)
            strategies = {}
            for rate, trial in choice["by_quota"].items():
                strategies[rate] = {key: panel(rows, calendar, baseline, tape, risk, sample, model.rooms,
                                               hourly, margins, card, Q(rate))
                                    for key, card in (("selected", trial["selected"]),
                                                      ("uniform", {"mode": "available_drivers", "threshold_mK": 0}))}
            panels[phase] = {"blocks": len(calendar), "baseline": original, "hindsight": oracle, "causal": strategies}
        years[year] = {"issues": len(rows), "issue_sha256": issue_pin, "hourly": hourly, "phases": panels}
    return {"study": plan["study"], "freeze_sha256": pin, "selection_sha256": selection_pin, "scores": years}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    result = HERE / "results"

    def record(path, value):
        body = encode(value)
        if args.action == "replay":
            need(path.read_bytes() == body, f"byte-identical {path.name}")
        else:
            with path.open("xb") as file:
                file.write(body)

    if args.action == "freeze":
        need(digest(RECEIPT) == plan["risk_receipt_sha256"], "pinned risk receipt")
        record(HERE / "freeze.json", manifest(plan))
        print(digest(HERE / "freeze.json"))
        return

    pin = args.freeze_sha256
    check_freeze(plan, pin)
    outcome = result / "study.json"
    if args.action == "replay":
        need(digest(outcome) == args.study_sha256, "pinned first result")
    model, margins, tree, inherited = bind(plan)
    if args.action == "capture":
        result.mkdir()
    record(result / "first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    choice = calibrate(plan, model, margins, tree, pin)
    choice_path = result / "calibration.json"
    record(choice_path, choice)
    record(outcome, evaluate(plan, model, margins, tree, inherited, choice, pin, digest(choice_path)))
    print(json.dumps({"status": "PASS", "study_sha256": digest(outcome)}))


if __name__ == "__main__":
    main()
