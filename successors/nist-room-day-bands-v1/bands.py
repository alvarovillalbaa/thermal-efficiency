"""Temperature bands and complete-day scoring."""

from collections import Counter
from datetime import timedelta
from fractions import Fraction as Q
from math import ceil
from typing import NamedTuple


class Group(NamedTuple):
    room: str
    lead: int

    @property
    def name(self):
        return f"{self.room}/{self.lead}h"


def order_statistic(values, level):
    n = len(values)
    rank = ceil((n + 1) * level)
    if not 0 < level < 1 or not 1 <= rank <= n:
        raise ValueError("enough calibration records for a finite order statistic")
    value = sorted(values)[rank - 1]
    if not sum(x < value for x in values) < rank <= sum(x <= value for x in values):
        raise ValueError("independent rank and tie check")
    return value, {"n": n, "rank": rank, "order_statistic": value}


def calendar(start, stop):
    return [(start + timedelta(days=i)).isoformat() for i in range((stop - start).days)]


def complete_days(grouped, start, stop):
    active = {}
    counts = Counter()
    for day in calendar(start, stop):
        members = [grouped[g].get(day, {}) for g in grouped]
        observed = sum(len(x) for x in members)
        if all(set(x) == set(range(24)) for x in members):
            active[day] = {g: tuple(rows[h] for h in range(24))
                           for g, rows in zip(grouped, members, strict=True)}
            counts["complete_days"] += 1
        else:
            counts["partial_days" if observed else "days_without_endpoints"] += 1
            counts["excluded_endpoints"] += observed
        counts["calendar_days"] += 1
    return active, dict(counts)


def calibrate(days, groups, leads, level, floor, arm):
    scales = {}
    marginal = {}
    for key in groups:
        errors = [abs(e[arm]) for day in days.values() for e in day[key]]
        value, rank = order_statistic(errors, level)
        scales[key] = max(value, floor)
        marginal[key.name] = rank
    daily = {day: max_errors(record, groups, arm) for day, record in days.items()}
    by_lead = {h: [max(v[g] / scales[g] for g in groups if g.lead == h) for v in daily.values()]
               for h in leads}
    local = {h: order_statistic(values, level) for h, values in by_lead.items()}
    joint, rank = order_statistic([max(v) for v in zip(*by_lead.values(), strict=True)], level)
    widths = {"marginal": scales, "per_lead_day": {g: scales[g] * local[g.lead][0] for g in groups},
              "joint_day": {g: scales[g] * joint for g in groups}}
    return widths, {"marginal": marginal, "per_lead_day": {h: a[1] for h, a in local.items()},
                    "joint_day": rank}, daily


def max_errors(day, groups, arm):
    return {g: max(abs(x[arm]) for x in day[g]) for g in groups}


def decision(prediction, radius, limit):
    lo, hi = prediction - radius, prediction + radius
    if -limit <= lo and hi <= limit:
        return "inside"
    if lo > limit or hi < -limit:
        return "outside"
    return "abstain"


def score(days, daily_max, radii, groups, leads, limit, arm):
    covered_days = 0
    covered_by_lead = Counter()
    by_group = {g: Counter() for g in groups}
    for date, day in days.items():
        coverage = {g: daily_max[date][g] <= radii[g] for g in groups}
        covered_days += all(coverage.values())
        covered_by_lead.update({h: all(coverage[g] for g in groups if g.lead == h) for h in leads})
        for g, counts in by_group.items():
            for errors in day[g]:
                center = errors[arm] - errors["persistence"]
                actual = -errors["persistence"]
                excursion = abs(actual) > limit
                status = decision(center, radii[g], limit)
                covered = abs(errors[arm]) <= radii[g]
                if covered and (status == "inside" and excursion or status == "outside" and not excursion):
                    raise ValueError("an incorrect decisive classification requires a coverage miss")
                counts.update({"endpoints": 1, "covered_endpoints": covered, "observed_excursions": excursion,
                               f"{status}_declarations": 1, "missed_excursions": status == "inside" and excursion,
                               "false_excursions": status == "outside" and not excursion})
            if sum(counts[x + "_declarations"] for x in ("inside", "outside", "abstain")) != counts["endpoints"]:
                raise ValueError("all decisions retained")
    return {"days": len(days), "joint_covered_days": covered_days, "covered_days_by_lead": dict(covered_by_lead),
            "groups": {g.name: dict(c) for g, c in by_group.items()}}
