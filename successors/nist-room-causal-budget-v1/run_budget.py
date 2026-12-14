"""Replay the registered daily budget controllers on the frozen NIST forecasts."""

from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import sys

from budget import Call, HOUR, simulate

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
GUARD = HERE.with_name("nist-room-month-guard-v1")
RECEIPT = OWNER / "docs/results/2026/11-28/nist-room-calendar-budget-verification.json"
OUT = HERE / "results"
FREEZE = HERE / "freeze.json"
METHOD = ("README.md", "protocol.json", "budget.py", "run_budget.py", "audit_budget.py",
          "tests/test_budget.py")
FAMILIES = ("pooled_month_room", "separate_month_room")

sys.path.insert(0, str(GUARD))
import run_guard as guard
from run_guard import ARMS, claim, cli, digest, encode, load, parent, require


def bind():
    plan = load(HERE / "protocol.json")
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned retrospective score receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS" and
            all(digest(OWNER / file) == h for file, h in receipt["files_sha256"].items()),
            "unchanged audited threshold policies")
    _, bound, peak, pooled, guard_freeze = guard.bind()
    pins = {x["path"]: x for x in receipt["studies"]}[GUARD.relative_to(OWNER).as_posix()]
    separate = guard.recorded(guard.admission(guard_freeze, pins["freeze_sha256"]), pins["study_sha256"])
    require(pooled["status"] == separate["status"] == "PASS" and
            tuple(plan["score_cutoff_sources"]) == FAMILIES and
            plan["budget_false_target_days_per_utc_month"] ==
            min(p["year1_fit_budget"] for p in separate["scores"]["endpoint"]["by_month"].values()),
            "same registered score families and absolute calibration-derived budget")
    method = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "files_sha256": {file: digest(HERE / file) for file in METHOD}}
    return (plan, bound, peak, pooled, separate), method


def cutoffs(pooled, monthly, score, family):
    if family == FAMILIES[0]:
        raw = pooled["scores"][score]["month_room"]["year1_selection"]["thresholds_K"]
    else:
        raw = {key: value for row in monthly["scores"][score]["by_month"].values()
               for key, value in row["year1_cutoffs_K"].items()}
    return {key: None if value is None else Q(value) for key, value in raw.items()}


def extract(context):
    _, bound, peak, *_ = context
    _, groups, coefficients, sources, columns = parent.extract(bound)
    days = groups["matched_transfer"]
    lead = bound[0]["horizon_hours"]
    limit = Q(bound[0]["excursion_K"])
    signed = guard.previous.frozen_peak(peak)
    return days, lead, limit, coefficients, signed, sources["year2"], columns


def compute(context, inputs, marker):
    plan, _, _, pooled, separate = context
    days, lead, limit, coefficients, peak, *_ = inputs
    cap = plan["budget_false_target_days_per_utc_month"]
    scored = parent.score_rows(days, coefficients, peak)
    roles = []
    for day, cases in days.items():
        for c, (room, actual, scores, _) in zip(cases, scored[day], strict=True):
            require(c.room == room and c.finish.date().isoformat() == day and len(c.changes) == lead,
                    "same temporal forecast role and path")
            breach = next((i for i, value in enumerate(c.changes, 1) if abs(value) > limit), None)
            require((breach is not None) == (actual > limit), "same 12-hour path label")
            roles.append((Call(c.finish - lead * HOUR, c.finish, room, breach), scores))
    roles.sort(key=lambda row: (row[0].issue, row[0].room))
    months = sorted({d[:7] for d in days})
    require(len(days) == 132 and len(roles) == 6336 and lead == 12, "full registered test roster")
    roster = {"target_days": len(days), "room_hours": len(roles), "months": months,
              "first_issue_utc": roles[0][0].issue.isoformat(), "last_issue_utc": roles[-1][0].issue.isoformat()}
    cards = {}
    for score, family in product(ARMS, FAMILIES):
        thresholds = cutoffs(pooled, separate, score, family)
        qualified = []
        for call, values in roles:
            level = thresholds[f"{call.target.month:02d}:{call.room}"]
            if level is not None and values[score] <= level:
                qualified.append(call)
        baseline = simulate(qualified, months, cap, "unrestricted", "endpoint", 0)
        old_key = "year2_prior_pooled_transfer" if family == FAMILIES[0] else "year2_guarded_transfer"
        old = separate["scores"][score]["year2_totals"][old_key]
        totals = baseline["totals"]
        require(all(totals["declare" if k == "declarations" else k] == v for k, v in old.items()),
                "unrestricted replay reproduces archived transfer")
        arms = {}
        for feedback, delay, mode in product(plan["feedback"], plan["extra_label_delay_h"], plan["controllers"]):
            measured = simulate(qualified, months, cap, mode, feedback, delay)
            if mode == "reserved":
                require(measured["all_months_within_cap"], "reserved monthly false-day cap")
            arms[f"{feedback}:{delay}:{mode}"] = measured
        cards[f"{score}:{family}"] = {"unrestricted": baseline, "controllers": arms}
    return marker | {"status": "PASS", "roster": roster, "cap": cap, "cards": cards}


def admit(method, pin):
    require(digest(FREEZE) == pin and load(FREEZE) == method, "externally pinned causal budget")
    return {"study": method["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    require(digest(path) == pin and load(OUT / "first-attempt.json") == marker,
            "externally pinned budget capture")
    return load(path)


if __name__ == "__main__":
    args = cli(actions=True)
    context, method = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh budget experiment")
        claim(FREEZE, method)
        print(digest(FREEZE))
    else:
        marker = admit(method, args.freeze_sha256)
        if args.action == "capture":
            OUT.mkdir()
            claim(OUT / "first-attempt.json", marker)
            claim(OUT / "study.json", compute(context, extract(context), marker))
        else:
            archive = recorded(marker, args.study_sha256)
            require(encode(archive) == encode(compute(context, extract(context), marker)),
                    "byte-identical causal budget")
        print(digest(OUT / "study.json"))
