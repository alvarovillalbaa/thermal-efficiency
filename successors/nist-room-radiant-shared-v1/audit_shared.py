"""Independently check every shared calendar and weighted separation."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from itertools import chain, product
import json
from math import ceil, floor
import sys

from run_shared import HERE, TRIGGER, bind, digest, encode, frozen, need, read

UNIT = 10**6


def auditor():
    sys.path.insert(0, str(TRIGGER))
    from audit_trigger import episodes
    sys.path.pop(0)
    return episodes


def score_options(rows, calendar):
    """Build a scored ledger by routing each issue to both hypothetical actions."""
    position = {}
    for i, (first, second) in enumerate(calendar):
        need(first not in position and second not in position and first < second, "disjoint ordered block slots")
        position[first], position[second] = (i, 0), (i, 1)
    buckets = defaultdict(list)
    for issue, (without, with_read) in rows.items():
        i, slot = position[issue]
        buckets[i, slot].append(with_read)
        buckets[i, 1 - slot].append(without)
    return [[buckets[i, a] for a in (0, 1)] for i in range(len(calendar))]


def use_budgets(choices, cutoffs):
    return [tuple(tuple(chain.from_iterable(
        (sum(abs(row[i]) for row in arm), sum(abs(row[i]) > cap for row in arm))
        for i, cap in enumerate(cutoffs))) for arm in pair) for pair in choices]


def search(costs, budgets, candidates):
    for weights in candidates:
        a, b, c, d = weights

        def cost(doc):
            u, v, x, y = doc
            return a*u + b*v + c*x + d*y

        best = [min(enumerate(pair), key=lambda item: cost(item[1])) for pair in costs]
        exact_minimum = sum(cost(row) for _, row in best)
        budget = cost(budgets)
        if exact_minimum > budget:
            return {"status": "refuted", "weights": weights, "weighted_minimum": exact_minimum, "weighted_budget": budget}
        spent = tuple(map(sum, zip(*(choice for _, choice in best), strict=True)))
        if all(spent[i] <= budgets[i] for i in range(4)):
            return {"status": "witness", "weights": weights, "totals": spent,
                    "choices": "".join(str(choice) for choice, _ in best)}
    return {"status": "indeterminate"}


def audit(plan, bound, pin, result):
    inherited, source, old = bound
    rooms, score, open_episode = auditor()(inherited, source)
    need(result["study"] == plan["study"] and result["freeze_sha256"] == pin and result["room_order"] == rooms
         and result["score_constraints"] == ["absolute_error_sum_uK", "p95_exceedance_count"] * len(rooms),
         "fixed study and coordinate order")
    need(set(result["scores"]) == {"year1", "year2"}, "both held-out years")
    standalone = [(1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)]
    tail = list(product(plan["tail_exceedance_weights_uK"], repeat=2))
    candidates = standalone + [(a, c, b, d) for a, b in plan["mae_room_weights"] for c, d in tail]
    margins = tuple(Q(k)*UNIT for k in inherited["margins_K"])
    summary = defaultdict(list)
    counts = Counter()
    for year, observed in result["scores"].items():
        rows, calendars, _ = open_episode(year)
        n = len(rows)
        rank = ceil(Q(19*n, 20))
        ids = sha256(encode([t.isoformat() for t in rows])).hexdigest()
        hourly = {room: score([arm[1][i] for arm in rows.values()]) for i, room in enumerate(rooms)}
        need(ids == observed["issue_sha256"] and n == observed["pairs"] and
             encode(hourly) == encode(observed["hourly"]) == encode(old["scores"][year]["hourly"]),
             "independently reproduced issue dates and hourly errors")
        need(set(observed["phases"]) == {"0", "1"}, "both fixed block alignments")
        hourly_absolute = [sorted(abs(arm[1][i]) for arm in rows.values()) for i in range(len(rooms))]
        for p, cal in calendars.items():
            saved = observed["phases"][str(p)]
            need(saved["blocks"] == len(cal) and set(saved["by_factor"]) == set(plan["margin_factors"]), "complete calendar and budget grid")
            options = score_options(rows, cal)
            for key, recorded in saved["by_factor"].items():
                f = Q(key)
                cutoffs = [floor(values[rank - 1] + f*margins[1]) for values in hourly_absolute]
                budgets = list(chain.from_iterable(
                    (floor(sum(v) + f*n*margins[0]), n - rank) for v in hourly_absolute))
                costs = use_budgets(options, cutoffs)
                certificate = search(costs, budgets, candidates)
                kind = certificate["status"]
                if kind == "witness":
                    digits = list(map(int, certificate["choices"]))
                    chosen = [b[i] for b, i in zip(cal, digits, strict=True)]
                    request_set = set(chosen)
                    errors = {room: score([v[int(t in request_set)][i] for t, v in rows.items()])
                              for i, room in enumerate(rooms)}
                    for room, air in errors.items():
                        need(air["MAE_K"] <= hourly[room]["MAE_K"] + f*margins[0]/UNIT and
                             air["p95_K"] <= hourly[room]["p95_K"] + f*margins[1]/UNIT,
                             "absolute scores satisfy every margin on the same schedule")
                    tag = sha256(b"".join(t.isoformat().encode() + b"\n" for t in chosen)).hexdigest()
                    certificate["schedule"] = {"calendar_requests": len(request_set),
                                               "requests_on_scored_issues": len(request_set & rows.keys()),
                                               "request_sha256": tag, "rooms": errors}
                expected = {"absolute_cutoffs_uK": cutoffs, "coordinate_budgets": budgets, **certificate}
                need(encode(recorded) == encode(expected), "independent certificate and combined metrics")
                summary[key].append(kind)
                counts[kind] += 1
                counts["block_cases"] += len(cal)
    possible = [k for k, values in summary.items() if values.count("witness") == 4]
    refused = [k for k, values in summary.items() if "refuted" in values]
    need(result["primary"] == {"original_margins_all_calendars_witnessed": "1" in possible,
                               "smallest_all_calendar_witnessed_factor": min(possible, key=Q, default=None),
                               "largest_factor_refuted_in_any_calendar": max(refused, key=Q, default=None)},
         "same feasibility boundary")
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    pin = parser.parse_args().freeze_sha256
    plan = read(HERE / "protocol.json")
    frozen(plan, pin)
    directory = HERE / "results"
    need(read(directory / "first-attempt.json") == {"exclusive": True, "freeze_sha256": pin}, "pinned exclusive attempt")
    result = directory / "study.json"
    counts = audit(plan, bind(plan), pin, read(result))
    print(json.dumps({"status": "PASS", "study_sha256": digest(result), **counts}))


if __name__ == "__main__":
    main()
