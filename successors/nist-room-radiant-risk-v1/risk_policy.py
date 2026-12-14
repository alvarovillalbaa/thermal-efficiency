"""Fit a small exact-integer tree for a shared one-read request."""

from datetime import timedelta


HOUR = timedelta(hours=1)


def inputs(tape, issue):
    current, previous = tape.get(issue), tape.get(issue - HOUR)
    if current is None or previous is None:
        return None
    living, bedroom = current.start
    outside, power, duct = current.drivers
    return (issue.hour, 2 * outside - living - bedroom, power, duct,
            living - previous.start[0], bedroom - previous.start[1], living - bedroom)


def tail_cutoffs(rows, issue_times, allowance):
    rank = (95 * len(issue_times) + 99) // 100
    return tuple(sorted(abs(rows[t][1][i]) for t in issue_times)[rank - 1] + allowance
                 for i in range(2))


def block_delta(rows, block, cutoffs, penalty):
    """Cost of the late read minus cost of the early read."""
    def loss(asked):
        return sum(abs(error) + penalty * (abs(error) > cutoff)
                   for issue in block
                   for error, cutoff in zip(rows[issue][issue == asked], cutoffs, strict=True))

    first, second = block
    return loss(second) - loss(first)


def fit(examples, depth, minimum):
    """Train on (feature vector, late-minus-early loss) pairs."""
    total = sum(cost for _, cost in examples)
    leaf = {"first": total > 0, "blocks": len(examples), "late_minus_early": total}
    if depth == 0 or len(examples) < 2 * minimum:
        return leaf
    best_gain = 0
    best = None
    for axis in range(len(examples[0][0])):
        ordered = sorted(examples, key=lambda row: row[0][axis])
        left = 0
        for count, (values, delta) in enumerate(ordered[:-minimum], start=1):
            left += delta
            cut = values[axis]
            if count < minimum or cut == ordered[count][0][axis]:
                continue
            gain = abs(left) + abs(total - left) - abs(total)
            if gain > best_gain:
                best_gain = gain
                best = axis, cut, ordered[:count], ordered[count:]
    if best is None:
        return leaf
    axis, cut, lower, upper = best
    return {"feature": axis, "at_most": cut, "blocks": len(examples),
            "lower": fit(lower, depth - 1, minimum), "upper": fit(upper, depth - 1, minimum)}


def requests(calendar, tape, tree):
    for first, second in calendar:
        values = inputs(tape, first)
        if values is None:
            yield second
            continue
        branch = tree
        while "feature" in branch:
            branch = branch["lower" if values[branch["feature"]] <= branch["at_most"] else "upper"]
        yield first if branch["first"] else second
