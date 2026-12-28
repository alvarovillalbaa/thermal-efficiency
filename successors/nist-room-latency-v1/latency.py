"""Common issue paths, observation-age checks, and direct fit certificates."""

from collections import Counter, defaultdict
from datetime import timedelta
from fractions import Fraction as Q
from hashlib import sha256
from math import ceil


HOUR = timedelta(hours=1)
FEATURES = ("external_gradient_K", "power_kW", "supply_minus_return_K")
ARMS = ("persistence", "frozen_nominal", "age_aware", "timely_drivers")


def require(condition, label):
    if not condition:
        raise ValueError(label)


def admitted(stamps, edges, bounds, history, horizon):
    start, split, end = bounds
    tally = Counter()
    rows = defaultdict(list)
    tape = sha256()
    for label in stamps:
        oldest, target = label - history * HOUR, label + horizon * HOUR
        phase = "train" if start <= oldest < target < split else (
            "test" if split <= oldest < target < end else "boundary"
        )
        path = tuple(edges.get(oldest + i * HOUR) for i in range(history + horizon))
        status = "complete" if phase != "boundary" and None not in path else "refused"
        if status == "complete":
            rows[phase].append((label, path))
        tally[f"{phase}/{status}"] += 1
        tape.update(f"{label.isoformat()}|{target.isoformat()}|{phase}|{status}\n".encode())
    return rows, dict(tally), tape.hexdigest()


def observation(label, path, horizon, history, delay, driver_delay):
    require(0 <= delay <= history and 0 <= driver_delay <= history and len(path) == history + horizon,
            "declared availability scenario and complete path")
    issue = label + HOUR
    oldest = label - history * HOUR
    room_index, driver_index = history - delay, history - driver_delay
    room_available = oldest + (room_index + 1 + delay) * HOUR
    drivers_available = oldest + (driver_index + 1 + driver_delay) * HOUR
    target_available_without_delay = oldest + (len(path) + 1) * HOUR
    require(room_available == drivers_available == issue
            and target_available_without_delay - issue == horizon * HOUR, "clock and target identity")
    room = path[room_index].room
    drivers = path[driver_index]
    features = dict(zip(FEATURES, (drivers.outdoor - room, drivers.power, drivers.duct), strict=True))
    return room, features


def check_fit(samples, card):
    slopes = card["coefficients"]
    sums = [Q(0)] * (1 + len(FEATURES))
    for features, observed in samples:
        gradient, power, duct = (features[k] for k in FEATURES)
        error = (observed - card["intercept_K"] - slopes[FEATURES[0]] * gradient
                 - slopes[FEATURES[1]] * power - slopes[FEATURES[2]] * duct)
        for i, value in enumerate((1, gradient, power, duct)):
            sums[i] += error * value
    a = slopes[FEATURES[0]]
    condition = sums[1] <= 0 if a == 0 else sums[1] >= 0 if a == 1 else sums[1] == 0
    require(0 <= a <= 1 and condition and sums[0] == sums[2] == sums[3] == 0, "constrained fit stationarity")


def metrics(errors):
    n = len(errors)
    magnitudes = sorted(map(abs, errors))
    return {"MAE_K": sum(magnitudes) / n, "bias_K": sum(errors) / n, "maximum_K": magnitudes[-1],
            "p95_K": magnitudes[ceil(Q(95 * n, 100)) - 1]}


def paired_days(errors, reference, dates):
    by_day = defaultdict(list)
    for a, b, date in zip(errors, reference, dates, strict=True):
        by_day[date].append(abs(a) - abs(b))
    deltas = {d: sum(values) / len(values) for d, values in sorted(by_day.items())}
    return {"utc_days": len(deltas), "wins": sum(v < 0 for v in deltas.values()),
            "losses": sum(v > 0 for v in deltas.values()), "ties": sum(v == 0 for v in deltas.values()),
            "per_day_delta_MAE_K": deltas}
