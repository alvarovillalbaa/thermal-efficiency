"""Exact bipartite flow with residual cost and cut certificates."""

from dataclasses import dataclass
from heapq import heappop, heappush


@dataclass
class Arc:
    to: int
    reverse: int
    remaining: int
    cost: int


def solve(eligible, pre_cost, fault_cost, target=None):
    pre_count, fault_count = len(pre_cost), len(fault_cost)
    fault_start = pre_count + 1
    sink = fault_start + fault_count
    network = [[] for _ in range(sink + 1)]
    potential = [0] * len(network)

    def connect(a, b, cost):
        forward = Arc(b, len(network[b]), 1, cost)
        reverse = Arc(a, len(network[a]), 0, -cost)
        network[a].append(forward)
        network[b].append(reverse)
        return forward

    for i, cost in enumerate(pre_cost, 1):
        connect(0, i, cost)
    links = [(i, j, connect(i + 1, fault_start + j, 0)) for i, j in eligible]
    for i, cost in enumerate(fault_cost, fault_start):
        connect(i, sink, cost)

    cost_curve = [0]
    cut = None
    while target is None or len(cost_curve) <= target:
        dist = [None] * len(network)
        step = [None] * len(network)
        dist[0] = 0
        todo = [(0, 0)]
        while todo:
            length, at = heappop(todo)
            if length != dist[at]:
                continue
            for arc in network[at]:
                if not arc.remaining:
                    continue
                reduced = arc.cost + potential[at] - potential[arc.to]
                if reduced < 0:
                    raise ValueError("negative reduced cost before augmentation")
                trial = length + reduced
                if dist[arc.to] is None or trial < dist[arc.to]:
                    dist[arc.to] = trial
                    step[arc.to] = at, arc
                    heappush(todo, (trial, arc.to))
        if dist[sink] is None:
            cut = [i for i, value in enumerate(dist) if value is not None]
            break
        cap = dist[sink]
        potential = [p + (cap if d is None else min(d, cap)) for p, d in zip(potential, dist, strict=True)]
        at = sink
        cost = cost_curve[-1]
        while at != 0:
            parent, arc = step[at]
            arc.remaining -= 1
            network[at][arc.reverse].remaining += 1
            cost += arc.cost
            at = parent
        cost_curve.append(cost)
    paired = [(i, j) for i, j, arc in links if not arc.remaining]
    total = len(paired)
    if len(cost_curve) != total + 1 or target is not None and total != target:
        raise ValueError("matching did not send the requested integral flow")
    if cost_curve[-1] != sum(pre_cost[i] + fault_cost[j] for i, j in paired):
        raise ValueError("augmentation costs disagree with matching")
    return {"pairs": paired, "node_potential_ticks": potential, "source_side_of_cut": cut,
            "shifted_cost_ticks": cost_curve[-1]}, cost_curve


def weighted(edges, before, during, maximize, count=None):
    if maximize:
        shift = max(hi for _, hi in during)
        left, right = [lo for lo, _ in before], [shift - hi for _, hi in during]
    else:
        shift = max(hi for _, hi in before)
        left, right = [shift - hi for _, hi in before], [lo for lo, _ in during]
    result, cost_curve = solve(edges, left, right, count)
    gain = result["shifted_cost_ticks"] - len(result["pairs"]) * shift
    return (result | {"energy_difference_ticks": -gain if maximize else gain},
            [cost - n * shift for n, cost in enumerate(cost_curve)])


def compare(pre, fault, tolerance, before, during, tick):
    guaranteed, possible = [], []
    for i, (a, b) in enumerate(pre):
        for j, (c, d) in enumerate(fault):
            if max(b - c, d - a) <= tolerance:
                guaranteed.append((i, j))
            if max(a - d, c - b, 0) <= tolerance:
                possible.append((i, j))

    g_min, _ = weighted(guaranteed, before, during, False)
    p_max_count, lower_by_count = weighted(possible, before, during, False)
    count = len(g_min["pairs"])
    possible_count = len(p_max_count["pairs"])
    threshold = next((k for k, lower in enumerate(lower_by_count) if lower > 0), None)
    evidence = None
    if threshold is not None:
        first_positive = p_max_count if threshold == possible_count else weighted(
            possible, before, during, False, threshold)[0]
        evidence = {"count": threshold, "first_positive": first_positive,
                    "last_nonpositive": weighted(possible, before, during, False, threshold - 1)[0]}
    out = {"guaranteed_temp_edges": len(guaranteed), "possible_temp_edges": len(possible),
           "guaranteed_count": count, "possible_count": possible_count,
           "guaranteed_max_count_certificate": g_min, "possible_max_count_certificate": p_max_count,
           "possible_positive_from_count": evidence}
    if count == 0:
        return out | {"at_guaranteed_count": None}

    p_min = p_max_count if possible_count == count else weighted(possible, before, during, False, count)[0]
    comparisons = {}
    for name, edges, low in (("guaranteed", guaranteed, g_min), ("possible", possible, p_min)):
        hi, _ = weighted(edges, before, during, True, count)
        total = [cert["energy_difference_ticks"] * tick for cert in (low, hi)]
        comparisons[name] = {"minimum": low, "maximum": hi, "total_difference_kWh": total,
                             "per_pair_difference_kWh": [value / count for value in total]}
    return out | {"at_guaranteed_count": comparisons}
