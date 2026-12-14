"""Verify release history, selection and reported scores by direct timestamp slicing."""

from bisect import bisect_right
from collections import defaultdict
from datetime import timedelta
from fractions import Fraction
from hashlib import sha256
import json
from statistics import median

from run import HERE, bind, digest, endpoints, load, require


def estimate(points, lead, lag, method, gain, plan):
    window = timedelta(hours=168 if method.endswith("168") else 24)
    ready = [row.issue + timedelta(hours=lead + lag) for row in points]
    gain = Fraction(gain)
    limit = plan["correction_limit_microK"]
    offsets = []
    for point in points:
        start = bisect_right(ready, point.issue - window)
        end = bisect_right(ready, point.issue)
        sample = points[start:end]
        require(all(point.issue - window < ready[i] <= point.issue and points[i].issue < point.issue
                    for i in range(start, end)), "each donor available at issue")
        bias = 0
        if method == "latest24" and sample:
            bias = sample[-1].error
        elif method in ("median24", "median168", "regime168"):
            pool = [row.error for row in sample]
            regime = [row.error for row in sample if row.low_power == point.low_power]
            if method == "regime168" and len(regime) >= plan["regime_median_minimum"]:
                bias = median(regime)
            elif len(pool) >= plan["pooled_median_minimum"]:
                bias = median(pool)
        offsets.append(round(gain * max(-limit, min(limit, Fraction(bias)))))
    return offsets


def inspect(items, recorded):
    base = [point.error for point, _ in items]
    corrected = [point.error - offset for point, offset in items]
    base_abs = sum(abs(x) for x in base)
    corrected_abs = sum(abs(x) for x in corrected)
    scale = 1_000_000 * len(items)
    tape = "".join(f"{row.issue.isoformat()}|{offset}\n" for row, offset in items)
    paired = defaultdict(int)
    for (row, _), old, new in zip(items, base, corrected, strict=True):
        paired[row.issue.date()] += abs(new) - abs(old)
    expected = {
        "issues": len(items), "adjusted_issues": sum(offset != 0 for _, offset in items),
        "base_MAE_K": str(Fraction(base_abs, scale)), "corrected_MAE_K": str(Fraction(corrected_abs, scale)),
        "delta_MAE_K": str(Fraction(corrected_abs - base_abs, scale)), "base_bias_K": str(Fraction(sum(base), scale)),
        "corrected_bias_K": str(Fraction(sum(corrected), scale)),
        "paired_utc_days": {"wins": sum(x < 0 for x in paired.values()),
                            "losses": sum(x > 0 for x in paired.values()),
                            "ties": sum(x == 0 for x in paired.values())},
        "correction_tape_sha256": sha256(tape.encode()).hexdigest(),
    }
    require(recorded == expected, "independent correction tape and all score fields")
    return corrected_abs


def indexed(result):
    return {(group["room"], group["lead_hours"], group["arm"]): group for group in result["groups"]}


def main():
    plan = load(HERE / "protocol.json")
    bound = bind(plan)
    selected_file = HERE / "results/selection.json"
    selection, study = load(selected_file), load(HERE / "results/study.json")
    require(study["selection_sha256"] == digest(selected_file) and study["freeze_sha256"] == selection["freeze_sha256"]
            == digest(HERE / "freeze.json"), "selection and freeze linkage")
    y1, y2 = indexed(selection), indexed(study)
    months = plan["matched_utc_months"]
    lag = plan["target_feedback_release_hours"][0]
    year1_blocks = year2_blocks = 0
    for key, points in endpoints(plan, bound, "year1"):
        policies = [["uncorrected", "0"]] + [[name, gain] for name in plan["candidate_methods"]
                                             for gain in plan["candidate_gains"]]
        registered = y1[key]["candidates"]
        losses = []
        for policy, row in zip(policies, registered, strict=True):
            require(policy == row["policy"], "candidate order")
            offsets = estimate(points, key[1], lag, *policy, plan)
            matched = [(p, c) for p, c in zip(points, offsets, strict=True) if p.issue.month in months]
            losses.append(inspect(matched, {k: v for k, v in row.items() if k != "policy"}))
            year1_blocks += 1
        require(policies[losses.index(min(losses))] == y1[key]["selected"] == y2[key]["selected"],
                "Year 1 selected policy and Year 2 policy match")
    primary = {}
    for key, points in endpoints(plan, bound, "year2"):
        for delay in plan["target_feedback_release_hours"]:
            scores = y2[key]["feedback"][str(delay)]
            offsets = estimate(points, key[1], delay, *y2[key]["selected"], plan)
            items = list(zip(points, offsets, strict=True))
            matched = [item for item in items if item[0].issue.month in months]
            inspect(items, scores["all"])
            inspect(matched, scores["common_months"])
            if delay == lag and key[1:] == (1, "timely_drivers"):
                primary[key[0]] = scores["common_months"]["delta_MAE_K"]
            by_month = defaultdict(list)
            for item in items:
                by_month[item[0].issue.strftime("%Y-%m")].append(item)
            require(by_month.keys() == scores["months"].keys(), "complete monthly partitions")
            for month, partition in by_month.items():
                inspect(partition, scores["months"][month])
            year2_blocks += 2 + len(by_month)
    require(study["primary"] == {"delta_MAE_K": primary,
                                "both_rooms_improved": all(Fraction(x) < 0 for x in primary.values())},
            "strict two-room primary decision")
    print(json.dumps({"status": "PASS", "year1_candidate_score_blocks": year1_blocks,
                      "year2_score_blocks": year2_blocks}))


if __name__ == "__main__":
    main()
