"""Chronological accounting for a shared per-month false-day cap."""

from collections import Counter, defaultdict
from datetime import datetime, timedelta
from hashlib import sha256
from heapq import heappop, heappush
import json
from typing import NamedTuple

HOUR = timedelta(hours=1)


class Call(NamedTuple):
    issue: datetime
    target: datetime
    room: str
    first_breach_h: int | None


def decision_hash(rows):
    return sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()


def simulate(candidates, months, cap, controller, feedback, delay_h):
    """Replay qualified issues with outcome events gated by release time."""
    pending = Counter()
    commitments = defaultdict(set)
    confirmed = defaultdict(set)
    release = []
    by_month = {month: Counter() for month in months}
    declared = set()
    false = set()
    decisions = []

    for call in candidates:
        day = call.target.date().isoformat()
        month = day[:7]
        row = by_month[month]
        while release and release[0][0] <= call.issue:
            _, previous_day, wrong = heappop(release)
            previous_month = previous_day[:7]
            pending[previous_day] -= 1
            if wrong:
                confirmed[previous_month].add(previous_day)
            if not pending[previous_day] and previous_day not in confirmed[previous_month]:
                commitments[previous_month].remove(previous_day)

        if controller != "unrestricted" and day in confirmed[month]:
            verdict = "confirmed_false_day"
        elif ((controller == "observed_only" and len(confirmed[month]) >= cap)
              or (controller == "reserved" and day not in commitments[month]
                  and len(commitments[month]) >= cap)):
            verdict = "budget"
        else:
            verdict = "declare"
            wrong = call.first_breach_h is not None
            declared.add(day)
            if wrong:
                false.add(day)
            row["false_inside" if wrong else "correct_inside"] += 1
            when = (call.issue + call.first_breach_h * HOUR
                    if feedback == "first_breach" and wrong else call.target)
            heappush(release, (when + delay_h * HOUR, day, wrong))
            pending[day] += 1
            commitments[month].add(day)
            row["peak_committed_days"] = max(row["peak_committed_days"], len(commitments[month]))
            if controller == "reserved" and len(commitments[month]) > cap:
                raise ValueError("monthly reservation invariant")
        row[verdict] += 1
        decisions.append([call.target.isoformat(), call.room, verdict])

    for month, row in by_month.items():
        row["days_with_declarations"] = sum(d.startswith(month) for d in declared)
        row["days_with_false_declarations"] = sum(d.startswith(month) for d in false)
    fields = ("declare", "correct_inside", "false_inside", "days_with_declarations",
              "days_with_false_declarations", "confirmed_false_day", "budget")
    return {"totals": {key: sum(row[key] for row in by_month.values()) for key in fields},
            "months": {m: {key: row[key] for key in (*fields, "peak_committed_days")}
                       for m, row in by_month.items()},
            "decision_sha256": decision_hash(decisions), "eligible": len(decisions),
            "all_months_within_cap": all(row["days_with_false_declarations"] <= cap
                                         for row in by_month.values())}
