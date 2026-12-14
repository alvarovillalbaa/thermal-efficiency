"""Verify every decomposition by traversing its possible change orders."""

from fractions import Fraction as Q
from itertools import permutations
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
BITS = {"weather": 1, "hvac": 2, "coefficients": 4}
PARTS = ("frequency_shift_K", "within_stratum_shift_K", "lower_support_shift_K")


def permutations_averaged(losses):
    result = dict.fromkeys(BITS, Q(0))
    for order in permutations(BITS):
        previous = 0
        for f in order:
            next_state = previous + BITS[f]
            result[f] += (losses[next_state] - losses[previous]) / 6
            previous = next_state
        assert previous == 7
    return result


def mix_paths(group, overlap):
    totals = group["total_issues"]
    counts = [0, 0]
    supported = [0, 0]
    differences = [Q(0), Q(0)]
    out = [Q(0), Q(0), Q(0)]
    for row in group["cells"].values():
        n, m = row["issues"]
        a, b = map(Q, row["total_paired_error_difference_K"])
        weighted_old, weighted_new = a / totals[0], b / totals[1]
        counts[0] += n
        counts[1] += m
        differences[0] += weighted_old
        differences[1] += weighted_new
        if n >= overlap and m >= overlap:
            assert row["supported"]
            supported[0] += n
            supported[1] += m
            new_weights = Q(m, totals[1]) * a / n
            old_weights = Q(n, totals[0]) * b / m
            freq = ((new_weights - weighted_old) + (weighted_new - old_weights)) / 2
            within = ((old_weights - weighted_old) + (weighted_new - new_weights)) / 2
            values = (freq, within, Q(0))
        else:
            assert not row["supported"]
            values = (Q(0), Q(0), weighted_new - weighted_old)
        assert tuple(Q(row[k]) for k in PARTS) == values
        out = [old + new for old, new in zip(out, values, strict=True)]
    assert counts == totals and supported == group["supported_issues"]
    assert out == [Q(group[k]) for k in PARTS]
    assert differences[1] - differences[0] == sum(out) == Q(group["total_shift_K"])
    return differences


def verify():
    plan = json.loads((HERE / "protocol.json").read_bytes())
    result = json.loads((HERE / "results/study.json").read_bytes())
    summaries = groups = cells = 0
    for room in result["rooms"].values():
        for each in room.values():
            for year in ("year1", "year2"):
                for data in each[year].values():
                    losses = list(map(Q, data["factorial_MAE_K"]))
                    assert permutations_averaged(losses) == {k: Q(v) for k, v in data["contributions_K"].items()}
                    assert losses[7] - losses[0] == Q(data["total_K"])
                    summaries += 1
            comparison = each["cross_year_common_months"]
            y1, y2 = (each[y]["common_months"] for y in ("year1", "year2"))
            for k, v in comparison["factor_shift_K"].items():
                assert Q(v) == Q(y2["contributions_K"][k]) - Q(y1["contributions_K"][k])
            for data in comparison["composition"].values():
                assert mix_paths(data, plan["minimum_overlap_issues_per_year"]) == [Q(y["total_K"]) for y in (y1, y2)]
                assert Q(data["total_shift_K"]) == Q(comparison["total_shift_K"])
                groups += 1
                cells += len(data["cells"])
    return {"status": "PASS", "factorial_summaries": summaries, "orders": summaries * 6,
            "mix_decompositions": groups, "strata_with_both_change_orders_checked": cells}


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True))
