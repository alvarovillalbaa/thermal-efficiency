"""Audit cutoff ranks and endpoint counts with independent sorting."""

import argparse
from bisect import bisect_left

from run_gate import admit, bind, encode, outcome, recorded, require, samples


def critical_dates(days, rooms, arm, limit, by_room):
    result = {key.room: [] for key in rooms} if by_room else {"both": []}
    for day in days.values():
        worst = {}
        for key in rooms:
            excursions = [abs(e["persistence"] - e[arm])
                          for e in day[key] if not -limit <= -e["persistence"] <= limit]
            worst[key.room] = min(excursions, default=None)
        if by_room:
            for key, value in worst.items():
                result[key].append(value)
        else:
            result["both"].append(min((v for v in worst.values() if v is not None), default=None))
    return result


def audit_rank(values, budget):
    n = len(values)
    rank = (n + 1) * budget.numerator // budget.denominator
    descending = sorted((v for v in values if v is not None), reverse=True)
    value = 0 if rank == 0 else descending[-rank] if rank <= len(descending) else None
    below = sum(v is not None and (value is None or v < value) for v in values)
    at_or_below = sum(value is None or (v is not None and v <= value) for v in values)
    require(below < rank <= at_or_below if rank else below == 0, "rank and strict cutoff ties")
    return {"n": n, "rank": rank, "strict_cutoff_K": value, "calibration_days_below_cutoff": below}


def sorted_counts(days, rooms, arm, limit, thresholds):
    daily = {}
    counts = {r.room: {"roles": 0, "declarations": 0, "false_declarations": 0} for r in rooms}
    for name, day in days.items():
        issued = mistakes = 0
        for key in rooms:
            scored = [(abs(e["persistence"] - e[arm]), -e["persistence"]) for e in day[key]]
            all_scores = sorted(s for s, _ in scored)
            bad_scores = sorted(s for s, actual in scored if actual < -limit or actual > limit)
            t = thresholds.get(key.room, thresholds.get("both"))
            a = len(all_scores) if t is None else bisect_left(all_scores, t)
            b = len(bad_scores) if t is None else bisect_left(bad_scores, t)
            counts[key.room]["roles"] += len(scored)
            counts[key.room]["declarations"] += a
            counts[key.room]["false_declarations"] += b
            issued += a
            mistakes += b
        daily[name] = [issued, mistakes]
    selected = [day for day in daily.values() if day[0]]
    return {"days": len(daily), "days_with_declarations": len(selected),
            "days_with_false_declarations": len([day for day in selected if day[1]]),
            "roles": sum(c["roles"] for c in counts.values()),
            "declarations": sum(day[0] for day in selected), "false_declarations": sum(day[1] for day in selected),
            "by_room": counts, "daily_counts": daily}


def audit(plan, parents, predecessor, saved, pin):
    data = samples(plan, parents, predecessor)
    expected = outcome(plan, predecessor, pin, data, breakpoints=critical_dates, ranker=audit_rank, scoring=sorted_counts)
    require(encode(expected) == encode(saved), "independently ranked and counted study")
    ranks = comparisons = roles = 0
    for arm in saved["decisions"].values():
        for mode in arm.values():
            for result in mode.values():
                thresholds = result["calibration_thresholds"]
                ranks += len(thresholds)
                upper = sum(row["calibration_days_below_cutoff"] for row in thresholds.values())
                require(result["scores"]["calibration"]["days_with_false_declarations"] <= upper,
                        "shared or union calibration-day accounting")
                comparisons += len(result["scores"])
                roles += sum(row["roles"] for row in result["scores"].values())
    return {"status": "PASS", "threshold_ranks_checked": ranks, "period_policy_scores_checked": comparisons,
            "endpoint_classifications_checked": roles, "parent_metric_groups_reconciled": data[3]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    plan, parents, predecessor, freeze = bind()
    result = recorded(admit(freeze, args.freeze_sha256), args.study_sha256)
    print(encode(audit(plan, parents, predecessor, result, args.freeze_sha256) | {
        "study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
