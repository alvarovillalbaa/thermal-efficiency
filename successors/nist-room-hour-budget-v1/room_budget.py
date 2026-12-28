"""Chronological date and room-hour reservations for archived paths."""

from collections import Counter, defaultdict
from datetime import datetime
from fractions import Fraction as Q
from heapq import heappop, heappush
from typing import NamedTuple

from budget import HOUR, decision_hash


class PathCall(NamedTuple):
    issue: datetime
    target: datetime
    room: str
    crossing: int | None
    excess_Kh: Q
    peak_excess_K: Q


SUMS = ("declare", "correct_inside", "false_inside", "days_with_declarations",
        "days_with_false_declarations", "confirmed_false_day", "budget", "room_budget",
        "false_path_excess_Kh")
MAXIMA = ("max_false_room_hours_per_day", "peak_committed_days",
          "peak_occupied_room_hours_per_month", "peak_occupied_room_hours_per_day", "peak_false_path_excess_K")


def simulate(calls, months, date_cap, daily_slots, allocation, clock, delay):
    monthly_limit = None if daily_slots is None else date_cap * daily_slots
    pending_day, pending_month, known_wrong_month = Counter(), Counter(), Counter()
    dates, known_wrong_days = defaultdict(set), set()
    issued_days, wrong_per_day = defaultdict(set), Counter()
    counters = {month: Counter(false_path_excess_Kh=Q(0), peak_false_path_excess_K=Q(0)) for month in months}
    releases, decisions = [], []

    for call in calls:
        day = call.target.date().isoformat()
        month = day[:7]
        row = counters[month]
        while releases and releases[0][0] <= call.issue:
            _, past_day, wrong = heappop(releases)
            past_month = past_day[:7]
            pending_day[past_day] -= 1
            pending_month[past_month] -= 1
            if wrong:
                known_wrong_month[past_month] += 1
                known_wrong_days.add(past_day)
            elif not pending_day[past_day] and past_day not in known_wrong_days:
                dates[past_month].remove(past_day)

        used_month = pending_month[month] + known_wrong_month[month]
        if day in known_wrong_days:
            verdict = "confirmed_false_day"
        elif day not in dates[month] and len(dates[month]) >= date_cap:
            verdict = "budget"
        elif ((allocation == "shared_month" and used_month >= monthly_limit)
              or (allocation == "per_day" and pending_day[day] >= daily_slots)):
            verdict = "room_budget"
        else:
            verdict = "declare"
            wrong = call.crossing is not None
            issued_days[month].add(day)
            row["false_inside" if wrong else "correct_inside"] += 1
            if wrong:
                wrong_per_day[day] += 1
                row["false_path_excess_Kh"] += call.excess_Kh
                row["peak_false_path_excess_K"] = max(row["peak_false_path_excess_K"], call.peak_excess_K)
            event = call.issue + call.crossing*HOUR if wrong and clock == "first_breach" else call.target
            heappush(releases, (event + delay*HOUR, day, wrong))
            pending_day[day] += 1
            pending_month[month] += 1
            dates[month].add(day)
            row["peak_committed_days"] = max(row["peak_committed_days"], len(dates[month]))
            row["peak_occupied_room_hours_per_month"] = max(row["peak_occupied_room_hours_per_month"], used_month+1)
            row["peak_occupied_room_hours_per_day"] = max(row["peak_occupied_room_hours_per_day"], pending_day[day])
            if len(dates[month]) > date_cap or (monthly_limit is not None and used_month+1 > monthly_limit):
                raise ValueError("occupied reservations exceed monthly capacity")
            if allocation == "per_day" and pending_day[day] > daily_slots:
                raise ValueError("occupied reservations exceed daily capacity")
        row[verdict] += 1
        decisions.append([call.target.isoformat(), call.room, verdict])

    for month, row in counters.items():
        counts = [n for day, n in wrong_per_day.items() if day.startswith(month)]
        row["days_with_declarations"] = len(issued_days[month])
        row["days_with_false_declarations"] = len(counts)
        row["max_false_room_hours_per_day"] = max(counts, default=0)
        if len(counts) > date_cap or (monthly_limit is not None and row["false_inside"] > monthly_limit):
            raise ValueError("false declarations exceed monthly capacity")
        if allocation == "per_day" and max(counts, default=0) > daily_slots:
            raise ValueError("false declarations exceed daily capacity")
    return {"eligible": len(calls), "decision_sha256": decision_hash(decisions),
            "months": {m: {k: row[k] for k in (*SUMS, *MAXIMA)} for m, row in counters.items()},
            "totals": {k: sum(row[k] for row in counters.values()) for k in SUMS} |
                      {k: max(row[k] for row in counters.values()) for k in MAXIMA}}
