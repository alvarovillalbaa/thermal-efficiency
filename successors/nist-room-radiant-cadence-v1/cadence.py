"""Causal selection of a scheduled radiant reading."""

from collections import Counter
from datetime import timedelta
from fractions import Fraction as Q

HOUR = timedelta(hours=1)
MICRO = 10**6
POLICIES = ("gap_between_polls", "drivers_between_polls")


def reading(observations, issue, offset, limits, room):
    pair = observations.get(issue - offset)
    if pair is None:
        return None, "no_source_label"
    value = pair[room]
    if value is None:
        return None, "missing_reading"
    if not limits[0] <= value <= limits[1]:
        return None, "outside_screen"
    return round(value * MICRO), "valid"


def choose(age, current_air, past_air, sensor, driver, limits, keep_gap):
    if sensor is not None:
        if age == 0:
            return sensor, "timely"
        if keep_gap and past_air is not None:
            return min(max(limits[0], current_air + sensor - past_air), limits[1]), "cached_gap"
    return driver, "drivers"


def origins(tape, lead, months):
    for stamp, row in tape.items():
        if stamp.month in months and stamp - HOUR in tape and all(stamp + i * HOUR in tape for i in range(lead)):
            yield row, tape[stamp + (lead - 1) * HOUR].target


def aggregate(data, periods, limits):
    output = {}
    for lead in next(iter(data.values())):
        for policy in POLICIES:
            cards = {}
            for c in periods:
                mae, p95, driver = [], [], []
                for by_lead in data.values():
                    for group in by_lead[lead]["rooms"].values():
                        base = group["controls"]["hourly"]
                        for phase in group["cadences"][str(c)].values():
                            scored = phase[policy]["air"]
                            mae.append(scored["MAE_K"] - base["MAE_K"])
                            p95.append(scored["p95_K"] - base["p95_K"])
                            driver.append(scored["MAE_K"] - group["controls"]["always_drivers"]["MAE_K"])
                cards[str(c)] = {"mae_delta_K": [min(mae), max(mae)], "p95_delta_K": [min(p95), max(p95)],
                                 "max_mae_minus_drivers_K": max(driver),
                                 "passes": max(mae) <= Q(limits[0]) and max(p95) <= Q(limits[1])}
            output.setdefault(lead, {})[policy] = {"by_cadence": cards,
                "longest_passing_hours": max((int(c) for c, r in cards.items() if r["passes"]), default=None)}
    return output


def phase_scores(rows, controls, choices, periods, metric):
    answers = {}
    for cadence in periods:
        answers[str(cadence)] = {}
        for phase in range(cadence):
            ages = [(r.issue.hour - phase) % cadence for r, _ in rows]
            scores = {"scheduled_issues": ages.count(0)}
            for policy in POLICIES:
                vals = [c[age] if policy == "gap_between_polls" or not age else (d, "drivers")
                        for age, c, d in zip(ages, choices, controls["always_drivers"], strict=True)]
                scores[policy] = {"air": metric([e for e, _ in vals]), "uses": dict(Counter(tag for _, tag in vals))}
            answers[str(cadence)][str(phase)] = scores
    return answers
