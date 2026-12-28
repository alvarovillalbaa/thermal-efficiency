"""Audit all integer bias covers with rational arithmetic and literal probes."""

import argparse
from collections import Counter
from datetime import datetime, timedelta
from fractions import Fraction as Q
from functools import lru_cache
from hashlib import sha256
from itertools import pairwise
from math import ceil, floor

from run_mixed import SIGNS, admit, affine_readings, bind, encode, need, parent, recorded
from audit_bias import literal_series, statistics


def literal_cost(values, fixed, cutoff):
    return fixed[0] + sum(values), fixed[1] + sum(v > cutoff for v in values)


def check_cover(record, make_errors, fixed, cutoff, budgets, through, counts):
    first = record["first_failure_uK"]
    need(first is None or type(first) is int and 0 <= first <= through, "valid first failure")
    stop = through + 1 if first is None else first
    position = 0
    for a, b, slack in record["passing"]:
        need(type(a) is type(b) is int and a == position <= b < stop, "contiguous passing cover")
        low, high = make_errors(a), make_errors(b)
        if a == b:
            errors, tail = literal_cost(low, fixed, cutoff)
        else:
            rectangles = [max(a, b) for a, b in zip(low, high, strict=True)]
            errors = fixed[0] + min(sum(rectangles), max(sum(low), sum(high)) + len(low))
            tail = fixed[1] + sum(v > cutoff for v in rectangles)
        need(slack == [budgets[0] - errors, budgets[1] - tail] and min(slack) >= 0, "valid certified rectangle segment")
        counts["passing_segments_checked"] += 1
        position = b + 1
    need(position == stop, "complete strict pass prefix")
    if first is None:
        need(record["failure_slack"] is None, "no failure in the passing cover")
    else:
        errors, tail = literal_cost(make_errors(first), fixed, cutoff)
        slack = [budgets[0] - errors, budgets[1] - tail]
        need(min(slack) < 0 and record["failure_slack"] == slack, "attaining mixed-error failure")
        counts["failing_points_checked"] += 1
    counts["signed_room_covers_checked"] += 1
    return first


def audit(plan, model, margins, tree, accepted, schedules, prior, saved, pin):
    year, phase = plan["calendar"].split("/")
    rows, calendars, _, _ = model.period(year)
    baseline = set(parent.parent.parent.requests(calendars[int(phase)], model.tapes[year], tree))
    issue_pin = sha256(encode([t.isoformat() for t in rows])).hexdigest()
    need(saved["study"] == plan["study"] and saved["freeze_sha256"] == pin and saved["calendar"] == plan["calendar"]
         and len(rows) == saved["scored_issues"] == 3232 and saved["issue_sha256"] == accepted["issue_sha256"] == issue_pin
         and saved["schedules"].keys() == schedules.keys(), "same original calendar and schedules")
    need(model.card["memory"] and not model.card["exchange"] and len(model.rooms) == 2,
         "one local radiant reading per room and issue")
    affines = affine_readings(model, year, rows)
    screened, literal = literal_series(model, year, rows)
    counts = Counter()
    for label, (spacing, extra, jitter_limit) in schedules.items():
        extras = [datetime.fromisoformat(t) for t in extra]
        need(extras == sorted(set(extras)) and not set(extras) & baseline and set(extras) <= rows.keys()
             and all(b - a >= timedelta(hours=spacing) for a, b in pairwise(extras)), "unchanged spaced schedule")
        selected = baseline | set(extras)
        per_room = {}
        for i, room in enumerate(model.rooms):
            stats = statistics([v[1][i] for v in rows.values()])
            cutoff = (stats["p95_K"] + margins[1]) * 10**6
            budgets = (floor((stats["MAE_K"] + margins[0]) * len(rows) * 10**6),
                       len(rows) - ceil(Q(95, 100) * len(rows)))
            active = [t for t in rows if t in selected and screened[t][i] is not None]
            omitted = [abs(rows[t][0][i]) for t in rows if t not in selected or screened[t][i] is None]
            fixed = sum(omitted), sum(v > cutoff for v in omitted)
            need(all(affines[t][i] is not None for t in active), "independent screening admits the same reads")
            per_room[room] = (i, active, fixed, cutoff, budgets)
        card = saved["schedules"][label]
        need(card["added_reads"] == len(extras) and card["minimum_spacing_h"] == spacing
             and card["inherited_independent_radius_uK"] == jitter_limit
             and card["affected_by_room"] == {room: len(v[1]) for room, v in per_room.items()},
             "same admitted input support")
        frontier = card["frontier"]
        need([item["jitter_uK"] for item in frontier] == list(range(jitter_limit + 2)), "complete jitter lattice")
        prior_limit = prior["schedules"][label]["constant_bias_radius_uK"]
        last = prior_limit
        for item in frontier:
            jitter, through = item["jitter_uK"], item["search_through_magnitude_uK"]
            need(through == min(last + 1, prior_limit + 1 - jitter)
                 and item["directions"].keys() == per_room.keys(), "exact nested search scope")
            fails = []
            for room, directions in item["directions"].items():
                i, active, fixed, cutoff, budgets = per_room[room]
                terms = [affines[t][i] for t in active]
                need(set(directions) == set(SIGNS), "both signs")

                @lru_cache(maxsize=32)
                def errors(signed_bias):
                    return [max(abs(base + round(Q(raw + rate * (signed_bias + d), scale)))
                                for d in (-jitter, jitter))
                            for raw, scale, rate, base in terms]

                for side, sign in SIGNS.items():
                    first = check_cover(directions[side], lambda q: errors(sign * q), fixed, cutoff, budgets, through, counts)
                    if first is not None:
                        fails.append((first, room, side))
            smallest = min(n for n, _, _ in fails)
            limiting = [[room, side] for n, room, side in sorted(fails) if n == smallest]
            limit = smallest - 1 if smallest else None
            need(item["max_centered_bias_uK"] == limit and item["limiting_room_and_sign"] == limiting
                 and (limit is None) == (jitter == jitter_limit + 1)
                 and (jitter != 0 or limit == prior_limit), "exact mixed boundary and both inherited axes")
            if jitter in plan["audit_literal_jitter_uK"]:
                for room, side in limiting:
                    i, active, fixed, cutoff, budgets = per_room[room]
                    for magnitude in sorted({max(0, smallest - 1), smallest}):
                        signed = SIGNS[side] * magnitude
                        minus, plus = literal(signed - jitter), literal(signed + jitter)
                        values = [max(minus[t][i], plus[t][i]) for t in active]
                        costs = literal_cost(values, fixed, cutoff)
                        need(all(c <= b for c, b in zip(costs, budgets, strict=True)) == (magnitude < smallest),
                             "literal forecast verifies passing and failing mixed endpoints")
                        if magnitude == smallest:
                            saved_slack = item["directions"][room][side]["failure_slack"]
                            need(saved_slack == [b - c for b, c in zip(budgets, costs, strict=True)],
                                 "literal failing forecast metric")
                        counts["literal_limit_points_checked"] += 1
            last = limit
            counts["jitter_levels_checked"] += 1
        counts["schedules_checked"] += 1
    return {"status": "PASS", "scored_issues": len(rows), "literal_offset_panels": literal.cache_info().misses, **counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    *context, freeze = bind()
    saved = recorded(admit(freeze, args.freeze_sha256), args.study_sha256)
    print(encode(audit(*context, saved, args.freeze_sha256) | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
