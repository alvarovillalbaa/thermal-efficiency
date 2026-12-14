"""Independently reconstruct each request and the hindsight error limits."""

import argparse
from datetime import datetime, timedelta
from fractions import Fraction as Q
from functools import cache
from hashlib import sha256
import json
from math import ceil
import sys

from run_trigger import HERE, bind, digest, encode, frozen, need, parent, read

H = timedelta(hours=1)
UNIT = 10**6
METRICS = ("MAE_K", "p95_K")


def libraries():
    driver = parent.drivers
    sys.path.insert(0, str(driver.delay.PARENT))
    from audit_radiant import decode, score
    sys.path.pop(0)
    sys.path.insert(0, str(driver.delay.MEMORY))
    from audit import compile_model, interpolate, nearest, prediction
    sys.path.pop(0)
    sys.path.insert(0, str(driver.HERE))
    from audit_drivers import axes, integer_card
    sys.path.pop(0)
    return decode, score, compile_model, interpolate, nearest, prediction, axes, integer_card


def episodes(plan, bound):
    decode, score, compile_model, interpolate, nearest, prediction, axes, integer_card = libraries()
    source, drivers = bound
    _, (_, protocol, (memory, context, _), fitted), _ = source
    rooms, raw = memory.source(context)
    proxy_cards = [integer_card(drivers["coefficients"][room]["drivers_only"]) for room in rooms]
    thermal = compile_model(fitted["models"]["radiant"], (True, False))
    limits = sorted(UNIT * x for x in protocol["radiant_screen_degC"])
    offset = protocol["origin_radiant_label_before_issue_hours"] * H

    def clip(v):
        return sorted((*limits, v))[1]

    def open_episode(name):
        beginning, ending = map(datetime.fromisoformat, plan["periods"][name])
        sensor = decode(protocol, name if name != "train" else "year1")
        air = {row[0]: row for row in interpolate(raw[name], Q(protocol["air_proxy_retention"]), protocol["history_hours"])}

        @cache
        def read_sensor(t):
            cells = sensor.get(t - offset, (None, None))
            return tuple(nearest(v.numerator * UNIT, v.denominator)
                         if v is not None and limits[0] <= v * UNIT <= limits[1] else None for v in cells)

        @cache
        def estimate(t):
            start, prev = air.get(t), air.get(t-H)
            if start is None or prev is None:
                return None
            return tuple(clip(start[1][i] + nearest(sum(a*b for a,b in zip(axes(start, prev, i), coeff, strict=True)), div))
                         for i, (coeff, div) in enumerate(proxy_cards))

        @cache
        def predict(t, state):
            start = air[t]
            return prediction((*start[:4], state), thermal, Q(1), 1)

        issues = {}
        for t in sorted(air):
            admitted = t + H < ending if name == "train" else t.month in plan["test_months"]
            if not (beginning <= t < ending) or t - H not in air or not admitted:
                continue
            fallback = estimate(t)
            measured = tuple(a if a is not None else b for a,b in zip(read_sensor(t), fallback, strict=True))
            forecasts = [predict(t, state) for state in (fallback, measured)]
            issues[t] = tuple(tuple(v - y for v,y in zip(p, air[t][3], strict=True)) for p in forecasts)

        hours = (ending - beginning) // H
        calendar = {p: [(beginning + i*H, beginning + (i+1)*H) for i in range(-p, hours, 2)] for p in (0, 1)}

        def adaptive(p, mK):
            saved_clock, saved_gap = None, None
            selected = []
            for early, late in calendar[p]:
                chosen = late
                state = estimate(early)
                if state is not None:
                    if saved_clock is None or (early - saved_clock) // H > plan["cache_max_age_h"]:
                        chosen = early
                    else:
                        inputs = tuple(clip(a+g) for a,g in zip(air[early][1], saved_gap, strict=True))
                        if any(abs(a-b) >= 1000*mK for a,b in zip(predict(early, state), predict(early, inputs), strict=True)):
                            chosen = early
                values = read_sensor(chosen)
                if chosen in air and all(v is not None for v in values):
                    saved_clock = chosen
                    saved_gap = tuple(v-a for v,a in zip(values, air[chosen][1], strict=True))
                selected.append(chosen)
            return selected

        return issues, calendar, adaptive

    return rooms, score, open_episode


def hindsight(issues, calendar, room):
    summed = 0
    steps = []
    for block in calendar:
        counts = [sorted(abs(issues[t][int(t == slot)][room]) for t in block if t in issues) for slot in block]
        summed += min(sum(x) for x in counts)
        # The kth step of the larger attainable CDF occurs at the
        # smaller kth error among the two action tapes for this block.
        steps.extend(map(min, zip(*counts, strict=True)))
    need(len(steps) == len(issues), "every issue has a block and an oracle rank")
    n = len(steps)
    return {"MAE_K": Q(summed, n*UNIT), "p95_K": Q(sorted(steps)[ceil(Q(95*n, 100))-1], UNIT)}


def compare(plan, bound, pin, earlier, choice, tested):
    rooms, score, open_episode = episodes(plan, bound)
    limits = dict(zip(METRICS, map(Q, plan["margins_K"]), strict=True))

    def rebuild(name):
        rows, calendar, adaptive = open_episode(name)

        def metrics(requests):
            requested = set(requests)
            return {r: score([e[int(t in requested)][i] for t, e in rows.items()]) for i,r in enumerate(rooms)}

        def action(requests):
            body = b"".join(t.isoformat().encode() + b"\n" for t in requests)
            return {"calendar_requests": len(requests), "requests_on_scored_issues": len(set(requests) & rows.keys()),
                    "request_sha256": sha256(body).hexdigest(), "rooms": metrics(requests)}

        return rows, calendar, adaptive, metrics, action

    def issue_hash(rows):
        return sha256(encode([t.isoformat() for t in rows])).hexdigest()

    def differences(chosen, hourly):
        return {r: {m: values[m]-hourly[r][m] for m in METRICS} for r,values in chosen.items()}

    def maxima(penalties):
        return {m: max(row[m] for phase in penalties for row in phase.values()) for m in METRICS}

    rows, periods, adaptive, metrics, action = rebuild("train")
    train_issues = set(rows)
    hourly = metrics(rows)
    trials = []
    for cut in plan["threshold_mK"]:
        scores = {str(p): action(adaptive(p, cut)) for p in periods}
        trials.append({"threshold_mK": cut, "phases": scores,
                       "worst_penalties_K": maxima([differences(c["rooms"], hourly) for c in scores.values()]),
                       "sum_room_phase_mae_K": sum(air["MAE_K"] for c in scores.values() for air in c["rooms"].values())})
    cutoff = sorted(trials, key=lambda x: (max(x["worst_penalties_K"][m]/t for m,t in limits.items()),
                                          x["sum_room_phase_mae_K"]))[0]["threshold_mK"]
    need(encode(choice) == encode({"freeze_sha256": pin, "pairs": len(rows), "issue_sha256": issue_hash(rows),
                                  "hourly": hourly, "trials": trials, "threshold_mK": cutoff}), "independent cutoff choice and trial tapes")
    study, all_penalties = {}, {}
    audited_errors = len(rooms)*len(rows)*(1 + 2*len(trials))
    for name in ("year1", "year2"):
        rows, periods, adaptive, metrics, action = rebuild(name)
        need(train_issues.isdisjoint(rows), "disjoint threshold selection and outer issues")
        hourly, driver = metrics(rows), metrics(())
        phases, penalties = {}, {}
        previous = earlier["scores"][name]["1"]
        need(previous["pairs"] == len(rows) and previous["issue_sha256"] == issue_hash(rows),
             "same sensor-independent issue clock")
        for p, calendar in periods.items():
            actions = {"first": action([a for a,_ in calendar]), "second": action([b for _,b in calendar]),
                       "selected": action(adaptive(p, cutoff))}
            phases[str(p)] = actions | {"blocks": len(calendar),
                                       "hindsight": {r: hindsight(rows, calendar, i) for i,r in enumerate(rooms)}}
            penalties[str(p)] = differences(actions["selected"]["rooms"], hourly)
        study[name] = {"pairs": len(rows), "issue_sha256": issue_hash(rows), "hourly": hourly, "always_drivers": driver, "phases": phases}
        all_penalties[name] = penalties
        audited_errors += len(rooms)*len(rows)*(2 + 2*3)
    extreme = maxima([phase for by_phase in all_penalties.values() for phase in by_phase.values()])
    primary = {"criterion_met": all(extreme[m] <= v for m,v in limits.items()),
               "worst_penalties_K": extreme, "all_penalties_K": all_penalties}
    expected = {"study": plan["study"], "freeze_sha256": pin, "calibration_sha256": digest(HERE/"results/calibration.json"),
                "threshold_mK": cutoff, "scores": study, "primary": primary}
    need(encode(expected) == encode(tested), "independent requests, air errors and hindsight bounds")
    return audited_errors, sum(c["pairs"] for c in study.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    pin = parser.parse_args().freeze_sha256
    plan = read(HERE/"protocol.json")
    frozen(plan, pin)
    bound, earlier = bind(plan)
    results = HERE/"results"
    need(read(results/"first-attempt.json") == {"freeze_sha256": pin, "exclusive": True}, "exact exclusive attempt")
    checked, count = compare(plan, bound, pin, earlier, read(results/"calibration.json"), read(results/"study.json"))
    print(json.dumps({"status": "PASS", "scored_thermal_errors": checked, "outer_issues": count,
                      "sha256": digest(results/"study.json")}))


if __name__ == "__main__":
    main()
