"""Certify spacing feasibility with integer weighted interval schedules."""

from bisect import bisect_right
from datetime import timedelta
from itertools import pairwise, product


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def weight_grid(plan):
    basis = [(1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)]
    return list(dict.fromkeys([*basis, *((a, c, b, d) for (a, b), c, d in product(
        plan["mae_weight_pairs"], plan["tail_weight_uK"], plan["tail_weight_uK"]))]))


def maximum_weight(scores, previous):
    totals = [0]
    chose = []
    for index, value in enumerate(scores):
        candidate = value + totals[previous[index]]
        take = candidate > totals[-1]
        chose.append(take)
        totals.append(candidate if take else totals[-1])
    picks = []
    end = len(scores)
    while end:
        if chose[end - 1]:
            picks.append(end - 1)
            end = previous[end - 1]
        else:
            end -= 1
    return totals[-1], list(reversed(picks))


def fits(selected, gains, needed):
    return all(sum(gains[j][i] for j in selected) >= target for i, target in enumerate(needed))


def classify(times, gains, needed, hours, weights, seed):
    gap = timedelta(hours=hours)

    def witness(chosen):
        return {"status": "feasible", "extra_issues": [times[i].isoformat() for i in chosen]}

    if all(times[b] - times[a] >= gap for a, b in pairwise(seed)):
        return witness(seed)
    previous = [bisect_right(times, time - gap, 0, index) for index, time in enumerate(times)]
    for vector in weights:
        target = dot(vector, needed)
        ceiling, chosen = maximum_weight([dot(vector, row) for row in gains], previous)
        if ceiling < target:
            return {"status": "excluded", "weights": vector,
                    "maximum_weighted_gain": ceiling, "required_weighted_gain": target}
        if fits(chosen, gains, needed):
            return witness(chosen)
    return {"status": "unresolved", "weight_trials": len(weights)}


def search(plan, times, gains, needed, inherited):
    weights = weight_grid(plan)
    positions = {t.isoformat(): i for i, t in enumerate(times)}
    seed = [positions[t] for t in inherited]
    if not fits(seed, gains, needed):
        raise ValueError("Inherited schedule violates the reconstructed error budgets")
    trials = {}

    def probe(h):
        if h not in trials:
            trials[h] = classify(times, gains, needed, h, weights, seed)
        return trials[h]["status"]

    for h in plan["reference_spacings_utc_h"]:
        probe(h)
    if not seed:
        return {"status": "unbounded_spacing", "trials": {str(h): value for h, value in sorted(trials.items())}}

    horizon = (times[-1] - times[0]) // timedelta(hours=1) + 1
    if probe(1) != "feasible" or probe(horizon) != "excluded":
        raise ValueError("Expected feasible hourly schedule and an excluded one-extra limit")
    for _ in range(plan["maximum_inverse_probes"]):
        lo = max(h for h, a in trials.items() if a["status"] == "feasible")
        hi = min(h for h, a in trials.items() if a["status"] == "excluded")
        available = [h for h in trials if lo < h < hi]
        a, b = max(pairwise([lo, *sorted(available), hi]), key=lambda pair: pair[1] - pair[0])
        if b - a <= 1:
            break
        probe((a + b) // 2)
    lo = max(h for h, a in trials.items() if a["status"] == "feasible")
    hi = min(h for h, a in trials.items() if a["status"] == "excluded")
    return {"status": "bracketed", "largest_feasible_h": lo, "first_excluded_h": hi, "exact": hi == lo + 1,
            "trials": {str(h): value for h, value in sorted(trials.items())}}
