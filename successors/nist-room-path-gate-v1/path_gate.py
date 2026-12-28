"""Endpoint and hourly path truth from signed changes in room temperature."""

from collections import Counter
from fractions import Fraction
from typing import NamedTuple


class Window(NamedTuple):
    stale: Fraction
    changes: tuple[Fraction, ...]
    score: Fraction


def excursion(window, limit):
    """Return whether the endpoint crosses and the first hour that crosses."""
    first = next((i for i, value in enumerate(window.changes, 1) if abs(value) > limit), None)
    return abs(window.changes[-1]) > limit, first


def day_scores(days, limit):
    minima = {"endpoint": [], "path": []}
    for daily in days.values():
        endpoint_scores = []
        path_scores = []
        for windows in daily.values():
            for window in windows:
                last, first = excursion(window, limit)
                if last:
                    endpoint_scores.append(window.score)
                if first is not None:
                    path_scores.append(window.score)
        minima["endpoint"].append(min(endpoint_scores, default=None))
        minima["path"].append(min(path_scores, default=None))
    return minima


def summarize(days, limit, thresholds):
    """Store enough daily and room counts to distinguish selective denominators."""
    by_room = {}
    daily_counts = {}
    first_hours = Counter()
    for date, daily in days.items():
        counts = Counter()
        for room, windows in daily.items():
            room_counts = by_room.setdefault(room, Counter())
            for window in windows:
                last, first = excursion(window, limit)
                path = first is not None
                delta = Counter(roles=1, endpoint_excursions=last, path_excursions=path,
                                intermediate_only_excursions=path and not last)
                if path:
                    first_hours[str(first)] += 1
                for name, value in thresholds.items():
                    declared = value is None or window.score < value
                    delta.update({f"{name}_declarations": declared,
                                  f"{name}_false_endpoints": declared and last,
                                  f"{name}_false_paths": declared and path})
                counts.update(delta)
                room_counts.update(delta)
        daily_counts[date] = counts
    totals = {name: sum(row[name] for row in daily_counts.values()) for name in next(iter(daily_counts.values()))}
    days_with = {name: sum(row[name] > 0 for row in daily_counts.values()) for name in totals if name != "roles"}
    return {"days": len(daily_counts), "totals": totals, "days_with": days_with,
            "by_room": by_room, "first_crossing_hours": first_hours, "daily": daily_counts}
