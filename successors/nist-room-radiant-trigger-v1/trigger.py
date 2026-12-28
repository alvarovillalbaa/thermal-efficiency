"""Causal shared requests and hindsight bounds on the same two-slot budget."""

from datetime import timedelta
from fractions import Fraction as Q
from hashlib import sha256
from itertools import chain

HOUR = timedelta(hours=1)
MICRO = 10**6


def blocks(begin, end, phase):
    stamp = begin - ((begin.hour - phase) % 2) * HOUR
    while stamp < end:
        yield stamp, stamp + HOUR
        stamp += 2 * HOUR


def requests(calendar, threshold, risk, sample):
    cached = None
    for early, late in calendar:
        distance = risk(early, cached)
        issue = early if distance is not None and distance >= threshold else late
        current = sample(issue)
        if current is not None:
            cached = issue, current
        yield issue


def errors(rows, selected, room):
    return [pair[stamp in selected][room] for stamp, pair in rows.items()]


def stats(errors):
    n = len(errors)
    ordered = sorted(map(abs, errors))
    return {"MAE_K": Q(sum(ordered), n * MICRO), "bias_K": Q(sum(errors), n * MICRO),
            "p95_K": Q(ordered[(95 * n + 99) // 100 - 1], MICRO)}


def oracle(rows, calendar, room):
    options = []
    for block in calendar:
        pair = [[abs(rows[t][t == action][room]) for t in block if t in rows] for action in block]
        if pair[0]:
            options.append(pair)
    total = sum(min(map(sum, pair)) for pair in options)
    values = sorted({v for pair in options for v in chain.from_iterable(pair)})
    rank = (95 * len(rows) + 99) // 100
    lo, hi = 0, len(values) - 1
    while lo < hi:
        middle = (lo + hi) // 2
        count = sum(max(sum(x <= values[middle] for x in term) for term in pair) for pair in options)
        if count >= rank:
            hi = middle
        else:
            lo = middle + 1
    return {"MAE_K": Q(total, len(rows) * MICRO), "p95_K": Q(values[lo], MICRO)}


def deltas(record, hourly):
    return {key: record[key] - hourly[key] for key in ("MAE_K", "p95_K")}


def summarize(by_phase):
    return {key: max(phase[room][key] for phase in by_phase.values() for room in phase)
            for key in ("MAE_K", "p95_K")}


def decision(trials, limits):
    return min(trials, key=lambda r: (
        max(r["worst_penalties_K"][k] / v for k, v in zip(("MAE_K", "p95_K"), limits, strict=True)),
        r["sum_room_phase_mae_K"]))


def action_digest(times):
    return sha256("".join(t.isoformat() + "\n" for t in times).encode()).hexdigest()
