"""Exact two-endpoint stress in the frozen one-hour radiant model."""

from fractions import Fraction as Q


def endpoint_error(numerator, denominator, coefficient, offset, radius):
    low = offset + round(Q(numerator - coefficient * radius, denominator))
    high = offset + round(Q(numerator + coefficient * radius, denominator))
    return max(abs(low), abs(high))


def costs(driver, radiant, limits, baseline, times):
    """Compute baseline cost and the signed benefit of each extra request."""
    cutoffs, ceilings = limits
    total, gains = [0] * len(ceilings), []
    for time in times:
        old = radiant[time] if time in baseline else driver[time]
        initial = tuple(value for error, cutoff in zip(old, cutoffs, strict=True)
                        for value in (error, int(error > cutoff)))
        total = [a + b for a, b in zip(total, initial, strict=True)]
        if time not in baseline:
            new = tuple(value for error, cutoff in zip(radiant[time], cutoffs, strict=True)
                        for value in (error, int(error > cutoff)))
            gains.append(tuple(a - b for a, b in zip(initial, new, strict=True)))
    return [a - b for a, b in zip(total, ceilings, strict=True)], gains


def schedule_slack(driver, radiant, limits, selected):
    cutoffs, ceilings = limits
    errors = list(zip(*(radiant[t] if t in selected else d for t, d in driver.items()), strict=True))
    costs = [value for by_room, cutoff in zip(errors, cutoffs, strict=True)
             for value in (sum(by_room), sum(e > cutoff for e in by_room))]
    return [a - b for a, b in zip(ceilings, costs, strict=True)]


def fixed_limit(evaluate, target):
    zero = evaluate(0)
    if min(zero) < 0:
        raise ValueError("Inherited witness fails the nominal limits")
    low, high, passing = 0, target, zero
    failing = evaluate(high)
    if min(failing) >= 0:
        return {"passes_uK": high, "passing_slack": failing, "fails_uK": None, "failing_slack": None}
    while high - low > 1:
        mid = (low + high) // 2
        slack = evaluate(mid)
        if min(slack) >= 0:
            low, passing = mid, slack
        else:
            high, failing = mid, slack
    return {"passes_uK": low, "passing_slack": passing, "fails_uK": high, "failing_slack": failing}
