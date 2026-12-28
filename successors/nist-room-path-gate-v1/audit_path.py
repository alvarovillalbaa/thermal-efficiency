"""Independently check UTC label roles, path truth and strict calibration."""

import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
import csv
from datetime import datetime, timedelta, timezone
from fractions import Fraction as Q

from run_path import admit, bind, encode, extract_studies, recorded, require

HOUR = timedelta(hours=1)


def literal_table(path, columns):
    with path.open(newline="") as stream:
        reader = csv.reader(stream)
        header = next(reader)
        labels = header.index("Timestamp")
        channels = {room: header.index(name) for room, name in columns.items()}
        rows = {}
        for row in reader:
            instant = datetime.fromisoformat(row[labels])
            require(instant.utcoffset() is not None, "offset in each source timestamp")
            clock = instant.astimezone(timezone.utc)
            require(clock not in rows, "unambiguous literal hourly label")
            rows[clock] = {room: row[column] for room, column in channels.items()}
    return rows


def literal_window(raw, finish, room, lead):
    issue = finish - lead * HOUR
    start = Q(raw[issue - 2 * HOUR][room])
    return start, tuple(Q(raw[issue + step * HOUR][room]) - start for step in range(lead))


def literal_labels(days, raw, lead, limit):
    labels = {}
    for day, rooms in days.items():
        midnight = datetime.fromisoformat(day).replace(tzinfo=timezone.utc)
        labels[day] = {}
        for room, records in rooms.items():
            entries = []
            for hour, record in enumerate(records):
                stale, change = literal_window(raw, midnight + hour * HOUR, room, lead)
                require(stale == record.stale and change == record.changes, "literal CSV origin and all future averages")
                outside = [k for k, value in enumerate(change, 1) if not -limit <= value <= limit]
                entries.append((record.score, lead in outside, min(outside, default=None)))
            labels[day][room] = entries
    return labels


def check_rank(days, cards, budget):
    thresholds = {}
    for name, card in cards.items():
        column = 1 if name == "endpoint" else 2
        daily = [min((r[0] for windows in groups.values() for r in windows if r[column]), default=None)
                 for groups in days.values()]
        rank = ((len(days) + 1) * budget.numerator) // budget.denominator
        finite = sorted(x for x in daily if x is not None)
        active = None if card["strict_cutoff_K"] is None else Q(card["strict_cutoff_K"])
        below = len(finite) if active is None else bisect_left(finite, active)
        require(card["n"] == len(days) and card["rank"] == rank
                and card["calibration_days_below_cutoff"] == below, "literal calibration day and rank counts")
        if rank == 0:
            require(active == 0, "zero rank abstains")
        elif rank > len(finite):
            require(active is None, "infinite rank accepts")
        else:
            require(active is not None and below < rank <= sum(s <= active for s in finite),
                    "literal strict threshold including ties")
        thresholds[name] = active
    return thresholds


def counts(records, thresholds):
    endpoint = sorted(score for score, last, _ in records if last)
    path = sorted(score for score, _, first in records if first is not None)
    all_scores = sorted(r[0] for r in records)
    report = {"roles": len(records), "endpoint_excursions": len(endpoint), "path_excursions": len(path),
              "intermediate_only_excursions": len(path) - len(endpoint)}
    for name, threshold in thresholds.items():
        for label, values in (("declarations", all_scores), ("false_endpoints", endpoint), ("false_paths", path)):
            report[f"{name}_{label}"] = len(values) if threshold is None else bisect_left(values, threshold)
    return report


def verify_scores(period, saved, thresholds):
    days = {}
    rooms = defaultdict(list)
    first_hours = Counter()
    for date, values in period.items():
        combined = [record for records in values.values() for record in records]
        days[date] = counts(combined, thresholds)
        first_hours.update(str(first) for _, _, first in combined if first is not None)
        for room, records in values.items():
            rooms[room].extend(records)
    all_rows = [record for group in rooms.values() for record in group]
    expected = {"days": len(period), "totals": counts(all_rows, thresholds), "daily": days,
                "first_crossing_hours": first_hours, "by_room": {r: counts(v, thresholds) for r, v in rooms.items()},
                "days_with": {k: sum(d[k] > 0 for d in days.values()) for k in next(iter(days.values())) if k != "roles"}}
    require(expected == saved, "independent strict-prefix decision counts")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    *inputs, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    result = recorded(marker, args.study_sha256)
    plan, _, known, _ = inputs
    require(result["study"] == marker["study"] and result["freeze_sha256"] == args.freeze_sha256
            and result["admission"] == known["admission"], "same study and admission")
    days, bodies, columns = extract_studies(*inputs)
    lead, limit, budget = plan["horizon_hours"], Q(plan["excursion_K"]), Q(plan["daily_error_budget"])
    first = literal_labels(days["calibration"], literal_table(bodies["year1"], columns), lead, limit)
    second = literal_labels(days["full_transfer"], literal_table(bodies["year2"], columns), lead, limit)
    matched = {d: second[d] for d in days["matched_transfer"]}
    thresholds = check_rank(first, result["calibration_thresholds"], budget)
    for name, period in (("calibration", first), ("matched_transfer", matched), ("full_transfer", second)):
        verify_scores(period, result["scores"][name], thresholds)
    roles = sum(len(rows) for period in (first, second) for day in period.values() for rows in day.values())
    report = {"status": "PASS", "study_sha256": args.study_sha256, "indoor_source_bodies_checked": 2,
              "unique_room_roles_checked": roles, "literal_origin_values_checked": roles,
              "literal_future_hour_values_checked": lead * roles, "calibration_ranks_checked": 2,
              "period_policy_scores_checked": 6, "inherited_12h_forecast_metric_groups": 16}
    print(encode(report).decode(), end="")


if __name__ == "__main__":
    main()
