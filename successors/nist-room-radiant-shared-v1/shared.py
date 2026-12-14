"""Construct exact shared schedules or additive impossibility certificates."""

from itertools import product


def weights(plan):
    for j in range(4):
        yield tuple(int(i == j) for i in range(4))
    for a, b in plan["mae_room_weights"]:
        for c, d in product(plan["tail_exceedance_weights_uK"], repeat=2):
            yield a, c, b, d


def action_costs(rows, calendar, cutoffs):
    options = []
    for block in calendar:
        actions = []
        for selected in block:
            cost = []
            for room, cutoff in enumerate(cutoffs):
                errors = [abs(rows[t][int(t == selected)][room]) for t in block if t in rows]
                cost.extend((sum(errors), sum(e > cutoff for e in errors)))
            actions.append(tuple(cost))
        options.append(tuple(actions))
    return options


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def totals(costs, selected):
    return tuple(sum(column) for column in zip(*(case[i] for case, i in zip(costs, selected, strict=True)), strict=True))


def certificate(costs, target, weight_grid):
    # Difference scores select the same per-block minimizer as two full dot products.
    differences = [tuple(b - a for a, b in zip(*options, strict=True)) for options in costs]
    for w in weight_grid:
        selected = tuple(int(dot(diff, w) < 0) for diff in differences)
        spent = totals(costs, selected)
        floor, cap = dot(w, spent), dot(w, target)
        if floor > cap:
            return {"status": "refuted", "weights": w, "weighted_minimum": floor, "weighted_budget": cap}
        if all(x <= y for x, y in zip(spent, target, strict=True)):
            return {"status": "witness", "weights": w, "totals": spent, "choices": "".join(map(str, selected))}
    return {"status": "indeterminate"}
