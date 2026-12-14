"""Strict daily thresholds for diagnostic temperature decisions."""

from collections import Counter
from math import floor


def rows(day, rooms, arm, limit):
    for key in rooms:
        for e in day[key]:
            yield key.room, abs(e[arm] - e["persistence"]), abs(e["persistence"]) > limit


def first_errors(days, rooms, arm, limit, by_room):
    keys = [group.room for group in rooms] if by_room else ["both"]
    output = {name: [] for name in keys}
    for day in days.values():
        lowest = dict.fromkeys(keys)
        for room, score, error in rows(day, rooms, arm, limit):
            key = room if by_room else "both"
            if error and (lowest[key] is None or score < lowest[key]):
                lowest[key] = score
        for key in keys:
            output[key].append(lowest[key])
    return output


def cutoff(values, budget):
    rank = floor(budget * (len(values) + 1))
    finite = sorted(s for s in values if s is not None)
    value = 0 if rank == 0 else finite[rank - 1] if rank <= len(finite) else None
    errors = len(finite) if value is None else sum(s < value for s in finite)
    return {"n": len(values), "rank": rank, "strict_cutoff_K": value, "calibration_days_below_cutoff": errors}


def score(days, rooms, arm, limit, thresholds):
    by_room = {room.room: Counter() for room in rooms}
    daily = {}
    for label, day in days.items():
        accepted = false = 0
        for room, value, excursion in rows(day, rooms, arm, limit):
            bound = thresholds[room] if room in thresholds else thresholds["both"]
            called = bound is None or value < bound
            wrong = called and excursion
            accepted += called
            false += wrong
            by_room[room].update({"roles": 1, "declarations": called, "false_declarations": wrong})
        daily[label] = [accepted, false]
    return {"days": len(days), "days_with_declarations": sum(a > 0 for a, _ in daily.values()),
            "days_with_false_declarations": sum(w > 0 for _, w in daily.values()),
            "roles": sum(r["roles"] for r in by_room.values()),
            "declarations": sum(r["declarations"] for r in by_room.values()),
            "false_declarations": sum(r["false_declarations"] for r in by_room.values()),
            "by_room": by_room, "daily_counts": daily}
