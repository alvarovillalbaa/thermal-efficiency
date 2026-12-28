"""Verify the source rows and ratio bounds using feasible vertices and duals."""

from collections import Counter
import csv
from fractions import Fraction as Q
from itertools import combinations

from run_weather import HERE, bound, load_table, need


def second_table(plan):
    with (HERE / "table12-doe.tsv").open(newline="") as file:
        header, *rows = csv.reader(file, delimiter="\t", strict=True)
    need(header == ["site", "total_hours", "auxiliary_hours", "share_of_heating_percent"], "separate source layout")
    result = {}
    for site, total, hours, percent in rows:
        columns = dict(zip(plan["all_bins_F"], zip(hours.split(), percent.split(), strict=True), strict=True))
        need(int(site) not in result, "unique source site")
        result[int(site)] = total, columns
    return result


def printed_box(hours, share, rounding):
    step = Q(1, 10) if "." in hours or rounding == "tenths_for_all_aux_hours" else Q(1)
    a = Q(hours)
    ratio = Q(share)/100
    return max(0, a-step/2), a+step/2, max(0, ratio-Q("0.0005")), min(1, ratio+Q("0.0005"))


def polygon(box, cap):
    low, high, p, q = box
    # Each inequality is of the form g*H + j*A <= k.
    sides = ((-1, 0, 0), (1, 0, cap), (0, -1, -low), (0, 1, high), (p, -1, 0), (-q, 1, 0))
    points = set()
    for (a, b, c), (d, e, f) in combinations(sides, 2):
        det = a*e-d*b
        if det:
            h, u = Q(c*e-f*b, det), Q(a*f-d*c, det)
            if all(g*h+j*u <= k for g, j, k in sides):
                points.add((h, u))
    need(points, "each displayed runtime box has feasible vertices")
    return points


def verify_bound(card, boxes, cap, side, counts):
    r, multiplier = (Q(card[key]) for key in ("ratio", "hours_cap_multiplier"))
    need(0 <= r <= 1 and multiplier >= 0 and card["fractional_steps"] > 0, "valid ratio and shadow price")
    witness = card["witness_h_and_a"]
    need(witness.keys() == boxes.keys(), "complete matched-bin witness")
    h_total = a_total = Q(0)
    for name, box in boxes.items():
        h, a = map(Q, witness[name])
        low, high, p, q = box
        need(0 <= h <= cap and low <= a <= high and p*h <= a <= q*h, "original runtime inequalities")
        chosen = side*(a-r*h)+multiplier*h
        for at, aux in polygon(box, cap):
            need(chosen <= side*(aux-r*at)+multiplier*at, "supporting line certified at literal feasible vertex")
            counts["supporting_vertices_checked"] += 1
        h_total += h
        a_total += a
    need(0 < h_total <= cap and a_total == r*h_total, "attaining or limiting site ratio")
    need(multiplier*(cap-h_total) == 0, "complementary slackness for total hours")
    counts["site_ratio_bounds_checked"] += 1
    return r


def sign(band):
    return 1 if min(band) > 0 else -1 if max(band) < 0 else 0


def pair_checks(saved, source, counts):
    totals = Counter()
    for (a, b), row in zip(combinations(sorted(source), 2), saved["pairs"], strict=True):
        need(row["sites"] == [a, b], "every all-electric pair present once")
        first_observed, first_areas = source[a]
        second_observed, second_areas = source[b]
        first_rank = [u-v for u in first_observed for v in second_observed]
        per_bin = [[u-v for u in area for v in other]
                   for area, other in zip(first_areas, second_areas, strict=True)]
        equal_low = sum(min(d) for d in per_bin)/len(per_bin)
        equal_high = sum(max(d) for d in per_bin)/len(per_bin)
        endpoints = {"observed_difference": (min(first_rank), max(first_rank)),
                     "equal_bin_difference": (equal_low, equal_high),
                     "any_shared_mix_difference": (min(map(min, per_bin)), max(map(max, per_bin)))}
        for field, interval in endpoints.items():
            need(tuple(map(Q, row[field])) == interval, "verified pairwise weather-weight contrast")
        flipped = sign(first_rank)*sign([equal_low, equal_high]) == -1
        bins_opposed = any(min(d) > 0 for d in per_bin) and any(max(d) < 0 for d in per_bin)
        need(row["equal_bin_reversal"] == flipped and row["opposite_order_in_two_bins"] == bins_opposed,
             "guaranteed contrast sign or reversal")
        totals["pairs"] += 1
        totals["equal_bin_reversals"] += flipped
        totals["opposite_order_across_bins"] += bins_opposed
        totals["guaranteed_same_order_for_all_shared_mixes"] += sign(endpoints["any_shared_mix_difference"]) != 0
        counts["site_pair_roles_checked"] += 1
    need(totals == saved["pair_summary"], "literal pair counts")


def toy():
    boxes = {"a": (Q(2), Q(2), Q(1, 10), Q(1, 2)), "b": (Q(1), Q(1), Q(1, 4), Q(1, 2))}
    counts = Counter()
    for side, expected in ((1, Q(3, 10)), (-1, Q(1, 2))):
        observed = verify_bound(bound(boxes, Q(10), side), boxes, Q(10), side, counts)
        need(observed == expected, "hand-computed two-temperature ratio with binding hours cap")
    boxes = {"a": (Q(0), Q(1), Q(0), Q(1, 3)), "b": (Q(1), Q(2), Q(1, 2), Q(1))}
    for side, expected in ((1, Q(1, 5)), (-1, Q(1))):
        observed = verify_bound(bound(boxes, Q(5), side), boxes, Q(5), side, counts)
        need(observed == expected, "hand-computed zero percentage and zero exposure limits")
    return counts["site_ratio_bounds_checked"]


def audit(plan, prior, saved, marker):
    need(all(saved[k] == v for k, v in marker.items()), "same captured method")
    separate = second_table(plan)
    need(separate == load_table(plan, prior), "all 108 source bin pairs match both text renderings")
    matched = plan["common_bins_F"]
    need(saved["matched_bins_F"] == matched and saved["rounding_models"].keys() == set(plan["rounding_models"]),
         "same supported bins and rounding arms")
    need(matched == [name for name in plan["all_bins_F"] if all(row[1][name][1] != "NA" for row in separate.values())],
         "maximum common numeric temperature support across all sites")
    counts = Counter()
    for rounding, block in saved["rounding_models"].items():
        need(block["sites"].keys() == set(map(str, separate)), "complete site roster")
        electric = {}
        for site, (total, raw) in separate.items():
            entry = block["sites"][str(site)]
            electric_site = site not in prior["missing_system_data_sites"]
            need(entry["fuel"] == ("all_electric" if electric_site else "dual_fuel"), "gas-backed roster remains separate")
            cap = (2*int(total)+1)/Q(2)
            need(Q(entry["total_data_upper_h"]) == cap, "literal total-hour rounding bound")
            source_boxes = {name: printed_box(h, p, rounding) for name, (h, p) in raw.items() if p != "NA"}
            need({name: tuple(map(Q, v)) for name, v in entry["numeric_bins"].items()} == source_boxes
                 and entry["missing_bins"] == [name for name, (_, share) in raw.items() if share == "NA"],
                 "original numeric-zero and missing site-by-temperature slots")
            reserved = sum(min(h for h, _ in polygon(box, cap)) for name, box in source_boxes.items() if name not in matched)
            need(Q(entry["unmatched_minimum_h"]) == reserved, "least exposure outside the common bins")
            least_share = [(a, b, p, p) for a, b, p, _ in source_boxes.values()]
            need(sum(min(h for h, _ in polygon(box, cap)) for box in least_share) < cap,
                 "every published percentage endpoint is feasible within the hours cap")
            boxes = {name: source_boxes[name] for name in matched}
            observed = tuple(verify_bound(card, boxes, cap-reserved, side, counts)
                             for card, side in zip(entry["exposure_weighted_bounds"], (1, -1), strict=True))
            need(observed[0] <= observed[1], "literal exact exposure interval")
            bands = [box[2:] for box in boxes.values()]
            need(tuple(map(Q, entry["equal_bin_fraction"])) == tuple(sum(col)/len(bands) for col in zip(*bands, strict=True)),
                 "fraction bounds under equal weather mix")
            if electric_site:
                electric[site] = observed, bands
        pair_checks(block, electric, counts)
    return {"status": "PASS", "source_sites_checked": len(separate), "source_bin_pairs_checked": sum(len(v) for _, v in separate.values()),
            "toy_ratio_controls": toy(), **counts}
