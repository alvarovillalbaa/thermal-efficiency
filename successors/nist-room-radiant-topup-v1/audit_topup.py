"""Independently account for request timing, error ranks, and hindsight bounds."""

import argparse
from datetime import datetime, timedelta
from fractions import Fraction as Q
from hashlib import sha256
from heapq import nlargest
import json
from math import ceil, floor

from run_topup import HERE, bind, check_freeze, digest, encode, need, read
from risk_policy import requests


SCALE = 1_000_000
ONE_HOUR = timedelta(hours=1)
CONTROL = {"mode": "available_drivers", "threshold_mK": 0}


def statistics(values):
    magnitude = sorted(map(abs, values))
    n = len(values)
    return {"MAE_K": Q(sum(magnitude), n * SCALE), "bias_K": Q(sum(values), n * SCALE),
            "p95_K": Q(magnitude[ceil(Q(95, 100) * n) - 1], SCALE)}


def score(rows, actions, rooms, hourly, margins):
    selected = set(actions)
    need(len(actions) == len(selected) and actions == sorted(actions), "unique chronological requests")
    metrics = {room: statistics([pair[int(t in selected)][i] for t, pair in rows.items()])
               for i, room in enumerate(rooms)}
    penalties = {r: {k: s[k] - hourly[r][k] for k in ("MAE_K", "p95_K")} for r, s in metrics.items()}
    return {"action": {"calendar_requests": len(actions), "requests_on_scored_issues": len(selected & rows.keys()),
                       "request_sha256": sha256("".join(t.isoformat() + "\n" for t in actions).encode()).hexdigest(),
                       "rooms": metrics},
            "penalty_K": penalties,
            "within_both_limits": {r: g["MAE_K"] <= margins[0] and g["p95_K"] <= margins[1]
                                   for r, g in penalties.items()}}


def walk(calendar, baseline, tape, risk, sample, card, rate):
    requests_seen = set(baseline)
    extras, last, block_at = [], None, {}
    for number, slots in enumerate(calendar, 1):
        block_at.update(dict.fromkeys(slots, number))
    mode, threshold = card["mode"], card["threshold_mK"] * 1000
    for t in sorted(block_at):
        if t not in requests_seen:
            if t not in tape or len(extras) >= floor(rate * block_at[t]):
                continue
            value = 0
            if mode == "gap_disagreement":
                value = risk(t, last)
            elif mode == "air_ramp":
                previous = t - ONE_HOUR
                value = (max(abs(tape[t].start[i] - tape[previous].start[i]) for i in range(2))
                         if previous in tape else None)
            if value is None or value < threshold:
                continue
            extras.append(t)
        observed = sample(t)
        if observed is not None:
            last = t, observed
    return extras


def strategy(rows, calendar, baseline, tape, risk, sample, card, rate, rooms, hourly, margins):
    extra = walk(calendar, baseline, tape, risk, sample, card, rate)
    scored = score(rows, sorted([*baseline, *extra]), rooms, hourly, margins)
    return scored | {"extra_requests": len(extra), "extra_on_scored_issues": len(set(extra) & rows.keys()),
                     "quota_cap": floor(rate * len(calendar))}


def check_oracle(rows, baseline, rooms, hourly, margins, oracle):
    reserved = set(baseline)
    missed = rows.keys() - reserved
    extra = [datetime.fromisoformat(t) for t in oracle["extra_issues"]]
    need(set(extra) <= missed and extra == sorted(set(extra)), "valid additions-only hindsight witness")
    witness = score(rows, sorted([*baseline, *extra]), rooms, hourly, margins)
    need(encode(witness) == encode(oracle["witness"]) and all(witness["within_both_limits"].values()),
         "independently scored hindsight witness meets all limits")

    limits, costs, axes = [], [], []
    n = len(rows)
    for i, room in enumerate(rooms):
        threshold = (hourly[room]["p95_K"] + margins[1]) * SCALE
        limits += [floor((hourly[room]["MAE_K"] + margins[0]) * n * SCALE), n - ceil(Q(95, 100) * n)]
        errors = [abs(pair[int(t in reserved)][i]) for t, pair in rows.items()]
        costs += [sum(errors), sum(e > threshold for e in errors)]
        pairs = [(abs(rows[t][0][i]), abs(rows[t][1][i])) for t in missed]
        axes += [[old - new for old, new in pairs],
                 [int(old > threshold) - int(new > threshold) for old, new in pairs]]
    need(limits == oracle["ceilings"] and costs == oracle["baseline_costs"], "independent integer error budgets")
    bounds = oracle["coordinate_lower_bounds"]
    for axis, n_reads in enumerate(bounds):
        deficit = costs[axis] - limits[axis]
        improvements = nlargest(n_reads, axes[axis])
        if deficit <= 0:
            need(n_reads == 0, "satisfied coordinate requires no additions")
        else:
            need(n_reads > 0 and len(improvements) == n_reads and sum(improvements[:-1]) < deficit
                 <= sum(improvements), "tight one-coordinate lower bound")
    need(len(bounds) == len(axes) and max(bounds) == oracle["lower_bound"] <= len(extra)
         and oracle["exact_minimum"] == (max(bounds) == len(extra)), "valid joint minimum certificate")
    return len(extra)


def audit(plan, model, margins, tree, prior, choice, outcome):
    tape = model.tapes["train"]
    rows, calendars, risk, sample = model.period("train")
    cut = datetime.fromisoformat(plan["validation_start"])
    phases = {}
    for phase, timeline in calendars.items():
        timeline = [block for block in timeline if block[0] >= cut]
        times = {t for block in timeline for t in block}
        data = {t: pair for t, pair in rows.items() if t in times}
        hourly = {r: statistics([p[1][i] for p in data.values()]) for i, r in enumerate(model.rooms)}
        phases[str(phase)] = data, timeline, list(requests(timeline, tape, tree)), hourly

    need({p: len(s[0]) for p, s in phases.items()} == choice["validation_issues"], "same validation cohort")
    expected_cards = [CONTROL]
    expected_cards.extend({"mode": mode, "threshold_mK": cut}
                          for mode in ("gap_disagreement", "air_ramp") for cut in plan["score_thresholds_mK"])
    quotas = plan["budget_fractions_per_two_hour_block"]
    need(set(choice["by_quota"]) == set(quotas), "complete budget grid")
    for rate in quotas:
        group = choice["by_quota"][rate]
        need([trial["card"] for trial in group["trials"]] == expected_cards, "complete validation cards")
        ranks = []
        for trial in group["trials"]:
            panels = {p: strategy(data, schedule, base, tape, risk, sample, trial["card"], Q(rate), model.rooms,
                                  hr, margins) for p, (data, schedule, base, hr) in phases.items()}
            need(encode(panels) == encode(trial["panels"]), "exact independently scored validation")
            margins_used, maes, spend = [], [], 0
            for panel in panels.values():
                spend += panel["extra_requests"]
                for room in model.rooms:
                    gaps = panel["penalty_K"][room]
                    margins_used.extend((gaps["MAE_K"] / margins[0], gaps["p95_K"] / margins[1]))
                    maes.append(panel["action"]["rooms"][room]["MAE_K"])
            rank = (max(margins_used), sum(maes), spend)
            need(encode(rank) == encode(trial["rank"]), "exact validation rank")
            ranks.append(rank)
        best = min(range(len(ranks)), key=ranks.__getitem__)
        need(group["selected"] == expected_cards[best], "December-only choice")

    minima, counts = {}, {}
    need(set(outcome["scores"]) == {"year1", "year2"}, "both test years")
    for year in ("year1", "year2"):
        rows, schedules, risk, sample = model.period(year)
        stored = outcome["scores"][year]
        tape = model.tapes[year]
        hourly = {r: statistics([p[1][i] for p in rows.values()]) for i, r in enumerate(model.rooms)}
        issue_pin = sha256(encode([t.isoformat() for t in rows])).hexdigest()
        need(encode(hourly) == encode(stored["hourly"]) and len(rows) == stored["issues"]
             and issue_pin == stored["issue_sha256"] == prior["scores"][year]["issue_sha256"]
             and set(stored["phases"]) == {"0", "1"}, "matched test cohorts and controls")
        for phase, calendar in schedules.items():
            panel = stored["phases"][str(phase)]
            baseline = list(requests(calendar, tape, tree))
            original = score(rows, baseline, model.rooms, hourly, margins)
            need(panel["blocks"] == len(calendar) and encode(original) == encode(panel["baseline"])
                 and set(panel["causal"]) == set(quotas), "preserved frozen test baseline and budget grid")
            key = f"{year}/{phase}"
            minima[key] = check_oracle(rows, baseline, model.rooms, hourly, margins, panel["hindsight"])
            counts[key] = panel["hindsight"]["exact_minimum"]
            for rate in quotas:
                by_policy = {"selected": choice["by_quota"][rate]["selected"], "uniform": CONTROL}
                for label, card in by_policy.items():
                    evaluated = strategy(rows, calendar, baseline, tape, risk, sample, card, Q(rate),
                                         model.rooms, hourly, margins)
                    need(encode(evaluated) == encode(panel["causal"][rate][label]),
                         "exact causal test scores and chronological request count")
    return {"status": "PASS", "exact_certified_calendars": sum(counts.values()),
            "hindsight_witness_sizes": minima, "independent_lower_bounds": 4 * len(minima),
            "validation_strategy_pairs": len(expected_cards) * len(quotas) * len(phases),
            "causal_test_strategies": len(minima) * len(quotas) * 2}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    check_freeze(plan, args.freeze_sha256)
    folder = HERE / "results"
    path = folder / "study.json"
    need(digest(path) == args.study_sha256, "pinned first result")
    outcome = read(path)
    choice_path = folder / "calibration.json"
    choice = read(choice_path)
    need(read(folder / "first-attempt.json") == {"exclusive": True, "freeze_sha256": args.freeze_sha256}
         and outcome["selection_sha256"] == digest(choice_path)
         and outcome["freeze_sha256"] == choice["freeze_sha256"] == args.freeze_sha256
         and outcome["study"] == choice["study"] == plan["study"], "bound first capture and calibration")
    model, margins, tree, prior = bind(plan)
    print(json.dumps(audit(plan, model, margins, tree, prior, choice, outcome), sort_keys=True))


if __name__ == "__main__":
    main()
