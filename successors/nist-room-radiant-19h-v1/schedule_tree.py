"""Branch over exact subsets with tail-constrained support bounds."""

from bisect import bisect_left
from datetime import timedelta
from fractions import Fraction as Q


def scalar(vector, gain):
    return sum(w * x for w, x in zip(vector, gain, strict=True))


def choose_weights(trials, count):
    ranked = sorted(trials, key=lambda r: Q(r["conditional_maximum"] - r["target"], max(abs(r["target"]), 1)))
    selected = [tuple(r["weights"]) for r in ranked[:count]]
    return list(dict.fromkeys([*selected, (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)]))


def following(times, hours):
    gap = timedelta(hours=hours)
    return [bisect_left(times, t + gap, i + 1) for i, t in enumerate(times)]


def support_tables(gains, successors, weights):
    outputs = []
    for vector in weights:
        table = [None] * len(gains) + [{0: 0}]
        for i in reversed(range(len(gains))):
            keep = table[i + 1].copy()
            addition, tail = scalar(vector, gains[i]), gains[i][1]
            for k, value in table[successors[i]].items():
                key = k + tail
                score = value + addition
                if key not in keep or score > keep[key]:
                    keep[key] = score
            table[i] = keep
        one = []
        for values in table:
            keys = sorted(values)
            peaks = [values[k] for k in keys]
            for i in range(len(peaks) - 2, -1, -1):
                peaks[i] = max(peaks[i], peaks[i + 1])
            one.append((keys, peaks))
        outputs.append(one)
    return outputs


def proof_weight(tables, vectors, position, target):
    for j, (table, weight) in enumerate(zip(tables, vectors, strict=True), 1):
        keys, maxima = table[position]
        at = bisect_left(keys, target[1])
        if at == len(keys) or maxima[at] < scalar(weight, target):
            return j
    return 0


def examine(times, gains, needed, hours, vectors, max_nodes):
    next_indices = following(times, hours)
    tables = support_tables(gains, next_indices, vectors)
    pending = [(0, tuple(needed), ())]
    tree = []
    while pending and len(tree) < max_nodes:
        i, target, chosen = pending.pop()
        if max(target) <= 0:
            return {"status": "feasible", "nodes": len(tree) + 1,
                    "extra_issues": [times[j].isoformat() for j in chosen],
                    "attained_gain": [a - b for a, b in zip(needed, target, strict=True)]}
        reason = proof_weight(tables, vectors, i, target)
        tree.append(reason)
        if reason:
            continue
        if i == len(times):
            raise ValueError("An unsatisfied terminal branch must have a proof")
        pending.append((i + 1, target, chosen))
        remaining = tuple(a - b for a, b in zip(target, gains[i], strict=True))
        pending.append((next_indices[i], remaining, chosen + (i,)))
    if pending:
        return {"status": "unresolved", "nodes": len(tree)}
    return {"status": "excluded", "nodes": len(tree), "exclusion_tree": tree}
