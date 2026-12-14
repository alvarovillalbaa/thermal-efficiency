"""Validate every interval using literal frozen forecasts at its two endpoints."""

import argparse
from collections import Counter
from datetime import datetime, timedelta
from fractions import Fraction as Q
from functools import lru_cache
from hashlib import sha256
from itertools import pairwise
from math import ceil, floor

from run_bias import admit, bind, encode, need, parent, recorded
from audit_robust import statistics


def literal_series(model, year, rows):
    table = model.radiant.table(model.radiant_plan, year)
    lo, hi = model.limits
    screened = {}
    for issue in rows:
        v = table.get(issue - model.offset, (None,) * len(model.rooms))
        screened[issue] = tuple(round(x * 10**6) if x is not None and lo <= x <= hi else None for x in v)

    @lru_cache(maxsize=96)
    def forecasts(shift):
        panels = {}
        for t, value in screened.items():
            tape = model.tapes[year][t]
            history = tuple(start if x is None else x + shift for start, x in zip(tape.start, value, strict=True))
            prediction = model.forecast(tape._replace(history=history), model.card, Q(1), 1, model.coefficients)
            error = tuple(abs(v - u) if x is not None else abs(rows[t][0][i])
                          for i, (v, u, x) in enumerate(zip(prediction, tape.target, value, strict=True)))
            panels[t] = error
        return panels

    return screened, forecasts


def costs(left, right, fixed, threshold):
    count = len(left)
    lower_sum, upper_sum = sum(left), sum(right)
    absolute = sum(max(a, b) for a, b in zip(left, right, strict=True))
    tail = sum(a > threshold or b > threshold for a, b in zip(left, right, strict=True))
    return fixed[0] + min(absolute, max(lower_sum, upper_sum) + count), fixed[1] + tail


def check_cover(cover, errors, fixed, cutoff, budgets, maximum):
    first = cover["first_failed_magnitude_uK"]
    need(first is None or type(first) is int and 0 < first <= maximum, "valid first failing magnitude")
    stop = maximum + 1 if first is None else first
    next_index = 0
    for a, b, slack in cover["safe_intervals"]:
        need(type(a) is type(b) is int and a == next_index <= b < stop, "contiguous complete integer bias cover")
        bound = costs(errors(a), errors(b), fixed, cutoff)
        need(slack == [m - v for m, v in zip(budgets, bound, strict=True)]
             and min(slack) >= 0, "verified literal endpoint bound")
        next_index = b + 1
    need(next_index == stop, "no missing passing bias")
    if first is None:
        need(cover["failing_slack"] is None, "no failed magnitude inside tested ceiling")
    else:
        literal = errors(first)
        slack = [budgets[0] - fixed[0] - sum(literal),
                 budgets[1] - fixed[1] - sum(x > cutoff for x in literal)]
        need(cover["failing_slack"] == slack and min(slack) < 0, "literal first failing forecast budget")
    return stop


def audit(plan, model, margins, tree, accepted, schedules, output, pin):
    year, phase = plan["calendar"].split("/")
    rows, calendars, _, _ = model.period(year)
    baseline = set(parent.parent.requests(calendars[int(phase)], model.tapes[year], tree))
    issue_pin = sha256(encode([t.isoformat() for t in rows])).hexdigest()
    maximum = plan["maximum_bias_uK"]
    need(len(rows) == output["scored_issues"] == 3232 and output["issue_sha256"] == accepted["issue_sha256"] == issue_pin
         and output["calendar"] == plan["calendar"] and output["freeze_sha256"] == pin
         and output["study"] == plan["study"] and output["maximum_bias_uK"] == maximum
         and output["schedules"].keys() == schedules.keys(), "same archive and complete schedules")
    need(model.card["memory"] and not model.card["exchange"] and len(model.rooms) == 2,
         "two uncoupled radiant inputs in the frozen one-step forecast")
    screened, series = literal_series(model, year, rows)
    nominal = series(0)
    need(all(tuple(map(abs, values[1])) == nominal[t] for t, values in rows.items()), "literal archive prediction at zero")
    counts = Counter()
    for label, (spacing, raw, independent) in schedules.items():
        card = output["schedules"][label]
        extra = [datetime.fromisoformat(t) for t in raw]
        need(extra == sorted(set(extra)) and set(extra).isdisjoint(baseline) and set(extra) <= rows.keys()
             and all(b - a >= timedelta(hours=spacing) for a, b in pairwise(extra))
             and card["minimum_spacing_h"] == spacing and card["added_reads"] == len(extra)
             and card["fixed_independent_radius_uK"] == independent
             and card["rooms"].keys() == set(model.rooms), "exact schedule and room identity")
        selected = baseline | set(extra)
        starts = []
        for i, room in enumerate(model.rooms):
            stats = statistics([v[1][i] for v in rows.values()])
            cutoff = (stats["p95_K"] + margins[1]) * 10**6
            budgets = (floor((stats["MAE_K"] + margins[0]) * len(rows) * 10**6),
                       len(rows) - ceil(Q(95, 100) * len(rows)))
            active = [t for t in rows if t in selected and screened[t][i] is not None]
            inactive = [abs(rows[t][0][i]) for t in rows if t not in selected or screened[t][i] is None]
            fixed = sum(inactive), sum(v > cutoff for v in inactive)
            claim = card["rooms"][room]
            need(claim["affected_reads"] == len(active) and claim["directions"].keys() == {"negative", "positive"},
                 "complete signed-room coverage")

            def readings(offset):
                table = series(offset)
                return [table[t][i] for t in active]

            for name, sign in (("negative", -1), ("positive", 1)):
                record = claim["directions"][name]
                first = check_cover(record, lambda x: readings(sign * x), fixed, cutoff, budgets, maximum)
                starts.append((first, room, name))
                counts["passing_intervals_checked"] += len(record["safe_intervals"])
                counts["signed_room_limits_checked"] += 1
        centered = min(starts)[0] - 1
        need(card["constant_bias_radius_uK"] == centered and card["limiting_cases"] == [
            [r, d] for first, r, d in sorted(starts) if first <= maximum and first == centered + 1
        ], "exact common bias limit and limiting cases")
        counts["fixed_schedules_checked"] += 1
    return {"status": "PASS", "scored_issues": len(rows), "literal_forecast_offset_panels": series.cache_info().misses,
            **counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    *inputs, freeze = bind()
    result = recorded(admit(freeze, args.freeze_sha256), args.study_sha256)
    checked = audit(*inputs, result, args.freeze_sha256)
    print(encode(checked | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
