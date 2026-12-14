"""Reconstruct fits by exhaustive partitions and audit issued request tapes."""

import argparse
from datetime import datetime, timedelta
from fractions import Fraction as Q
from hashlib import sha256
import json
from math import ceil

from run_risk import HERE, bind, check_freeze, digest, encode, need, previous, read


HOUR = timedelta(hours=1)
MICRO = 1_000_000


def feature_view(early, tape):
    before = early - HOUR
    if early not in tape or before not in tape:
        return None
    a, b = tape[early].start
    past_a, past_b = tape[before].start
    weather = tape[early].drivers
    return (early.hour, (weather[0] - a) + (weather[0] - b), *weather[1:],
            a - past_a, b - past_b, a - b)


def loss_sum(group):
    return sum(first for _, first, _ in group), sum(second for _, _, second in group)


def partition_tree(group, depth, minimum):
    first_cost, second_cost = loss_sum(group)
    best_cost = min(first_cost, second_cost)
    best = None
    if depth and len(group) >= 2 * minimum:
        for feature, column in enumerate(zip(*(row[0] for row in group), strict=True)):
            for cut in sorted(set(column))[:-1]:
                lower = [row for row in group if row[0][feature] <= cut]
                upper = [row for row in group if row[0][feature] > cut]
                if min(len(lower), len(upper)) < minimum:
                    continue
                cost = min(loss_sum(lower)) + min(loss_sum(upper))
                if cost < best_cost:
                    best_cost, best = cost, (feature, cut, lower, upper)
    if best is None:
        return {"first": first_cost < second_cost, "blocks": len(group),
                "late_minus_early": second_cost - first_cost}
    feature, cut, lower, upper = best
    return {"feature": feature, "at_most": cut, "blocks": len(group),
            "lower": partition_tree(lower, depth - 1, minimum),
            "upper": partition_tree(upper, depth - 1, minimum)}


def leaves(tree, predicates=()):
    if "first" in tree:
        if tree["first"]:
            yield predicates
        return
    key, cut = tree["feature"], tree["at_most"]
    yield from leaves(tree["lower"], (*predicates, (key, cut, True)))
    yield from leaves(tree["upper"], (*predicates, (key, cut, False)))


def stats(errors):
    absolute = sorted(map(abs, errors))
    count = len(absolute)
    return {"MAE_K": Q(sum(absolute), count * MICRO),
            "bias_K": Q(sum(errors), count * MICRO),
            "p95_K": Q(absolute[ceil(Q(95 * count, 100)) - 1], MICRO)}


def audit_calendar(calendar, tape, tree, rows, rooms):
    first_paths = list(leaves(tree))
    schedule, early_count, missing = [], 0, 0
    for first, second in calendar:
        view = feature_view(first, tape)
        early = view is not None and any(
            all((view[key] <= cut) == lower for key, cut, lower in path) for path in first_paths)
        schedule.append(first if early else second)
        early_count += early
        missing += view is None
    chosen = set(schedule)
    record = {"calendar_requests": len(schedule),
              "requests_on_scored_issues": len(chosen.intersection(rows)),
              "request_sha256": sha256("".join(t.isoformat() + "\n" for t in schedule).encode()).hexdigest(),
              "rooms": {room: stats([pair[int(issue in chosen)][i] for issue, pair in rows.items()])
                        for i, room in enumerate(rooms)}}
    return record, {"early": early_count, "second": len(schedule) - early_count,
                    "missing_first_slot_inputs": missing}


def audit(plan, model, margins, calibration, outcome):
    rows, calendars, _, _ = model.period("train")
    tape = model.tapes["train"]
    boundary = datetime.fromisoformat(plan["validation_start_utc"])
    fit_rows = []
    times = set()
    validation = {}
    for phase, calendar in calendars.items():
        for early, late in calendar:
            if late + HOUR >= boundary or early not in rows or late not in rows:
                continue
            view = feature_view(early, tape)
            if view is not None:
                times.update((early, late))
                fit_rows.append((view, (*rows[early][1], *rows[late][0]), (*rows[early][0], *rows[late][1])))
        blocks = [(early, late) for early, late in calendar if early >= boundary]
        subset = {t: rows[t] for t in (t for block in blocks for t in block) if t in rows}
        hourly = {room: stats([pair[1][i] for pair in subset.values()]) for i, room in enumerate(model.rooms)}
        observed = calibration["validation"][str(phase)]
        need(observed == json.loads(encode({"issues": len(subset), "hourly": hourly})),
             "independent validation roster and baseline")
        validation[str(phase)] = blocks, subset, hourly

    cutoffs = tuple(int((stats([rows[t][1][i] for t in times])["p95_K"] + margins[1]) * MICRO)
                    for i in range(len(model.rooms)))
    need(calibration["fit_blocks_pooled"] == len(fit_rows) and calibration["fit_distinct_issues"] == len(times)
         and tuple(calibration["fit_cutoffs_microK"][r] for r in model.rooms) == cutoffs,
         "independent fitting population and cutoffs")
    expected = [("fixed_second", None, None)]
    expected += [(f"depth{depth}/tail{weight}", depth, weight)
                 for depth in plan["depths"] for weight in plan["tail_penalty_mK"]]
    ranks = []
    for (name, depth, weight), trial in zip(expected, calibration["trials"], strict=True):
        need((trial["name"], trial["depth"], trial["tail_penalty_mK"]) == (name, depth, weight),
             "frozen candidate grid")
        tree = {"first": False}
        if depth is not None:
            def loss(errors):
                magnitudes = list(map(abs, errors))
                exceedances = sum(v > limit for v, limit in zip(magnitudes, cutoffs * 2, strict=True))
                return sum(magnitudes) + weight * 1000 * exceedances

            costs = [(view, loss(first), loss(second)) for view, first, second in fit_rows]
            tree = partition_tree(costs, depth, plan["minimum_leaf_blocks"])
        need(tree == trial["tree"], "same greedy optimum and leaf costs by direct partition")
        ratios, maes = [], []
        for phase, (blocks, subset, hourly) in validation.items():
            scores, _ = audit_calendar(blocks, tape, tree, subset, model.rooms)
            need(json.loads(encode(scores)) == trial["validation"][phase], "independent validation request tape")
            for room, metrics in scores["rooms"].items():
                for key, margin in zip(("MAE_K", "p95_K"), margins, strict=True):
                    ratios.append((metrics[key] - hourly[room][key]) / margin)
                maes.append(metrics["MAE_K"])
        rank = max(ratios), sum(maes)
        need(rank == (Q(trial["worst_margin_ratio"]), Q(trial["sum_MAE_K"])), "independent candidate rank")
        ranks.append((*rank, len(ranks), name, tree))

    *_, name, tree = min(ranks, key=lambda item: item[:3])
    need(name == calibration["selection"] == outcome["selected"], "same chronological selection")
    tested = {}
    all_gaps = []
    for year in ("year1", "year2"):
        rows, calendars, _, _ = model.period(year)
        tested[year] = {}
        hourly = {room: stats([pair[1][i] for pair in rows.values()]) for i, room in enumerate(model.rooms)}
        for phase, blocks in calendars.items():
            scores, detail = audit_calendar(blocks, model.tapes[year], tree, rows, model.rooms)
            record = outcome["scores"][year]["phases"][str(phase)]
            need(json.loads(encode(scores)) == record["selected"], "independent test score and schedule")
            passes = {}
            for room, metrics in scores["rooms"].items():
                gap = {key: metrics[key] - hourly[room][key] for key in ("MAE_K", "p95_K")}
                need(json.loads(encode(gap)) == record["penalty_K"][room], "independent test penalty")
                all_gaps.append(tuple(gap.values()))
                passes[room] = gap["MAE_K"] <= margins[0] and gap["p95_K"] <= margins[1]
            need(passes == record["within_both_limits"], "independent test gate")
            tested[year][str(phase)] = detail
    passed = sum(a <= margins[0] and b <= margins[1] for a, b in all_gaps)
    worst = dict(zip(("MAE_K", "p95_K"), map(max, zip(*all_gaps)), strict=True))
    need(outcome["primary"] == json.loads(encode({"criterion_met": passed == len(all_gaps),
         "panels_passing": passed, "panels_total": len(all_gaps), "worst_penalties_K": worst})), "independent aggregate")
    return {"status": "PASS", "study_sha256": digest(HERE / "results/study.json"),
            "candidate_rank_checks": len(ranks), "test_room_calendar_checks": len(all_gaps),
            "test_requests": tested}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    check_freeze(plan, args.freeze_sha256)
    folder = HERE / "results"
    calibration = read(folder / "calibration.json")
    outcome = read(folder / "study.json")
    need(calibration["freeze_sha256"] == outcome["freeze_sha256"] == args.freeze_sha256
         and outcome["selection_sha256"] == digest(folder / "calibration.json"), "same frozen captures")
    need(read(folder / "first-attempt.json") == {"exclusive": True, "freeze_sha256": args.freeze_sha256},
         "exclusive first attempt retained")
    parent_plan, bound = bind(plan)
    model = previous.RoomModel(parent_plan, bound)
    print(encode(audit(plan, model, tuple(map(Q, parent_plan["margins_K"])), calibration, outcome)).decode(), end="")
