"""Exact integer-tail schedules under a minimum separation."""

from bisect import bisect_right
from datetime import timedelta
from itertools import product

from spacing import dot, fits


def weights(plan):
    return list(dict.fromkeys([(0, 0, 0, 1), *((a, 0, b, d)
        for (a, b), d in product(plan["mae_weight_pairs"], plan["bedroom_tail_weights_uK"]))]))


def conditional(scores, tails, predecessors, demand):
    """Maximum weighted gain with at least the requested net tail gain."""
    table = [{0: 0}]
    for score, tail, previous in zip(scores, tails, predecessors, strict=True):
        pool = table[-1].copy()
        for old_tail, gain in table[previous].items():
            k, value = old_tail + tail, gain + score
            if k not in pool or value > pool[k]:
                pool[k] = value
        table.append(pool)
    enough = [(value, k) for k, value in table[-1].items() if k >= demand]
    if not enough:
        return None, []
    best, k = max(enough)
    chosen = []
    end = len(scores)
    while end:
        value = table[end][k]
        if table[end - 1].get(k) == value:
            end -= 1
        else:
            index = end - 1
            chosen.append(index)
            k -= tails[index]
            end = predecessors[index]
    return best, list(reversed(chosen))


def decide(times, gains, needed, hours, plan):
    gap = timedelta(hours=hours)
    predecessors = [bisect_right(times, t - gap, 0, i) for i, t in enumerate(times)]
    axis = plan["hard_tail_axis"]
    tails = [g[axis] for g in gains]
    trials = []
    for vector in weights(plan):
        scores = [dot(g, vector) for g in gains]
        bound, selected = conditional(scores, tails, predecessors, needed[axis])
        target = dot(needed, vector)
        trials.append({"weights": vector, "conditional_maximum": bound, "target": target})
        if bound is None or bound < target:
            return {"status": "excluded", "trials": trials}
        if fits(selected, gains, needed):
            return {"status": "feasible", "trials": trials,
                    "extra_issues": [times[i].isoformat() for i in selected],
                    "attained_gain": [sum(gains[j][i] for j in selected) for i in range(len(needed))]}
    return {"status": "unresolved", "trials": trials}
