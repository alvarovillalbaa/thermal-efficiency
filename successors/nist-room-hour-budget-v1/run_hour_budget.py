"""Replay the two room-hour allocations on the frozen NIST forecast roster."""

import argparse
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PRIOR = HERE.with_name("nist-room-causal-budget-v1")
sys.path.insert(0, str(PRIOR))
import run_budget as parent
from run_budget import ARMS, FAMILIES, HOUR, claim, digest, encode, load, require
from room_budget import PathCall, simulate

RECEIPT = OWNER / "docs/results/2026/11-28/nist-room-causal-budget-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("README.md", "protocol.json", "room_budget.py", "run_hour_budget.py",
         "audit_hour_budget.py", "tests/test_room_budget.py")


def bind():
    plan = load(HERE / "protocol.json")
    require(digest(RECEIPT) == plan["prior_receipt_sha256"], "pinned causal budget receipt")
    checked = load(RECEIPT)
    pins = checked["files_sha256"]
    require(checked["status"] == "PASS" and
            all(digest(OWNER / p) == h for p, h in pins.items()), "unchanged audited date-budget study")
    context, method = parent.bind()
    prefix = PRIOR.relative_to(OWNER).as_posix()
    marker = parent.admit(method, pins[f"{prefix}/freeze.json"])
    old = parent.recorded(marker, pins[f"{prefix}/results/study.json"])
    require(old["roster"]["target_days"] == plan["target_days"] and old["roster"]["room_hours"] == plan["issue_roles"]
            and old["cap"] == plan["false_date_cap_per_UTC_month"] and plan["allocations"] == ["shared_month", "per_day"],
            "same archived forecast roles and date cap")
    frozen = {"study": plan["study"], "prior_receipt_sha256": plan["prior_receipt_sha256"],
              "files_sha256": {p: digest(HERE / p) for p in FILES}}
    return plan, context, old, frozen


def compare_base(new, old):
    require(new["eligible"] == old["eligible"] and new["decision_sha256"] == old["decision_sha256"]
            and all(new["totals"][k] == v for k, v in old["totals"].items())
            and all(new["months"][m][k] == v for m, fields in old["months"].items() for k, v in fields.items()),
            "date-only replay exactly matches the earlier reservations")


def read_calls(plan, data):
    days, lead, limit, coefficients, peak, *_ = data
    require(lead == plan["horizon_h"] and limit == Q(plan["excursion_K"]), "same measured path and inside band")
    values = parent.parent.score_rows(days, coefficients, peak)
    rows = []
    for day, cases in days.items():
        for case, (room, actual, scores, _) in zip(cases, values[day], strict=True):
            excess = [max(Q(0), abs(v)-limit) for v in case.changes]
            crossing = next((i for i, x in enumerate(excess, 1) if x), None)
            require(room == case.room and case.finish.date().isoformat() == day and len(excess) == lead
                    and bool(crossing) == (actual > limit), "same labels and archived role clock")
            rows.append((PathCall(case.finish-lead*HOUR, case.finish, room, crossing, sum(excess), max(excess)), scores))
    rows.sort(key=lambda x: (x[0].issue, x[0].room))
    require(len(days) == plan["target_days"] and len(rows) == plan["issue_roles"] and
            len({(c.issue, c.room) for c, _ in rows}) == len(rows), "unique complete issue roles")
    return rows


def compute(plan, context, old, data, marker):
    old_plan, _, _, pooled, separate = context
    rows = read_calls(plan, data)
    months = old["roster"]["months"]
    cap = plan["false_date_cap_per_UTC_month"]
    all_cards = {}
    for score, source in product(ARMS, FAMILIES):
        thresholds = parent.cutoffs(pooled, separate, score, source)
        qualified = []
        for call, scores in rows:
            level = thresholds[f"{call.target.month:02d}:{call.room}"]
            if level is not None and scores[score] <= level:
                qualified.append(call)
        key = f"{score}:{source}"
        clocks = {}
        for clock, delay in product(old_plan["feedback"], old_plan["extra_label_delay_h"]):
            baseline = simulate(qualified, months, cap, None, "date_only", clock, delay)
            compare_base(baseline, old["cards"][key]["controllers"][f"{clock}:{delay}:reserved"])
            arms = {f"{allocation}:{k}": simulate(qualified, months, cap, k, allocation, clock, delay)
                    for allocation, k in product(plan["allocations"], plan["room_hour_multipliers"])}
            clocks[f"{clock}:{delay}"] = {"date_only": baseline, "room_hours": arms}
        all_cards[key] = clocks
    return marker | {"roster": old["roster"], "date_cap": cap, "cards": all_cards}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, context, old, method = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh room-hour experiment")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    require(digest(FREEZE) == args.freeze_sha256 and load(FREEZE) == method, "pinned room-hour method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, compute(plan, context, old, parent.extract(context), marker))
        print(digest(result))
        return
    require(load(first) == marker and digest(result) == args.study_sha256, "pinned first room-hour capture")
    if args.action == "replay":
        require(result.read_bytes() == encode(compute(plan, context, old, parent.extract(context), marker)),
                "byte-identical room-hour result")
        print(args.study_sha256)
    else:
        from audit_hour_budget import audit
        outcome = audit(plan, context, old, parent.extract(context), marker, load(result))
        sys.stdout.buffer.write(encode(outcome | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
