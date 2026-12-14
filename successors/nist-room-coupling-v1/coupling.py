"""Fit a reciprocal two-room temperature update in exact arithmetic."""

from datetime import datetime
from fractions import Fraction as Q
from itertools import combinations
from typing import NamedTuple


class Pair(NamedTuple):
    issue: datetime
    start: tuple
    drivers: tuple
    target: tuple


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def design(pair, room, ratio=None):
    outdoor, power, duct = pair.drivers
    own, other = pair.start[room], pair.start[1 - room]
    terms = (1, outdoor - own, power, duct)
    zero = (0,) * len(terms)
    row = terms + zero if room == 0 else zero + terms
    if ratio is not None:
        row += ((other - own) * (1 / ratio if room else 1),)
    return row


def constraints(ratio):
    size = 8 if ratio is None else 9
    result = []
    for room, name in enumerate(("living", "bedroom")):
        index = 4 * room + 1
        row = tuple(1 if j == index else 0 for j in range(size))
        result.append((name + "_outdoor_nonnegative", tuple(-x for x in row), 0))
        if ratio is not None:
            row = (*row[:-1], 1 / (ratio if room else Q(1)))
        result.append((name + "_self_weight_nonnegative", row, 1))
    if ratio is not None:
        result.append(("exchange_nonnegative", (0,) * 8 + (-1,), 0))
    return result


def stats(pairs, room):
    rows = [(1, pair.drivers[0] - pair.start[room], *pair.drivers[1:],
             pair.start[1 - room] - pair.start[room], pair.target[room] - pair.start[room])
            for pair in pairs]
    axes = tuple(zip(*rows, strict=True))
    return [[dot(x, y) for y in axes] for x in axes]


def normal_system(room_stats, ratio):
    size = 8 if ratio is None else 9
    matrix = [[Q(0)] * size for _ in range(size)]
    rhs = [Q(0)] * size
    for room, card in enumerate(room_stats):
        indices = tuple(range(4 * room, 4 * room + 4))
        weights = (1, 1, 1, 1)
        if ratio is not None:
            indices += (8,)
            weights += (1 / (ratio if room else Q(1)),)
        for i, (x, wx) in enumerate(zip(indices, weights, strict=True)):
            rhs[x] += wx * card[i][-1]
            for j, (y, wy) in enumerate(zip(indices, weights, strict=True)):
                matrix[x][y] += wx * wy * card[i][j]
    return matrix, rhs


def fit(room_stats, ratio, solve, passive=True):
    normal, rhs = normal_system(room_stats, ratio)
    free = solve(normal, rhs)
    limits = constraints(ratio) if passive else []
    if all(dot(row, free) <= bound for _, row, bound in limits):
        return {"coefficients": free, "active_multipliers": {}}
    for n in range(1, min(len(limits), len(free)) + 1):
        for face in combinations(limits, n):
            names, normals, bounds = zip(*face, strict=True)
            kkt = [row + list(col) for row, col in zip(normal, zip(*normals), strict=True)]
            kkt.extend([*row, *([0] * n)] for row in normals)
            try:
                answer = solve(kkt, rhs + list(bounds))
            except ValueError:
                # Opposing or redundant active constraints can make a face singular.
                continue
            coefficients, multipliers = answer[:-n], answer[-n:]
            if min(multipliers) >= 0 and all(dot(row, coefficients) <= bound for _, row, bound in limits):
                return {"coefficients": coefficients,
                        "active_multipliers": dict(zip(names, multipliers, strict=True))}
    raise ValueError("no passive constrained optimum with a valid certificate")


def predict(pair, room, ratio, coefficients):
    return pair.start[room] + dot(design(pair, room, ratio), coefficients)
