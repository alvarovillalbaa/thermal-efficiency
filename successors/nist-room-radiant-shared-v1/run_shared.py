"""Freeze or replay shared radiant schedule certificates."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
from itertools import chain
import json
from pathlib import Path
import sys

from shared import action_costs, certificate, weights

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
TRIGGER = HERE.with_name("nist-room-radiant-trigger-v1")
RECEIPT = OWNER / "docs/results/2026/11-26/nist-room-radiant-trigger-verification.json"
FILES = ("README.md", "protocol.json", "shared.py", "run_shared.py", "audit_shared.py", "tests/test_shared.py")
UNIT = 10**6
sys.path.insert(0, str(TRIGGER))
import run_trigger as prior
from run_trigger import digest, encode, need, read
sys.path.pop(0)


def bind(plan):
    need(digest(RECEIPT) == plan["trigger_receipt_sha256"], "pinned trigger receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and not receipt["primary"]["criterion_met"], "accepted trigger comparison")
    for name, pin in receipt["files_sha256"].items():
        need(digest(OWNER / name) == pin, f"unchanged trigger evidence {name}")
    inherited = read(TRIGGER / "protocol.json")
    prior.frozen(inherited, receipt["freeze_sha256"])
    model, _ = prior.bind(inherited)
    earlier = read(TRIGGER / "results/study.json")
    need(earlier["freeze_sha256"] == receipt["freeze_sha256"], "same measured test scope")
    return inherited, model, earlier


def study(plan, bound, pin):
    inherited, source, earlier = bound
    model = prior.RoomModel(inherited, source)
    margins = tuple(Q(s) * UNIT for s in inherited["margins_K"])
    grid = list(weights(plan))
    scores = {}
    for year in ("year1", "year2"):
        rows, calendars, _, _ = model.period(year)
        control = earlier["scores"][year]
        roster = sha256(encode([t.isoformat() for t in rows])).hexdigest()
        hourly = prior.stats_for(rows, rows, model.rooms)
        n = len(rows)
        need(control["pairs"] == n and control["issue_sha256"] == roster and
             encode(hourly) == encode(control["hourly"]), "same parent clock and hourly comparator")
        phases = {}
        for phase, calendar in calendars.items():
            positions = list(chain.from_iterable(calendar))
            need(len(set(positions)) == len(positions) and set(rows) <= set(positions) and
                 len(calendar) == control["phases"][str(phase)]["blocks"], "same shared-request budget and cohort")
            cases = {}
            for label in plan["margin_factors"]:
                factor = Q(label)
                limits = tuple((hourly[room]["p95_K"] * UNIT + margins[1] * factor) for room in model.rooms)
                cap = tuple(chain.from_iterable(
                    ((hourly[room]["MAE_K"] * UNIT + margins[0] * factor) * n, n - (95 * n + 99) // 100)
                    for room in model.rooms))
                need(all(Q(v).denominator == 1 for v in (*cap, *limits)), "whole microkelvin and count limits")
                cap, limits = tuple(map(int, cap)), tuple(map(int, limits))
                costs = action_costs(rows, calendar, limits)
                outcome = certificate(costs, cap, grid)
                if outcome["status"] == "witness":
                    times = [block[int(digit)] for block, digit in zip(calendar, outcome["choices"], strict=True)]
                    card = prior.action_stats(rows, times, model.rooms)
                    need(all(air[k] <= hourly[room][k] + factor * Q(m)
                             for room, air in card["rooms"].items()
                             for k, m in zip(("MAE_K", "p95_K"), inherited["margins_K"], strict=True)),
                         "one full shared witness passes all four original metrics")
                    outcome["schedule"] = card
                cases[label] = {"absolute_cutoffs_uK": limits, "coordinate_budgets": cap, **outcome}
            phases[str(phase)] = {"blocks": len(calendar), "by_factor": cases}
        scores[year] = {"pairs": n, "issue_sha256": roster, "hourly": hourly, "phases": phases}

    by_factor = {f: [d["by_factor"][f]["status"] for by_year in scores.values() for d in by_year["phases"].values()]
                 for f in plan["margin_factors"]}
    attained = [f for f, results in by_factor.items() if all(s == "witness" for s in results)]
    refuted = [f for f, results in by_factor.items() if "refuted" in results]
    primary = {"original_margins_all_calendars_witnessed": "1" in attained,
               "smallest_all_calendar_witnessed_factor": min(attained, key=Q, default=None),
               "largest_factor_refuted_in_any_calendar": max(refuted, key=Q, default=None)}
    return {"study": plan["study"], "freeze_sha256": pin, "room_order": model.rooms,
            "score_constraints": ["absolute_error_sum_uK", "p95_exceedance_count"] * len(model.rooms),
            "scores": scores, "primary": primary}


def manifest(plan):
    return {"study": plan["study"], "before_first_shared_schedule_search": True,
            "files_sha256": {f: digest(HERE / f) for f in FILES}}


def frozen(plan, pin):
    path = HERE / "freeze.json"
    need(pin == digest(path) and read(path) == manifest(plan), "external pin and unchanged shared method")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    source = bind(plan)

    def save(path, value):
        data = encode(value)
        if args.action == "replay":
            need(path.read_bytes() == data, f"byte-identical {path.name}")
        else:
            with path.open("xb") as handle:
                handle.write(data)

    if args.action == "freeze":
        path = HERE / "freeze.json"
        save(path, manifest(plan))
        print(digest(path))
        return
    pin = args.freeze_sha256
    frozen(plan, pin)
    directory = HERE / "results"
    if args.action == "capture":
        directory.mkdir()
    save(directory / "first-attempt.json", {"freeze_sha256": pin, "exclusive": True})
    result = directory / "study.json"
    save(result, study(plan, source, pin))
    print(json.dumps({"status": "PASS", "study_sha256": digest(result)}))


if __name__ == "__main__":
    main()
