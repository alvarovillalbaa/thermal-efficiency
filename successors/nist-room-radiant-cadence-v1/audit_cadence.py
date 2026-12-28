"""Independently reconstruct schedules, carried gaps and matched room scores."""

import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import timedelta
from fractions import Fraction as Q
from functools import cache
from hashlib import sha256
import json
import sys

from run_cadence import HERE, bind, digest, drivers, encode, frozen, need, read

HOUR = timedelta(hours=1)
UNIT = 10**6


def calendars(start, stop, periods):
    hours = (stop - start) // HOUR + 1
    result = {(c, p): [] for c in periods for p in range(c)}
    for h in range(hours):
        t = start + h * HOUR
        for c in periods:
            result[c, t.hour % c].append(t)
    return result


def check_summaries(saved, penalties, plan, leads):
    expected = {}
    bounds = tuple(Q(plan[k]) for k in ("maximum_mae_penalty_K", "maximum_p95_penalty_K"))
    for lead in leads:
        for policy in ("gap_between_polls", "drivers_between_polls"):
            rows = {}
            for c in plan["cadence_hours"]:
                a, p, d = zip(*penalties[str(lead), policy, str(c)], strict=True)
                passes = all(x <= bounds[0] and y <= bounds[1] for x, y in zip(a, p, strict=True))
                rows[str(c)] = {"mae_delta_K": [min(a), max(a)], "p95_delta_K": [min(p), max(p)],
                                "max_mae_minus_drivers_K": max(d), "passes": passes}
            passing = [int(n) for n, r in rows.items() if r["passes"]]
            expected.setdefault(str(lead), {})[policy] = {"longest_passing_hours": max(passing, default=None), "by_cadence": rows}
    need(json.loads(encode(expected)) == saved, "registered all-phase cut and penalty extrema")


def audit(plan, pin, bound, stored):
    source, locked = bound
    delay, (_, rad_plan, (memory, context, _), ref), _ = source
    parent = drivers.delay
    sys.path.insert(0, str(parent.PARENT))
    from audit_radiant import decode, score
    sys.path.pop(0)
    sys.path.insert(0, str(parent.MEMORY))
    from audit import compile_model, interpolate, nearest, prediction
    sys.path.pop(0)
    sys.path.insert(0, str(drivers.HERE))
    from audit_drivers import axes, integer_card
    sys.path.pop(0)

    rooms, raw = memory.source(context)
    fits = [integer_card(locked["coefficients"][s]["drivers_only"]) for s in rooms]
    room_card = compile_model(ref["models"]["radiant"], (True, False))
    retention = Q(rad_plan["air_proxy_retention"])
    limits = rad_plan["radiant_screen_degC"]
    offset = rad_plan["origin_radiant_label_before_issue_hours"] * HOUR
    periods = plan["cadence_hours"]
    need((stored["study"], stored["freeze_sha256"]) == (plan["study"], pin)
         and set(stored["scores"]) == {"year1", "year2"}, "same study, methods and years")
    penalties = defaultdict(list)
    checks = Counter()
    for year, outputs in stored["scores"].items():
        tape = {r[0]: r for r in interpolate(raw[year], retention, rad_plan["history_hours"])}
        samples = decode(rad_plan, year)
        schedule = calendars(min(tape) - max(periods) * HOUR, max(tape), periods)
        need(set(outputs) == set(map(str, delay["horizons_hours"])), "the two forecast horizons")

        @cache
        def sensor(t, i):
            key = t - offset
            if key not in samples:
                return None, "no_source_label"
            v = samples[key][i]
            if v is None:
                return None, "missing_reading"
            if min(limits) > v or max(limits) < v:
                return None, "outside_screen"
            return nearest(v.numerator * UNIT, v.denominator), "valid"

        for label, saved in outputs.items():
            lead = int(label)
            rows = []
            for t, r in tape.items():
                span = [t + n * HOUR for n in range(-1, lead)]
                if t.month in delay["utc_months"] and tape.keys() >= set(span):
                    rows.append((r, tape[span[-1]][3]))
            ids = [r[0].isoformat() for r, _ in rows]
            need(len(ids) == saved["pairs"] and sha256(encode(ids)).hexdigest() == saved["issue_sha256"],
                 "sensor-independent scoring roster")
            need(set(saved["rooms"]) == set(rooms), "both fixed room columns")

            @cache
            def forecasts(issue, bulk):
                r = tape[issue]
                return prediction((*r[:4], bulk), room_card, Q(1), lead)

            @cache
            def fallback(issue):
                r, prev = tape[issue], tape[issue-HOUR]
                result = []
                for i, (coef, den) in enumerate(fits):
                    shift = nearest(sum(a*b for a, b in zip(axes(r, prev, i), coef, strict=True)), den)
                    result.append(sorted((min(limits)*UNIT, r[1][i] + shift, max(limits)*UNIT))[1])
                return tuple(result)

            def state(issue, stamp, keep):
                response, kinds = [], []
                fallback_values = fallback(issue)
                past, present = tape.get(stamp), tape[issue][1]
                for i, base in enumerate(fallback_values):
                    obs, _ = sensor(stamp, i)
                    if obs is not None and stamp == issue:
                        response.append(obs)
                        kinds.append("timely")
                    elif obs is not None and past is not None and keep:
                        response.append(sorted((min(limits)*UNIT, obs + present[i] - past[1][i], max(limits)*UNIT))[1])
                        kinds.append("cached_gap")
                    else:
                        response.append(base)
                        kinds.append("drivers")
                return tuple(response), kinds

            controls = {r: defaultdict(list) for r in rooms}
            disposition = {r: Counter() for r in rooms}
            hourly_uses = {r: Counter() for r in rooms}
            for row, target in rows:
                issue = row[0]
                bulk, names = state(issue, issue, True)
                end = {"hourly": forecasts(issue, bulk), "always_drivers": forecasts(issue, fallback(issue)), "persistence": row[1]}
                for i, room in enumerate(rooms):
                    hourly_uses[room][names[i]] += 1
                    disposition[room][sensor(issue, i)[1]] += 1
                    for label_arm, values in end.items():
                        controls[room][label_arm].append(values[i] - target[i])
                        checks["control_errors"] += 1
            for room, data in saved["rooms"].items():
                summary = {k: score(v) for k, v in controls[room].items()}
                controls[room] = summary
                need(json.loads(encode(summary)) == data["controls"] and disposition[room] == data["actual_issue_status"] and
                     hourly_uses[room] == data["hourly_uses"], "independent controls and per-channel issue availability")
                need(set(data["cadences"]) == set(map(str, periods)), "registered cadence hours")

            for (c, phase), slots in schedule.items():
                slots_set = set(slots)
                n_polls = sum(r[0] in slots_set for r, _ in rows)
                for policy in ("gap_between_polls", "drivers_between_polls"):
                    errors = {r: [] for r in rooms}
                    usage = {r: Counter() for r in rooms}
                    for row, target in rows:
                        issue = row[0]
                        previous = slots[bisect_right(slots, issue) - 1]
                        need(previous <= issue < previous + c * HOUR, "latest scheduled poll is causal")
                        bulk, choices = state(issue, previous, policy == "gap_between_polls")
                        forecast = forecasts(issue, bulk)
                        for i, room in enumerate(rooms):
                            errors[room].append(forecast[i] - target[i])
                            usage[room][choices[i]] += 1
                            checks["policy_errors"] += 1
                    for room, data in saved["rooms"].items():
                        options = data["cadences"][str(c)]
                        need(set(options) == set(map(str, range(c))), "every phase is present")
                        result = options[str(phase)]
                        metrics = score(errors[room])
                        need(result["scheduled_issues"] == n_polls and
                             result[policy] == json.loads(encode({"air": metrics, "uses": dict(usage[room])})),
                             "phase forecast scores and all three sensor routes")
                        h, d = controls[room]["hourly"], controls[room]["always_drivers"]
                        penalties[label, policy, str(c)].append((metrics["MAE_K"] - h["MAE_K"], metrics["p95_K"] - h["p95_K"],
                                                                  metrics["MAE_K"] - d["MAE_K"]))
                        checks["phase_score_blocks"] += 1
    check_summaries(stored["primary"], penalties, plan, delay["horizons_hours"])
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    pin = args.freeze_sha256
    frozen(plan, pin)
    bound = bind(plan)
    result = HERE / "results/study.json"
    need(read(result.with_name("first-attempt.json")) == {"exclusive": True, "freeze_sha256": pin}, "pinned exclusive capture")
    counters = audit(plan, pin, bound, read(result))
    print(json.dumps({"status": "PASS", "study_sha256": digest(result), **counters}))


if __name__ == "__main__":
    main()
