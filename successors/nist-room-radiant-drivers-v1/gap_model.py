"""Fit and apply exact linear radiant-air proxies on the issued air tape."""

from fractions import Fraction as Q

MICRO = 10**6


def features(row, previous, room):
    air = row.start[room]
    outside, power, duct = row.drivers
    return (MICRO, outside - air, power, duct, air - previous.start[room], row.history[room] - air)


def fit(rows, solve, bounded=False):
    matrix = list(zip(*(values for values, _ in rows), strict=True))
    target = [target for _, target in rows]

    def dot(a, b):
        return sum(x * y for x, y in zip(a, b, strict=True))

    normal = [[dot(x, y) for y in matrix] for x in matrix]
    rhs = [dot(x, target) for x in matrix]
    beta = solve(normal, rhs)
    if bounded and not 0 <= beta[-1] <= 1:
        endpoint = Q(int(beta[-1] > 1))
        compressed = [row[:-1] for row in normal[:-1]]
        remaining = [value - endpoint * row[-1] for value, row in zip(rhs[:-1], normal[:-1], strict=True)]
        beta = [*solve(compressed, remaining), endpoint]
    return beta


def estimate(air, values, weights, limits):
    coeff, denom = weights
    value = air + round(Q(sum(a * b for a, b in zip(coeff, values, strict=True)), denom))
    bounded = min(max(limits[0], value), limits[1])
    return bounded, value != bounded
