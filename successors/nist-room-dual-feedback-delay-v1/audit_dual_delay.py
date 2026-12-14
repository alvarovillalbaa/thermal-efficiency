"""Rebuild archived forecasts and audit each delay pair from accepted history."""

from collections import Counter, defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json

from audit_peak import literal_case, literal_table
from run_dual_delay import ARMS, FAMILIES, encode, explain, parent, require, same_as_old


def archive(context, old_plan):
    days, lead, limit, coeff, fitted, source, columns = parent.parent.extract(context)
    require(len(days) == old_plan["target_days"] and lead == old_plan["horizon_h"] == 12
            and limit == Q(old_plan["excursion_K"]), "same archive support")
    raw = {name: literal_table(source[name], fields) for name, fields in columns.items()}
    records = []
    for cases in days.values():
        for case in cases:
            _, predictors = literal_case(raw, case, lead)
            end, name = case.finish, case.room
            require(end.utcoffset().total_seconds() == 0 and end.minute == end.second == end.microsecond == 0,
                    "literal observations and endpoints use integral UTC hours")
            hour = end.toordinal()*24 + end.hour
            future = [max(Q(0), abs(v)-limit) for v in case.changes]
            first = next((h for h, excess in enumerate(future, start=1) if excess > 0), None)
            leads = [abs(sum(w*x for w, x in zip(coeff[name][h], predictors, strict=True))) for h in (1, 3, 6, 12)]
            peak = sum(w*x for w, x in zip(fitted[name], predictors, strict=True))
            scores = dict(zip(ARMS, (leads[-1], max(leads), max(Q(0), peak)), strict=True))
            records.append((end, name, hour, first, sum(future), max(future), scores))
    records.sort()
    require(len(records) == old_plan["issue_roles"] and len({r[:2] for r in records}) == len(records),
            "literal complete role roster")
    return records


def history_replay(rows, clock, latency, choice, dates, daily):
    records, decisions = defaultdict(list), []
    for end, room, hour, first, excess, temperature in rows:
        target = end.date().isoformat()
        issue = hour-12
        history = records[target[:7]]
        pending = [day for settled, day, *_ in history if settled > issue]
        known_false = {day for settled, day, wrong, *_ in history if settled <= issue and wrong}
        if target in known_false:
            verdict = "confirmed_false_day"
        elif len(known_false.union(pending, [target])) > dates:
            verdict = "budget"
        else:
            occupied = sum(settled > issue or wrong for settled, _, wrong, *_ in history)
            full = occupied >= dates*daily if choice == "shared_month" else pending.count(target) >= daily
            if full:
                verdict = "room_budget"
            else:
                verdict = "declare"
                wrong = first is not None
                observation = issue+first if wrong and clock == "first_breach" else hour
                history.append((observation+latency[0 if wrong else 1], target, wrong, excess, temperature))
        decisions.append([end.isoformat(), room, verdict])
    correct, false, peak_day, peak_month, peak_dates = 0, 0, 0, 0, 0
    degree_hours = peak = Q(0)
    for history in records.values():
        wrong = [(day, excess, temperature) for _, day, bad, excess, temperature in history if bad]
        by_day = Counter(day for day, _, _ in wrong)
        require(len(wrong) <= dates*daily and len(by_day) <= dates
                and (choice != "per_day" or all(n <= daily for n in by_day.values())),
                "all eventual false declarations lie inside the respective caps")
        correct += len(history)-len(wrong)
        false += len(wrong)
        peak_month = max(peak_month, len(wrong))
        peak_dates = max(peak_dates, len(by_day))
        peak_day = max(peak_day, *by_day.values()) if by_day else peak_day
        degree_hours += sum(x for _, x, _ in wrong)
        peak = max(peak, *(p for _, _, p in wrong)) if wrong else peak
    pin = sha256(json.dumps(decisions, separators=(",", ":")).encode()).hexdigest()
    return [correct, false, peak_month, peak_day, peak_dates, degree_hours, peak, pin]


def audit(plan, old_plan, context, archived, saved, marker):
    earlier, _, _, pooled, separate = context
    rows = archive(context, old_plan)
    require(all(saved[k] == v for k, v in marker.items()) and saved["roster"] == archived["roster"]
            and saved["allocations"] == plan["allocations"] and saved["cards"].keys() == archived["cards"].keys()
            and saved["fields"] == ["correct", "false", "max_month_false", "max_day_false", "max_month_false_dates",
                                    "excess_Kh", "peak_K", "decision_sha256"], "same declared result and archive")
    delays = list(product(range(plan["maximum_added_delay_h"]+1), repeat=2))
    counts = Counter()
    for score, source in product(ARMS, FAMILIES):
        key = f"{score}:{source}"
        qualified = []
        for end, room, hour, first, excess, peak, values in rows:
            month = end.strftime("%m")
            thresholds = (pooled["scores"][score]["month_room"]["year1_selection"]["thresholds_K"] if source == FAMILIES[0]
                          else separate["scores"][score]["by_month"][month]["year1_cutoffs_K"])
            level = thresholds[f"{month}:{room}"]
            if level is not None and values[score] <= Q(level):
                qualified.append((end, room, hour, first, excess, peak))
        card = saved["cards"][key]
        require(card.keys() == set(earlier["feedback"]), "both causal result clocks retained")
        for clock in earlier["feedback"]:
            clock_card = card[clock]
            require(clock_card["eligible"] == len(qualified), "same eligible forecast set")
            for latency, registration in zip(delays, clock_card["grid"], strict=True):
                require(registration[:2] == list(latency), "complete two-dimensional latency roster")
                for mode, packed in zip(plan["allocations"], registration[2:], strict=True):
                    result = history_replay(qualified, clock, latency, mode, plan["date_cap"], plan["per_day_slots"])
                    require(encode(result) == encode(packed), "same chronological admissions and severity")
                    if latency[0] == latency[1] and latency[0] in earlier["extra_label_delay_h"]:
                        old = archived["cards"][key][f"{clock}:{latency[0]}"]["room_hours"][f"{mode}:{plan['per_day_slots']}"]
                        require(same_as_old(result, old), "same inherited equal-delay checkpoint")
                        counts["inherited_delay_replays"] += 1
                    counts["policy_replays_verified"] += 1
                    counts["forecasts_audited"] += len(qualified)
                counts["delay_clock_score_pairs"] += 1
            require(clock_card["summary"] == explain(clock_card["grid"]), "same coverage and Pareto summaries")
    return {"status": "PASS", **counts, "literal_issue_roles": len(rows),
            "literal_future_hour_values": len(rows)*old_plan["horizon_h"]}
