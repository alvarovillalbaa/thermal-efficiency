"""Exact common-denominator acceleration of the frozen forecast arithmetic."""

from fractions import Fraction as Q
from functools import lru_cache
from math import lcm


def source_scale(edges, plan):
    raw = lcm(*(q.denominator for room in edges.values() for edge in room.values() for q in edge[:5]))
    histories = lcm(*range(1, plan["history_days"] + 1))
    decay = lcm(*(Q(q).denominator for q in plan["decay_grid"]))
    return raw * histories * decay**(max(plan["horizons_hours"]) - 1)


def integer(value, scale):
    factor, remainder = divmod(scale, value.denominator)
    if remainder:
        raise ValueError("common denominator must be a multiple of each exact input denominator")
    return value.numerator * factor


def parameters(card):
    b = card["intercept_K"]
    a = card["coefficients"]
    outside = a["external_gradient_K"]
    return (1 - outside, b, outside, a["power_kW"], a["supply_minus_return_K"])


@lru_cache
def lifted(card):
    denominator = lcm(*(value.denominator for value in card))
    return denominator, tuple(integer(value, denominator) for value in card)


def recurse(card, initial, drivers, scale):
    denominator, (carry, fixed, outdoor, power, duct) = lifted(parameters(card))
    x = integer(initial, scale)
    multiplier = 1
    for step in drivers:
        forcing = (scale * fixed + outdoor * integer(step.outdoor, scale)
                   + power * integer(step.power, scale) + duct * integer(step.duct, scale))
        x = carry * x + multiplier * forcing
        multiplier *= denominator
    return Q(x, scale * multiplier)


def compile_endpoint(card, horizon, scale):
    denominator, (carry, fixed, *inputs) = lifted(parameters(card))
    weights = [denominator**index * carry**(horizon - index - 1) for index in range(horizon)]
    return (carry**horizon, sum(weights) * fixed * scale, scale * denominator**horizon,
            [tuple(coef * weight for coef in inputs) for weight in weights])


def endpoint(initial, drivers, closure, scale):
    retention, midpoint, denom, matrix = closure
    response = sum(weight * integer(value, scale)
                   for row, weights in zip(drivers, matrix, strict=True)
                   for weight, value in zip(weights, row, strict=True))
    return Q(retention * integer(initial, scale) + midpoint + response, denom)


def scores(records, arms):
    if not records:
        return {"windows": 0, "errors": {}}
    count = len(records)
    scale = lcm(*(value.denominator for row in records for value in row.values()))
    columns = {arm: [integer(row[arm], scale) for row in records] for arm in arms}
    result = {}
    for arm, outcomes in columns.items():
        magnitudes = list(map(abs, outcomes))
        comparisons = {}
        for label in ("persistence", "hold"):
            changes = [a - abs(b) for a, b in zip(magnitudes, columns[label], strict=True)]
            comparisons[label] = {"wins": sum(d < 0 for d in changes), "ties": sum(d == 0 for d in changes),
                                  "losses": sum(d > 0 for d in changes)}
        result[arm] = {"MAE_K": Q(sum(magnitudes), scale * count),
                       "bias_K": Q(sum(outcomes), scale * count), "maximum_K": Q(max(magnitudes), scale),
                       "comparisons": comparisons}
    avg = {arm: item["MAE_K"] for arm, item in result.items()}
    return {"windows": count, "errors": result,
            "measured_driver_MAE_interaction_K": avg["measured_all"] - avg["measured_outdoor_only"]
            - avg["measured_hvac_only"] + avg["hold"]}
