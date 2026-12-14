"""Certify shared offsets using rounded endpoint predictions."""

from functools import lru_cache


def nearest_even(numerator, denominator):
    integer, remainder = divmod(numerator, denominator)
    doubled = 2 * remainder
    return integer + (doubled > denominator or doubled == denominator and integer % 2 != 0)


def point(terms, fixed_errors, shift, cutoff):
    variable = [abs(offset + nearest_even(raw + slope * shift, denominator))
                for raw, denominator, slope, offset in terms]
    return fixed_errors[0] + sum(variable), fixed_errors[1] + sum(x > cutoff for x in variable), variable


def upper(left, right, cutoff, fixed_errors):
    largest = [max(a, b) for a, b in zip(left[2], right[2], strict=True)]
    componentwise = fixed_errors[0] + sum(largest)
    convex = max(left[0], right[0]) + len(largest)
    return min(componentwise, convex), fixed_errors[1] + sum(v > cutoff for v in largest)


def first_failure(terms, fixed_errors, cutoff, ceilings, sign, maximum):
    @lru_cache(maxsize=32)
    def score(radius):
        return point(terms, fixed_errors, sign * radius, cutoff)

    pending = [(0, maximum)]
    passed = []
    while pending:
        a, b = pending.pop()
        bounds = upper(score(a), score(b), cutoff, fixed_errors)
        diagnostics = [c - v for c, v in zip(ceilings, bounds, strict=True)]
        if min(diagnostics) >= 0:
            passed.append([a, b, diagnostics])
        elif a == b:
            return {"safe_intervals": passed, "first_failed_magnitude_uK": a, "failing_slack": diagnostics}
        else:
            mid = (a + b) // 2
            pending.extend(((mid + 1, b), (a, mid)))
    return {"safe_intervals": passed, "first_failed_magnitude_uK": None, "failing_slack": None}
