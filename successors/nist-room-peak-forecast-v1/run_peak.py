"""Compare causal scores for the maximum of twelve hourly room departures."""

import argparse
from collections import defaultdict
from datetime import datetime, timedelta
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import sys
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PATH_STUDY = HERE.with_name("nist-room-path-gate-v1")
sys.path.insert(0, str(PATH_STUDY))
import run_path as parent
from run_path import claim, cutoff, digest, encode, load, require

RECEIPT = OWNER / "docs/results/2026/11-28/nist-room-path-gate-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("README.md", "protocol.json", "run_peak.py", "audit_peak.py", "tests/test_peak.py")
FEATURES = ("external_gradient_K", "power_kW", "supply_minus_return_K")
ARMS = ("endpoint", "multi_lead", "direct_peak")
HOUR = timedelta(hours=1)


class Case(NamedTuple):
    room: str
    finish: datetime
    stale: Q
    inputs: tuple[Q, ...]
    changes: tuple[Q, ...]


def bind():
    plan = load(HERE / "protocol.json")
    require(digest(RECEIPT) == plan["path_receipt_sha256"], "pinned path-gate receipt")
    evidence = load(RECEIPT)
    require(evidence["status"] == "PASS" and all(digest(OWNER / path) == pin
            for path, pin in evidence["files_sha256"].items()), "unchanged accepted path-gate evidence")
    previous, original, bands, upstream, previous_freeze = parent.bind()
    previous_marker = parent.admit(previous_freeze, digest(PATH_STUDY / "freeze.json"))
    previous_result = str(PATH_STUDY.relative_to(OWNER) / "results/study.json")
    prior = parent.recorded(previous_marker, evidence["files_sha256"][previous_result])
    require(plan["horizon_hours"] == previous["horizon_hours"] == 12
            and plan["daily_error_budget"] == previous["daily_error_budget"]
            and plan["excursion_K"] == previous["excursion_K"]
            and plan["fixed_forecast_leads_hours"] == [1, 3, 6, 12]
            and plan["extra_delay_hours"] == original["forecast_delay_extra_hours"] == 1
            and tuple(plan["scores"]) == ARMS, "same experiment and declared peak scores")
    freeze = {"study": plan["study"], "path_receipt_sha256": plan["path_receipt_sha256"],
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return (plan, original, bands, upstream, prior), freeze


def extract(bound):
    plan, original, bands, upstream, previous = bound
    transfer, source_plan, archived = upstream
    earlier_plan, fitted = transfer.bind(source_plan)
    source2 = transfer.bodies(source_plan)
    horizon, design, _, _, stamps1, edges1, bounds1 = transfer.source(earlier_plan)
    scorer, design2, prior, source1, fields, reader, _ = horizon.bind(design)
    stamps2, edges2, bounds2, _ = transfer.year2(source_plan, horizon, design2, prior, fields, source2, reader, scorer)
    lead, delay = plan["horizon_hours"], plan["extra_delay_hours"]
    history = max(source_plan["extra_delay_hours"])
    train, groups = {}, {}
    for name, stamps, edges, bounds, part in (
        ("year1", stamps1, edges1, bounds1, "calibration"),
        ("year2", stamps2, edges2, bounds2, "full_transfer"),
    ):
        known = previous["scores"][part]["daily"]
        days = defaultdict(list)
        for room, series in edges.items():
            roster, disposition, pin = transfer.admitted(stamps, series, bounds, history, lead)
            freeze = fitted["rooms"][room][str(lead)]
            test = archived["rooms"][room][str(lead)]
            expected = ((freeze["dispositions"], freeze["issue_tape_sha256"]) if name == "year1"
                        else (test["year2_dispositions"], test["year2_issue_tape_sha256"]))
            require((disposition, pin) == expected, "same complete 12-hour issue tape")
            for phase, rows in roster.items():
                if name == "year2" and phase == "train":
                    raise ValueError("Year 2 is reserved for transfer")
                for label, chain in rows:
                    finish = label + (lead + 1) * HOUR
                    day = finish.date().isoformat()
                    if phase == "test" and day not in known:
                        continue
                    stale, features = transfer.observation(label, chain, lead, history, delay, delay)
                    case = Case(room, finish, stale, (Q(1), *(features[k] for k in FEATURES)),
                                tuple(edge.target - stale for edge in chain[history:]))
                    if phase == "train":
                        train.setdefault(room, []).append(case)
                    else:
                        days[day].append(case)
        require(set(days) == set(known), "same admitted target-day labels")
        clocks = set(product(edges, range(24)))
        for d, rows in days.items():
            require({(c.room, c.finish.hour) for c in rows} == clocks and len(rows) == len(clocks), "complete room-hours exactly once")
            days[d] = sorted(rows)
        groups[part] = dict(days)
    first_calibration_issue = min(row.finish - lead * HOUR for day in groups["calibration"].values() for row in day)
    require(all(max(c.finish for c in rows) < first_calibration_issue for rows in train.values()), "training ends before the first calibration issue")
    lo, hi = original["primary_transfer_target_dates"]
    groups["matched_transfer"] = {d: v for d, v in groups["full_transfer"].items() if lo <= d < hi}
    require(set(groups["matched_transfer"]) == set(previous["scores"]["matched_transfer"]["daily"])
            and bands["admission"] == previous["admission"], "matched calendar and inherited denominator")
    coefficients = {}
    for room, cards in fitted["rooms"].items():
        coefficients[room] = {}
        for h in plan["fixed_forecast_leads_hours"]:
            card = horizon.convert(cards[str(h)]["delays"][str(delay)]["fits"]["age_aware"])
            coefficients[room][h] = (card["intercept_K"], *(card["coefficients"][key] for key in FEATURES))
    columns = {"indoor": prior["indoor_columns"],
               "outdoor": dict(zip(("outside",), fields["outdoor"], strict=True)),
               "hvac": dict(zip(("power1", "power2", "return", "supply"), fields["hvac"], strict=True))}
    return train, groups, coefficients, {"year1": source1, "year2": source2}, columns


def dot(x, y):
    return sum(a * b for a, b in zip(x, y, strict=True))


def fit_peak(rows, solve):
    axes = tuple(zip(*(c.inputs for c in rows), strict=True))
    response = [max(map(abs, c.changes)) for c in rows]
    return solve([[dot(x, y) for y in axes] for x in axes], [dot(x, response) for x in axes])


def score_rows(days, coefficients, peak):
    output = {}
    for date, cases in days.items():
        items = []
        for case in cases:
            fixed = {lead: abs(dot(case.inputs, card)) for lead, card in coefficients[case.room].items()}
            direct = dot(case.inputs, peak[case.room])
            scores = {"endpoint": fixed[12], "multi_lead": max(fixed.values()), "direct_peak": max(0, direct)}
            items.append((case.room, max(map(abs, case.changes)), scores, direct < 0))
        output[date] = items
    return output


def below(score, threshold):
    return threshold is None or score < threshold


def summarize(days, limit, thresholds):
    summary = {}
    for arm, threshold in thresholds.items():
        daily = {}
        rooms = defaultdict(lambda: {"declarations": 0, "false": 0})
        total = error = negative = 0
        for date, rows in sorted(days.items()):
            accepted = wrong = 0
            for room, actual, scores, clipped in rows:
                value = scores[arm]
                declared = below(value, threshold)
                false = declared and actual > limit
                accepted += declared
                wrong += false
                rooms[room]["declarations"] += declared
                rooms[room]["false"] += false
                error += abs(value - actual)
                total += 1
                negative += clipped and arm == "direct_peak"
            daily[date] = [accepted, wrong]
        summary[arm] = {"days": len(daily), "roles": total, "declarations": sum(a for a, _ in daily.values()),
                        "false_declarations": sum(b for _, b in daily.values()),
                        "days_with_declarations": sum(a > 0 for a, _ in daily.values()),
                        "days_with_false_declarations": sum(b > 0 for _, b in daily.values()),
                        "peak_MAE_K": error / total, "negative_predictions_clipped": negative,
                        "by_room": rooms, "daily": daily}
    return summary


def regress(bound, data):
    # Reuse the pinned exact solver used by the earlier horizon study.
    transfer = bound[3][0]
    loader = transfer.module("peak_exact_regression", transfer.HVAC / "regression.py")
    return {room: fit_peak(rows, loader.solve) for room, rows in data.items()}


def compute(bound, extracted, marker):
    plan, _, _, _, previous = bound
    train, groups, coefficients, _, _ = extracted
    peak = regress(bound, train)
    limit, budget = Q(plan["excursion_K"]), Q(plan["daily_error_budget"])
    indexed = {k: score_rows(days, coefficients, peak) for k, days in groups.items()}
    thresholds = {}
    for arm in ARMS:
        minima = [min((scores[arm] for _, actual, scores, _ in rows if actual > limit), default=None)
                  for rows in indexed["calibration"].values()]
        thresholds[arm] = cutoff(minima, budget)
    require(encode(thresholds["endpoint"]) == encode(previous["calibration_thresholds"]["path"]), "same path-calibrated endpoint rank")
    active = {k: card["strict_cutoff_K"] for k, card in thresholds.items()}
    totals = {label: summarize(days, limit, active) for label, days in indexed.items()}
    for part, table in totals.items():
        known = previous["scores"][part]["daily"]
        require(table["endpoint"]["daily"] == {date: [r["path_declarations"], r["path_false_paths"]] for date, r in known.items()},
                "same endpoint decisions on all retained days")
    matched = totals["matched_transfer"]
    strict_gain = {arm: row["declarations"] > matched["endpoint"]["declarations"]
                   and row["days_with_false_declarations"] <= budget * row["days"] for arm, row in matched.items()}
    return marker | {"fit": {room: {"coefficients": peak[room], "training_roles": len(rows),
                                    "first_finish_utc": min(c.finish for c in rows).isoformat(),
                                    "last_finish_utc": max(c.finish for c in rows).isoformat()} for room, rows in train.items()},
                     "thresholds": thresholds, "scores": totals, "primary_criterion_met": strict_gain,
                     "admission": previous["admission"]}


def admit(freeze, pin):
    require(digest(FREEZE) == pin and load(FREEZE) == freeze, "externally pinned unchanged peak study")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    require(load(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned first result")
    return load(path)


def cli(actions=False):
    parser = argparse.ArgumentParser(description=__doc__)
    if actions:
        parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256", required=not actions)
    parser.add_argument("--study-sha256", required=not actions)
    return parser.parse_args()


def main():
    args = cli(actions=True)
    bound, freeze = bind()
    if args.action == "seal":
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    report = compute(bound, extract(bound), marker)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, report)
    else:
        require(path.read_bytes() == encode(report), "byte-identical peak study replay")
    print(digest(path))


if __name__ == "__main__":
    main()
