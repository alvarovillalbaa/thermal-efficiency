"""Fixed-point room histories, passive fitting and free rollout."""

from datetime import timedelta
from fractions import Fraction as Q
from itertools import combinations
from math import lcm
from typing import NamedTuple

MICRO = 10 ** 6
HOUR = timedelta(hours=1)


class Window(NamedTuple):
    issue: object
    start: tuple
    drivers: tuple
    target: tuple
    history: tuple


def advance(value, prior, retention):
    return tuple(round(retention * old + (1 - retention) * temp) for old, temp in zip(value, prior, strict=True))


def admit(rows, retention, warmup):
    last = None
    age = 0
    history = None
    for row in rows:
        start, drivers, target = (tuple(round(x * MICRO) for x in field) for field in (row.start, row.drivers, row.target))
        if last is not None and row.issue == last.issue + HOUR:
            if last.target != start:
                raise ValueError("consecutive room temperatures disagree")
            history = advance(history, last.start, retention)
            age += 1
        else:
            history = start
            age = 0
        last = Window(row.issue, start, drivers, target, history)
        if age >= warmup:
            yield last


def features(state, drivers, history, room, use_memory, exchange):
    own = state[room]
    outside, power, duct = drivers
    values = (MICRO, outside - own, power, duct)
    if use_memory:
        values += (history[room] - own,)
    zero = (0,) * len(values)
    values = zero + values if room else values + zero
    return values + ((state[1-room] - own,) if exchange else ())


def constraints(use_memory, exchange):
    stride = 5 if use_memory else 4
    size = 2 * stride + exchange
    rows = []
    for room in range(2):
        weights = (room * stride + 1,) + ((room * stride + 4,) if use_memory else ())
        for j in weights:
            rows.append((f"nonnegative_{j}", tuple(-int(i == j) for i in range(size)), 0))
        coupled = weights + ((size - 1,) if exchange else ())
        rows.append((f"unit_sum_{room}", tuple(int(i in coupled) for i in range(size)), 1))
    if exchange:
        rows.append(("reciprocal_nonnegative", (0,) * (size - 1) + (-1,), 0))
    return rows


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def normal_system(windows, use_memory, exchange):
    size = (10 if use_memory else 8) + exchange
    observations = []
    for row in windows:
        for room in range(2):
            x = features(row.start, row.drivers, row.history, room, use_memory, exchange)
            observations.append((*x, row.target[room] - row.start[room]))
    axes = list(zip(*observations, strict=True))
    return [[dot(axes[i], axes[j]) for j in range(size)] for i in range(size)], [dot(v, axes[-1]) for v in axes[:-1]]


def fit(windows, use_memory, exchange, solve):
    normal, rhs = normal_system(windows, use_memory, exchange)
    rules = constraints(use_memory, exchange)
    coefficients = solve(normal, rhs)
    if all(dot(row, coefficients) <= bound for _, row, bound in rules):
        return {"coefficients": coefficients, "active_multipliers": {}}
    for count in range(1, len(rules) + 1):
        for active in combinations(rules, count):
            keys, vectors, bounds = zip(*active, strict=True)
            system = [a + list(b) for a, b in zip(normal, zip(*vectors), strict=True)]
            system += [list(v) + [0] * count for v in vectors]
            try:
                values = solve(system, rhs + list(bounds))
            except ValueError:
                continue
            coefficients, multipliers = values[:-count], values[-count:]
            if min(multipliers) >= 0 and all(dot(r, coefficients) <= b for _, r, b in rules):
                return {"coefficients": coefficients, "active_multipliers": dict(zip(keys, multipliers, strict=True))}
    raise ValueError("no passive coefficient certificate")


def encode_weights(coefficients):
    denominator = lcm(*(q.denominator for q in coefficients))
    return tuple(q.numerator * (denominator // q.denominator) for q in coefficients), denominator


def forecast(row, model, retention, steps, weights):
    use_memory, exchange = model["memory"], model["exchange"]
    coeff, denominator = weights
    temperature, slow = row.start, row.history
    for _ in range(steps):
        new = tuple(temperature[i] + round(Q(dot(features(temperature, row.drivers, slow, i, use_memory, exchange),
                                                 coeff), denominator)) for i in range(2))
        if use_memory:
            slow = advance(slow, temperature, retention)
        temperature = new
    return temperature
