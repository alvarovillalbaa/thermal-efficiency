"""Audit literal rounded predictions, spacing witnesses and exclusion trees."""

import argparse
from datetime import datetime, timedelta
from fractions import Fraction as Q
from functools import cache
from itertools import pairwise
from math import ceil, floor

from run_robust import admit, bind, encode, need, recorded, requests
from audit_19h import check_exclusion
from audit_spacing import independent_budgets
from audit_topup import statistics


def endpoint_series(model, year, rows):
    archive = model.radiant.table(model.radiant_plan, year)
    lo, hi = model.limits
    admitted = {}
    for issue in rows:
        values = archive.get(issue - model.offset, (None,) * len(model.rooms))
        admitted[issue] = tuple(round(x * 10**6) if x is not None and lo <= x <= hi else None
                                for x in values)

    def stressed(radius):
        errors = {}
        for issue, (drivers, nominal) in rows.items():
            tape = model.tapes[year][issue]
            values = admitted[issue]
            ends = []
            for shift in (-radius, radius):
                history = tuple(start if x is None else x + shift
                                for x, start in zip(values, tape.start, strict=True))
                predicted = model.forecast(tape._replace(history=history), model.card, Q(1), 1, model.coefficients)
                ends.append(tuple(y - t for y, t in zip(predicted, tape.target, strict=True)))
            worst = tuple(abs(drivers[i]) if x is None else max(abs(e[i]) for e in ends)
                          for i, x in enumerate(values))
            if radius == 0:
                need(worst == tuple(map(abs, nominal)), "literal archived zero-radius prediction")
                need(all(nominal[i] == drivers[i] for i, x in enumerate(values) if x is None),
                     "literal unchanged fallback")
            errors[issue] = (drivers, worst)
        return errors

    return admitted, cache(stressed)


def witness(raw, times, hours):
    selected = [datetime.fromisoformat(t) for t in raw]
    need(selected == sorted(set(selected)) and set(selected) <= times
         and all(b - a >= timedelta(hours=hours) for a, b in pairwise(selected)),
         "literal unique and spaced candidate requests")
    return selected


def slack(rows, chosen, rooms, hourly, margins):
    count = len(rows)
    rank = ceil(Q(95, 100) * count)
    values = []
    for i, room in enumerate(rooms):
        errors = sorted(abs(e[t in chosen][i]) for t, e in rows.items())
        mae_limit = (hourly[room]["MAE_K"] + margins[0]) * 10**6
        tail_limit = (hourly[room]["p95_K"] + margins[1]) * 10**6
        values.extend((floor(mae_limit * count) - sum(errors), count - rank - sum(e > tail_limit for e in errors)))
    return values


def audit(plan, model, margins, tree, accepted, witnesses, study, pin):
    year, phase = plan["calendar"].split("/")
    rows, calendars, _, _ = model.period(year)
    baseline = set(requests(calendars[int(phase)], model.tapes[year], tree))
    hours = plan["search_spacing_h"]
    maximum = plan["maximum_radius_uK"]
    times = rows.keys() - baseline
    admitted, stressed = endpoint_series(model, year, rows)
    hourly = {room: statistics([e[1][i] for e in rows.values()]) for i, room in enumerate(model.rooms)}
    counts = {r: sum(v[i] is not None for v in admitted.values()) for i, r in enumerate(model.rooms)}
    coeffs = [str(Q(model.card["coefficients"][5 * i + 4])) for i in range(len(model.rooms))]
    need(study["study"] == plan["study"] and study["freeze_sha256"] == pin
         and study["calendar"] == plan["calendar"] and study["issue_sha256"] == accepted["issue_sha256"]
         and study["scored_issues"] == len(rows) and study["baseline_scored"] == len(baseline & rows.keys())
         and study["admitted_by_room"] == counts and study["radiant_coefficients"] == coeffs,
         "matched archive metadata")

    def score(selected, radius):
        return slack(stressed(radius), baseline.union(selected), model.rooms, hourly, margins)

    need(set(study["fixed_witnesses"]) == set(witnesses), "exact inherited witness set")
    for spacing, original in witnesses.items():
        selected = witness(original, times, int(spacing))
        record = study["fixed_witnesses"][spacing]
        low, high = record["passes_uK"], record["fails_uK"]
        need(type(low) is int and 0 <= low <= maximum and record["extra_requests"] == len(selected)
             and record["nominal_slack"] == score(selected, 0)
             and record["passing_slack"] == score(selected, low) and min(record["passing_slack"]) >= 0,
             "exact archived worst-case witness costs")
        if low == maximum:
            need(high is None and record["failing_slack"] is None, "fixed witness passes tested ceiling")
        else:
            need(high == low + 1 and record["failing_slack"] == score(selected, high)
                 and min(record["failing_slack"]) < 0, "adjacent failing radius for fixed witness")

    search = study["search"]
    low, high, probe = study["fixed_witnesses"][str(hours)]["passes_uK"], None, maximum
    unresolved, leaves, final = False, 0, None
    for trial in search["trials"]:
        need(not unresolved and probe > low and trial["radius_uK"] == probe, "registered bisection probe")
        pan = stressed(probe)
        candidates, gains, needed = independent_budgets(pan, baseline, model.rooms, hourly, margins)
        need(trial["required_gain"] == needed, "independent robust cost totals")
        result = trial["decision"]
        nodes = result["nodes"]
        need(type(nodes) is int and 1 <= nodes <= plan["maximum_search_nodes"], "finite search budget")
        if result["status"] == "feasible":
            selected = witness(result["extra_issues"], times, hours)
            by_time = dict(zip(candidates, gains, strict=True))
            achieved = [sum(by_time[t][i] for t in selected) for i in range(len(needed))]
            errors = score(selected, probe)
            need(achieved == result["attained_gain"] and min(errors) >= 0, "direct robust schedule witness")
            low = probe
            final = {"radius_uK": low, "extra_requests": len(selected), "slack": errors}
        elif result["status"] == "excluded":
            proof = result["exclusion_tree"]
            need(len(proof) == nodes, "complete retained exclusion")
            leaves += check_exclusion(proof, candidates, gains, needed, hours, accepted["weights"])
            high = probe
        else:
            need(result["status"] == "unresolved" and nodes == plan["maximum_search_nodes"],
                 "retained bounded-search exhaustion")
            unresolved = True
        if high is not None:
            probe = (low + high) // 2
    need((unresolved or probe <= low) and (search["passes_uK"], search["excludes_uK"]) == (low, high),
         "correct monotone uncertainty bracket")
    return {"status": "PASS", "scored_issues": len(rows), "literal_endpoint_radii": stressed.cache_info().currsize,
            "candidate_issues": len(times), "searched_radii": len(search["trials"]), "excluded_leaves": leaves,
            "search_unresolved": unresolved, "best_new_witness": final}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    *bound, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    study = recorded(marker, args.study_sha256)
    print(encode(audit(*bound, study, args.freeze_sha256) | {"study_sha256": args.study_sha256}).decode(), end="")
