"""Replay distinct alert and confirmation latencies on archived NIST paths."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as Q
from heapq import heappop, heappush
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PRIOR = HERE.with_name("nist-room-hour-budget-v1")
sys.path.insert(0, str(PRIOR))
import run_hour_budget as parent
from run_hour_budget import ARMS, FAMILIES, HOUR, claim, digest, encode, load, require
from room_budget import decision_hash

RECEIPT = OWNER / "docs/results/2026/12-02/nist-room-hour-budget-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_dual_delay.py", "audit_dual_delay.py")


def bind():
    plan = load(HERE / "protocol.json")
    require(digest(RECEIPT) == plan["hour_budget_receipt_sha256"], "pinned room-hour budget receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == receipt["independent_audit"]["status"] == "PASS"
            and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()), "verified prior sources")
    old_plan, context, _, method = parent.bind()
    outcome = PRIOR / "results/study.json"
    require(digest(PRIOR / "freeze.json") == receipt["freeze_sha256"]
            and load(PRIOR / "freeze.json") == method and digest(outcome) == receipt["study_sha256"]
            and old_plan["allocations"] == plan["allocations"]
            and old_plan["false_date_cap_per_UTC_month"] == plan["date_cap"]
            and plan["per_day_slots"] in old_plan["room_hour_multipliers"], "pinned budgets and cohort")
    frozen = {"study": plan["study"], "hour_budget_receipt_sha256": plan["hour_budget_receipt_sha256"],
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return plan, old_plan, context, load(outcome), frozen


def replay(calls, clock, delays, allocation, date_cap, daily_slots):
    pending_day, pending_month, wrong_month = Counter(), Counter(), Counter()
    used_dates, confirmed = defaultdict(set), set()
    queue, decisions = [], []
    wrong_on_day, false_by_month = Counter(), Counter()
    correct, burden, peak = 0, Q(0), Q(0)
    for call in calls:
        day = call.target.date().isoformat()
        month = day[:7]
        while queue and queue[0][0] <= call.issue:
            _, label, bad = heappop(queue)
            past_month = label[:7]
            pending_day[label] -= 1
            pending_month[past_month] -= 1
            if bad:
                confirmed.add(label)
                wrong_month[past_month] += 1
            elif pending_day[label] == 0 and label not in confirmed:
                used_dates[past_month].remove(label)

        used = pending_month[month]+wrong_month[month]
        if day in confirmed:
            verdict = "confirmed_false_day"
        elif day not in used_dates[month] and len(used_dates[month]) >= date_cap:
            verdict = "budget"
        elif (used >= date_cap*daily_slots if allocation == "shared_month" else pending_day[day] >= daily_slots):
            verdict = "room_budget"
        else:
            verdict = "declare"
            bad = call.crossing is not None
            raw = call.issue + call.crossing*HOUR if bad and clock == "first_breach" else call.target
            heappush(queue, (raw+delays[0 if bad else 1]*HOUR, day, bad))
            pending_day[day] += 1
            pending_month[month] += 1
            used_dates[month].add(day)
            if bad:
                wrong_on_day[day] += 1
                false_by_month[month] += 1
                burden += call.excess_Kh
                peak = max(peak, call.peak_excess_K)
            else:
                correct += 1
        decisions.append([call.target.isoformat(), call.room, verdict])
    false_days = Counter(d[:7] for d in wrong_on_day)
    max_daily = max(wrong_on_day.values(), default=0)
    max_monthly = max(false_by_month.values(), default=0)
    max_dates = max(false_days.values(), default=0)
    require(max_monthly <= date_cap*daily_slots and max_dates <= date_cap
            and (allocation != "per_day" or max_daily <= daily_slots), "eventual false calls fit all reservations")
    return [correct, sum(false_by_month.values()), max_monthly, max_daily, max_dates, burden, peak, decision_hash(decisions)]


def same_as_old(short, archived):
    total = archived["totals"]
    fields = ("correct_inside", "false_inside")
    return (short[:2] == [total[k] for k in fields] and short[2] == max(x["false_inside"] for x in archived["months"].values())
            and short[3] == total["max_false_room_hours_per_day"]
            and short[4] == max(x["days_with_false_declarations"] for x in archived["months"].values())
            and short[5] == Q(total["false_path_excess_Kh"]) and short[6] == Q(total["peak_false_path_excess_K"])
            and short[7] == archived["decision_sha256"])


def explain(rows):
    differences = [monthly[0]-daily[0] for _, _, monthly, daily in rows]
    pareto = Counter()
    for _, _, shared, per_day in rows:
        a = shared[0] >= per_day[0] and shared[1] <= per_day[1]
        b = per_day[0] >= shared[0] and per_day[1] <= shared[1]
        category = "equal" if a and b else "shared" if a else "per_day" if b else "tradeoff"
        pareto[category] += 1
    return {"correct_difference_shared_minus_day": [min(differences), max(differences)],
            "correct_order_counts": {"shared_more": sum(x > 0 for x in differences),
                                     "per_day_more": sum(x < 0 for x in differences),
                                     "equal": differences.count(0)},
            "correct_false_pareto_counts": dict(pareto)}


def compute(plan, old_plan, context, archived, marker):
    earlier, _, _, pooled, separate = context
    rows = parent.read_calls(old_plan, parent.parent.extract(context))
    require(all(c.issue.minute == c.issue.second == c.issue.microsecond == 0 and c.target == c.issue+12*HOUR
                and c.issue.utcoffset().total_seconds() == 0 for c, _ in rows), "all release comparisons use UTC hours")
    delays = range(plan["maximum_added_delay_h"]+1)
    cohorts = {}
    for score, source in product(ARMS, FAMILIES):
        thresholds = parent.parent.cutoffs(pooled, separate, score, source)
        qualified = []
        for call, scores in rows:
            level = thresholds[f"{call.target.month:02d}:{call.room}"]
            if level is not None and scores[score] <= level:
                qualified.append(call)
        key = f"{score}:{source}"
        clocks = {}
        for clock in earlier["feedback"]:
            grid = []
            for bad, good in product(delays, repeat=2):
                cards = [replay(qualified, clock, (bad, good), mode, plan["date_cap"], plan["per_day_slots"])
                         for mode in plan["allocations"]]
                if bad == good and bad in earlier["extra_label_delay_h"]:
                    base = archived["cards"][key][f"{clock}:{bad}"]["room_hours"]
                    require(all(same_as_old(card, base[f"{mode}:{plan['per_day_slots']}"])
                                for mode, card in zip(plan["allocations"], cards, strict=True)), "same equal-delay replays")
                grid.append([bad, good, *cards])
            clocks[clock] = {"eligible": len(qualified), "grid": grid, "summary": explain(grid)}
        cohorts[key] = clocks
    return marker | {"roster": archived["roster"], "allocations": plan["allocations"],
                     "fields": ["correct", "false", "max_month_false", "max_day_false", "max_month_false_dates",
                                "excess_Kh", "peak_K", "decision_sha256"], "cards": cohorts}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, old_plan, context, archived, method = bind()
    if args.action == "seal":
        require(not OUT.exists() and not FREEZE.exists(), "fresh dual-delay successor")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    pin = args.freeze_sha256
    require(digest(FREEZE) == pin and load(FREEZE) == method, "pinned dual-delay method")
    marker = {"study": method["study"], "freeze_sha256": pin}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, compute(plan, old_plan, context, archived, marker))
        print(digest(result))
        return
    require(load(first) == marker and digest(result) == args.study_sha256, "pinned first dual-delay capture")
    if args.action == "replay":
        require(result.read_bytes() == encode(compute(plan, old_plan, context, archived, marker)), "byte-identical dual-delay replay")
        print(args.study_sha256)
    else:
        from audit_dual_delay import audit
        checks = audit(plan, old_plan, context, archived, load(result), marker)
        sys.stdout.buffer.write(encode(checks | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
