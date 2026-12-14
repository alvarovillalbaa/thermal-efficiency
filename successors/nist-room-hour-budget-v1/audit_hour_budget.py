"""Rebuild literal forecasts and replay room-hour limits with an event history."""

from collections import Counter, defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json

from audit_peak import HOUR, literal_case, literal_table
from run_budget import ARMS, FAMILIES, encode, require


def verify_policy(rows, months, date_cap, slots, allocation, clock, delay):
    history, decisions, holds = defaultdict(list), [], defaultdict(Counter)
    for finish, room, crossing, burden, peak in rows:
        day = finish.date().isoformat()
        month = day[:7]
        issue = finish-12*HOUR
        earlier = history[month]
        open_calls = [d for t, d, *_ in earlier if t > issue]
        observed_false = [d for t, d, bad, *_ in earlier if t <= issue and bad]
        live = set(open_calls + observed_false)
        used_month = len(open_calls) + len(observed_false)
        used_day = open_calls.count(day)

        if day in observed_false:
            verdict = "confirmed_false_day"
        elif len(live | {day}) > date_cap:
            verdict = "budget"
        elif ((allocation == "shared_month" and used_month == slots*date_cap)
              or (allocation == "per_day" and used_day == slots)):
            verdict = "room_budget"
        else:
            verdict = "declare"
            end = issue+crossing*HOUR if crossing and clock == "first_breach" else finish
            earlier.append((end+delay*HOUR, day, crossing is not None, burden, peak))
            holds[month]["peak_committed_days"] = max(holds[month]["peak_committed_days"], len(live | {day}))
            holds[month]["peak_occupied_room_hours_per_month"] = max(holds[month]["peak_occupied_room_hours_per_month"], used_month+1)
            holds[month]["peak_occupied_room_hours_per_day"] = max(holds[month]["peak_occupied_room_hours_per_day"], used_day+1)
            require(len(live | {day}) <= date_cap and (slots is None or used_month < slots*date_cap)
                    and (allocation != "per_day" or used_day < slots), "each reservation fits at its issue time")
        decisions.append([finish.isoformat(), room, verdict])
        holds[month][verdict] += 1

    summaries = {}
    for month in months:
        accepted = history[month]
        wrong = [(day, burden, peak) for _, day, bad, burden, peak in accepted if bad]
        by_date = Counter(day for day, _, _ in wrong)
        maximum = max(by_date.values(), default=0)
        require(len(by_date) <= date_cap and (slots is None or len(wrong) <= date_cap*slots)
                and (allocation != "per_day" or maximum <= slots), "released and pending false labels both fit")
        row = holds[month]
        summaries[month] = {
            "declare": len(accepted), "correct_inside": len(accepted)-len(wrong), "false_inside": len(wrong),
            "days_with_declarations": len({day for _, day, *_ in accepted}), "days_with_false_declarations": len(by_date),
            "confirmed_false_day": row["confirmed_false_day"], "budget": row["budget"], "room_budget": row["room_budget"],
            "false_path_excess_Kh": sum((burden for _, burden, _ in wrong), Q(0)),
            "max_false_room_hours_per_day": maximum, "peak_committed_days": row["peak_committed_days"],
            "peak_occupied_room_hours_per_month": row["peak_occupied_room_hours_per_month"],
            "peak_occupied_room_hours_per_day": row["peak_occupied_room_hours_per_day"],
            "peak_false_path_excess_K": max((peak for _, _, peak in wrong), default=Q(0))}
    total = {}
    for k in summaries[months[0]]:
        values = [row[k] for row in summaries.values()]
        total[k] = max(values) if k.startswith(("peak_", "max_")) else sum(values)
    return {"eligible": len(rows), "months": summaries, "totals": total,
            "decision_sha256": sha256(json.dumps(decisions, separators=(",", ":")).encode()).hexdigest()}


def audit(plan, context, old, data, marker, capture):
    old_plan, _, _, pooled, separate = context
    days, lead, limit, coeff, fitted, source, columns = data
    raw = {name: literal_table(source[name], fields) for name, fields in columns.items()}
    records = []
    for cases in days.values():
        for case in cases:
            _, x = literal_case(raw, case, lead)
            exceed = tuple(max(abs(delta)-limit, Q(0)) for delta in case.changes)
            steps = [h for h, excess in enumerate(exceed, start=1) if excess > 0]
            leads = [abs(sum(weights*u for weights, u in zip(coeff[case.room][h], x, strict=True)))
                     for h in (1, 3, 6, 12)]
            direct = sum(weights*u for weights, u in zip(fitted[case.room], x, strict=True))
            row = (case.finish, case.room, min(steps, default=None), sum(exceed), max(exceed))
            records.append((row, dict(zip(ARMS, (leads[-1], max(leads), max(0, direct)), strict=True))))
    records.sort()
    months = sorted({day[:7] for day in days})
    cap = plan["false_date_cap_per_UTC_month"]
    require(len(records) == plan["issue_roles"] and len(days) == plan["target_days"] and
            lead == plan["horizon_h"] and limit == Q(plan["excursion_K"]) and
            capture["roster"] == old["roster"] and capture["roster"]["months"] == months and capture["date_cap"] == cap
            and all(capture[k] == v for k, v in marker.items()), "unchanged literal roster and forecast bands")
    require(capture["cards"].keys() == {f"{s}:{f}" for s, f in product(ARMS, FAMILIES)}, "all scores and cutoff families")
    clocks = list(product(old_plan["feedback"], old_plan["extra_label_delay_h"]))
    policies = list(product(plan["allocations"], plan["room_hour_multipliers"]))
    counts = Counter()
    for score, family in product(ARMS, FAMILIES):
        key = f"{score}:{family}"
        slices = capture["cards"][key]
        require(slices.keys() == {f"{f}:{d}" for f, d in clocks}, "all clocks and delays")
        eligible = []
        for row, values in records:
            finish, room, *_ = row
            month = finish.strftime("%m")
            group = (pooled["scores"][score]["month_room"]["year1_selection"]["thresholds_K"] if family == FAMILIES[0]
                     else separate["scores"][score]["by_month"][month]["year1_cutoffs_K"])
            level = group[f"{month}:{room}"]
            if level is not None and values[score] <= Q(level):
                eligible.append(row)
        for clock, delay in clocks:
            found = slices[f"{clock}:{delay}"]
            date_only = verify_policy(eligible, months, cap, None, "date_only", clock, delay)
            earlier = old["cards"][key]["controllers"][f"{clock}:{delay}:reserved"]
            require(encode(date_only) == encode(found["date_only"]) and date_only["decision_sha256"] == earlier["decision_sha256"],
                    "literal base policy and earlier decision digest")
            counts["date_only_replays"] += 1
            require(found["room_hours"].keys() == {f"{m}:{k}" for m, k in policies}, "all room-hour allocations")
            for mode, multiplier in policies:
                check = verify_policy(eligible, months, cap, multiplier, mode, clock, delay)
                require(encode(check) == encode(found["room_hours"][f"{mode}:{multiplier}"]),
                        "same admission digest, reservation counts and measured excursion totals")
                counts["room_hour_replays"] += 1
                counts["room_hour_policy_decisions_checked"] += len(eligible)
    return {"status": "PASS", **counts, "literal_issue_roles": len(records), "literal_future_hour_values": lead*len(records)}
