"""Exact rectangle bounds for room-constant bias plus independent input error."""

from functools import lru_cache

from bias import nearest_even, upper


def magnitudes(terms, shift, jitter):
    return [
        max(abs(offset + nearest_even(raw + slope * (shift - jitter), denominator)),
            abs(offset + nearest_even(raw + slope * (shift + jitter), denominator)))
        for raw, denominator, slope, offset in terms
    ]


def search_side(terms, fixed, threshold, budgets, jitter, sign, maximum):
    @lru_cache(maxsize=32)
    def score(magnitude):
        variable = magnitudes(terms, sign * magnitude, jitter)
        return fixed[0] + sum(variable), fixed[1] + sum(v > threshold for v in variable), variable

    pending = [(0, maximum)]
    safe = []
    while pending:
        a, b = pending.pop()
        left, right = score(a), score(b)
        bound = left[:2] if a == b else upper(left, right, threshold, fixed)
        slack = [limit - cost for limit, cost in zip(budgets, bound, strict=True)]
        if min(slack) >= 0:
            safe.append([a, b, slack])
        elif a == b:
            return {"passing": safe, "first_failure_uK": a, "failure_slack": slack}
        else:
            middle = (a + b) // 2
            pending.extend(((middle + 1, b), (a, middle)))
    return {"passing": safe, "first_failure_uK": None, "failure_slack": None}


def summarize_failure(records):
    failures = [(v["first_failure_uK"], room, direction)
                for room, directions in records.items() for direction, v in directions.items()
                if v["first_failure_uK"] is not None]
    if not failures:
        raise ValueError("the search range must contain an attaining failure")
    first = min(failures)[0]
    selectors = [[room, direction] for n, room, direction in sorted(failures) if n == first]
    return (first - 1 if first else None), selectors
