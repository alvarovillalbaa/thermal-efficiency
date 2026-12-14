"""Independently check archived error budgets and elapsed-time certificates."""

import argparse
from bisect import bisect_left
from datetime import datetime, timedelta
from fractions import Fraction as Q
from hashlib import sha256
from itertools import pairwise, product
from math import ceil, floor

from run_spacing import admit, bind, encode, need, recorded
from audit_topup import SCALE, score, statistics
from risk_policy import requests


def independent_budgets(rows, baseline, rooms, hourly, margins):
    selected = set(baseline)
    times = sorted(rows.keys() - selected)
    required, axes = [], []
    n = len(rows)
    for index, room in enumerate(rooms):
        threshold = (hourly[room]["p95_K"] + margins[1]) * SCALE
        series = [abs(pair[int(t in selected)][index]) for t, pair in rows.items()]
        required += [sum(series) - floor((hourly[room]["MAE_K"] + margins[0]) * n * SCALE),
                     sum(e > threshold for e in series) - (n - ceil(Q(95, 100) * n))]
        errors = [(abs(rows[t][0][index]), abs(rows[t][1][index])) for t in times]
        axes += [[u - v for u, v in errors], [int(u > threshold) - int(v > threshold) for u, v in errors]]
    return times, list(zip(*axes, strict=True)), required


def suffix_max(times, values, gap):
    best = [0] * (len(times) + 1)
    for i in range(len(times) - 1, -1, -1):
        right = bisect_left(times, times[i] + gap, i + 1)
        best[i] = max(best[i + 1], values[i] + best[right])
    return best[0]


def verify_trial(trial, hours, times, gains, needed, source, weights):
    rows, baseline, rooms, hourly, margins = source
    gap = timedelta(hours=hours)
    status = trial["status"]
    if status == "feasible":
        asked = [datetime.fromisoformat(t) for t in trial["extra_issues"]]
        need(asked == sorted(set(asked)) and set(asked) <= set(times) and
             all(b - a >= gap for a, b in pairwise(asked)), "valid elapsed gap and added issue roster")
        card = score(rows, sorted([*baseline, *asked]), rooms, hourly, margins)
        need(all(card["within_both_limits"].values()), "all original room error limits satisfied")
    elif status == "excluded":
        vector = tuple(trial["weights"])
        need(vector in weights and all(type(x) is int and x >= 0 for x in vector) and any(vector),
             "registered nonnegative support weights")
        values = [sum(a * b for a, b in zip(vector, gain, strict=True)) for gain in gains]
        target = sum(a * b for a, b in zip(vector, needed, strict=True))
        need(suffix_max(times, values, gap) == trial["maximum_weighted_gain"]
             < trial["required_weighted_gain"] == target, "independent weighted maximum excludes every schedule")
    else:
        need(status == "unresolved" and trial["weight_trials"] == len(weights), "retained unresolved weighting trial")
    return status


def audit(plan, model, margins, tree, prior, study, pin):
    expected = {"year1/0", "year1/1", "year2/0", "year2/1"}
    need(study["study"] == plan["study"] and study["freeze_sha256"] == pin and
         set(study["calendars"]) == expected, "registered spacing calendars")
    weights = {tuple(int(i == j) for j in range(4)) for i in range(4)}
    weights.update((a, c, b, d) for (a, b), c, d in product(
        plan["mae_weight_pairs"], plan["tail_weight_uK"], plan["tail_weight_uK"]))
    counts = {status: 0 for status in ("feasible", "excluded", "unresolved")}
    bounds = {}
    for year in ("year1", "year2"):
        rows, calendars, _, _ = model.period(year)
        hourly = {room: statistics([pair[1][i] for pair in rows.values()]) for i, room in enumerate(model.rooms)}
        identity = sha256(encode([t.isoformat() for t in rows])).hexdigest()
        parent = prior["scores"][year]
        need(identity == parent["issue_sha256"] and encode(hourly) == encode(parent["hourly"]),
             "independent hourly reference scores")
        for phase, calendar in calendars.items():
            key = f"{year}/{phase}"
            card = study["calendars"][key]
            baseline = list(requests(calendar, model.tapes[year], tree))
            source = rows, baseline, model.rooms, hourly, margins
            need(encode(score(*source)) == encode(parent["phases"][str(phase)]["baseline"]),
                 "same baseline scores and schedule")
            times, gains, needed = independent_budgets(*source)
            need(card["required_gain"] == needed and card["issue_sha256"] == identity
                 and card["candidate_extra_issues"] == len(times) and card["scored_issues"] == len(rows),
                 "same four independently reconstructed deficits")
            trials = {}
            for label, trial in card["trials"].items():
                h = int(label)
                need(h >= 1 and str(h) == label, "positive integer UTC spacing")
                status = verify_trial(trial, h, times, gains, needed, source, weights)
                trials[h] = status
                counts[status] += 1
            refs = plan["reference_spacings_utc_h"]
            need(set(refs) <= set(trials), "both hard-spacing references")
            if card["status"] == "unbounded_spacing":
                need(all(x <= 0 for x in needed) and set(trials) == set(refs)
                     and all(not t["extra_issues"] for t in card["trials"].values()), "empty addition schedule")
                bounds[key] = None
                continue
            horizon = (times[-1] - times[0]) // timedelta(hours=1) + 1
            lo = max(h for h, status in trials.items() if status == "feasible")
            hi = min(h for h, status in trials.items() if status == "excluded")
            need(card["status"] == "bracketed" and trials.get(1) == "feasible"
                 and trials.get(horizon) == "excluded" and lo < hi
                 and len(trials) <= len(refs) + 2 + plan["maximum_inverse_probes"]
                 and card["largest_feasible_h"] == lo and card["first_excluded_h"] == hi
                 and card["exact"] is (lo + 1 == hi), "monotone bracket and exactness")
            bounds[key] = [lo, hi]
    return {"status": "PASS", "calendars": len(bounds), "spacing_endpoints_h": bounds, "verified_trials": counts,
            "exact_finite_calendars": sum(a is not None and a[1] == a[0] + 1 for a in bounds.values())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    *inputs, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    result = recorded(marker, args.study_sha256)
    value = audit(*inputs, result, args.freeze_sha256)
    print(encode(value | {"study_sha256": args.study_sha256}).decode(), end="")
