"""Check raster registration and flow proof without invoking the optimizer."""

from datetime import date, timedelta
from fractions import Fraction as Q
from itertools import product

from run_outage import encode, need, raster


def same(actual, expected, message):
    need(encode(actual) == encode(expected), message)


def temperature_check(plan, parent, source, dates, result):
    width, _ = parent["image_dimensions"]
    geom = source["geometry"]
    first, *_, last = map(Q, geom["tick_centres_px"])
    centers = [round(first + i * (last - first) / (len(dates) - 1)) for i in range(len(dates))]
    top, zero = Q(geom["energy_top_px"]), Q(geom["energy_zero_px"])
    zero_f, *_, top_f = [plan["temperature_zero_F"], *reversed(plan["nonzero_temperature_ticks_F"])]
    degrees_per_pixel = (top_f - zero_f) / (zero - top)
    rgb = raster(parent)
    gray, blue = map(bytes.fromhex, (parent["grid_rgb_hex"], plan["temperature_rgb_hex"]))
    gx0, gx1 = parent["horizontal_grid_interior"]
    scan_radius = max(parent["horizontal_radii_px"])
    scan_x = range(centers[0] - scan_radius, centers[-1] + scan_radius + 1)
    gray_rows, blue_positions = [], []
    for y in range(int(top), int(zero) + 2):
        row = rgb[3 * width * y:3 * width * (y + 1)]
        if y < int(zero) and sum(row[3 * x:3 * x + 3] == gray for x in range(gx0, gx1)) >= plan["gray_rule_minimum"]:
            gray_rows.append(y)
        blue_positions.extend((x, y) for x in scan_x if row[3 * x:3 * x + 3] == blue)
    rules = list(zip(gray_rows[::2], gray_rows[1::2], strict=True))
    labels = plan["nonzero_temperature_ticks_F"]
    need(len(rules) == len(labels) and all(b == a + 1 for a, b in rules), "paired temperature grid rows")
    rows = [Q(a + b, 2) for a, b in rules]
    residual = max(abs(pos + (label - zero_f) / degrees_per_pixel - zero)
                   for pos, label in zip(rows, labels, strict=True))
    need(residual <= Q(plan["maximum_grid_residual_px"]), "temperature axis residual")
    temperatures = {}
    pad = parent["vertical_allowance_px"]
    for r in parent["horizontal_radii_px"]:
        boxes = []
        for center in centers:
            values = [zero_f + (zero - y) * degrees_per_pixel for x, y in blue_positions if abs(x - center) <= r]
            if values:
                boxes.append([max(zero_f, min(values) - pad * degrees_per_pixel),
                              min(top_f, max(values) + pad * degrees_per_pixel), True])
            else:
                boxes.append([zero_f, top_f, False])
        temperatures[str(r)] = boxes
    same(result, {"temperature_tick_centres_px": rows, "max_temperature_tick_residual_px": residual,
                  "degrees_per_pixel": degrees_per_pixel, "daily_F_bounds_and_color": temperatures},
         "independent reconstruction of all daily temperature intervals")
    return temperatures


def certificate(cert, edges, pre, fault, count, upper=False, maximum=False):
    pairs = {tuple(pair) for pair in cert["pairs"]}
    chosen_pre, chosen_fault = [{pair[k] for pair in pairs} for k in (0, 1)]
    need(len(cert["pairs"]) == len(pairs) == len(chosen_pre) == len(chosen_fault) == count
         and pairs <= edges, "feasible one-to-one matching of stated size")
    gain = sum(fault[j][int(upper)] - pre[i][int(not upper)] for i, j in pairs)
    need(gain == cert["energy_difference_ticks"], "matching energy agrees with daily endpoints")

    offset = 1 + len(pre)
    sink = offset + len(fault)
    p = cert["node_potential_ticks"]
    need(len(p) == sink + 1 and all(type(value) is int for value in p), "integral potentials on every node")
    shift = max(hi for _, hi in (fault if upper else pre))
    arcs = [(0, i + 1, lo if upper else shift - hi, i in chosen_pre) for i, (lo, hi) in enumerate(pre)]
    arcs.extend((i + 1, offset + j, 0, (i, j) in pairs) for i, j in edges)
    arcs.extend((offset + j, sink, shift - hi if upper else lo, j in chosen_fault)
                for j, (lo, hi) in enumerate(fault))
    flow_cost = sum(cost for _, _, cost, used in arcs if used)
    need(flow_cost == cert["shifted_cost_ticks"] == count * shift + (-gain if upper else gain),
         "exact shifted flow objective")
    for a, b, cost, used in arcs:
        reduced = cost + p[a] - p[b]
        need(reduced <= 0 if used else reduced >= 0, "negative residual reduced cost")
    if maximum:
        cut = set(cert["source_side_of_cut"])
        need(0 in cut and sink not in cut and cut <= set(range(sink + 1))
             and sum(a in cut and b not in cut for a, b, _, _ in arcs) == count,
             "cut capacity proves maximum matching size")
    return gain


def compare_check(case, pre, fault, before, during, caliper, tick):
    g, p = set(), set()
    for i, a in enumerate(pre):
        for j, b in enumerate(fault):
            diffs = [abs(x - y) for x, y in product(a, b)]
            if all(diff <= caliper for diff in diffs):
                g.add((i, j))
            if min(diffs) <= caliper or max(a[0], b[0]) <= min(a[1], b[1]):
                p.add((i, j))
    need(len(g) == case["guaranteed_temp_edges"] and len(p) == case["possible_temp_edges"], "recomputed edges")
    count, possible = case["guaranteed_count"], case["possible_count"]
    certificate(case["guaranteed_max_count_certificate"], g, before, during, count, maximum=True)
    maximum_lower = certificate(case["possible_max_count_certificate"], p, before, during, possible, maximum=True)
    threshold = case["possible_positive_from_count"]
    if threshold is None:
        need(maximum_lower <= 0, "nonpositive maximum-count minimum")
    else:
        n = threshold["count"]
        need(1 <= n <= possible and maximum_lower > 0, "feasible positive threshold size")
        low = certificate(threshold["last_nonpositive"], p, before, during, n - 1)
        high = certificate(threshold["first_positive"], p, before, during, n)
        need(low <= 0 < high, "adjacent optima straddle zero")
    values = case["at_guaranteed_count"]
    summary = {"guaranteed_count": count, "possible_count": possible,
               "possible_max_count_min_total_kWh": maximum_lower * tick,
               "possible_positive_from_count": None if threshold is None else threshold["count"]}
    if count == 0:
        need(values is None, "no fixed-count contrast without guaranteed pairs")
        return summary
    for key, edges in (("guaranteed", g), ("possible", p)):
        bounds = [tick * certificate(values[key][field], edges, before, during, count, upper=upper)
                  for upper, field in enumerate(("minimum", "maximum"))]
        need(bounds[0] <= bounds[1], "ordered energy contrast")
        same(values[key]["total_difference_kWh"], bounds, "accepted total energy contrast")
        average = [v / count for v in bounds]
        same(values[key]["per_pair_difference_kWh"], average, "accepted per-pair energy contrast")
        summary[key + "_kWh_per_pair"] = average
    return summary


def audit(plan, parent, source, result, marker):
    need(all(result[key] == value for key, value in marker.items()), "registered study marker")
    start, stop = map(date.fromisoformat, (parent["month_ticks"][0], parent["month_ticks"][-1]))
    dates = [(start + timedelta(days=n)).isoformat() for n in range((stop - start).days + 1)]
    same(source["calendar"], dates, "complete calendar")
    temperatures = temperature_check(plan, parent, source, dates, result["temperature"])
    geom = source["geometry"]
    tick = Q(parent["max_energy_kWh"]) / (2 * (Q(geom["energy_zero_px"]) - Q(geom["energy_top_px"])))
    same(result["energy_tick_kWh"], tick, "exact energy tick")
    pre = [d for d in dates if d < parent["fault"][0]]
    a, b = parent["fault_interior"]
    expected = {name: {"pre_dates": pre, "outage_dates": [d for d in dates if a <= d < b and d < end]}
                for name, end in parent["winter_end_exclusive"].items()}
    same(result["windows"], expected, "registered day rosters")
    need(set(result["cases"]) == set(temperatures), "all horizontal radii")
    summaries = {}
    for r, boxes in temperatures.items():
        need(set(result["cases"][r]) == set(expected), "both winter cutoffs")
        traces = source["cases"][r]["daily_kWh_bounds_and_color"]
        combined = {d: [(Q(x[k]) + Q(y[k])) / tick for k in range(2)]
                    for d, x, y in zip(dates, traces["odu"], traces["auxiliary"], strict=True)}
        need(all(lo.denominator == hi.denominator == 1 and 0 <= lo <= hi for lo, hi in combined.values()),
             "ordered integer tick energy intervals")
        combined = {d: tuple(map(int, box)) for d, box in combined.items()}
        temps = {d: box[:2] for d, box in zip(dates, boxes, strict=True)}
        per_radius = summaries[r] = {}
        for name, window in expected.items():
            out = window["outage_dates"]
            rows = result["cases"][r][name]
            calipers = plan["temperature_calipers_F"]
            need(set(rows) == set(map(str, calipers)), "all temperature calipers")
            per_radius[name] = {str(c): compare_check(rows[str(c)], [temps[d] for d in pre], [temps[d] for d in out],
                                                      [combined[d] for d in pre], [combined[d] for d in out], c, tick)
                                for c in calipers}
    return {"status": "PASS", "daily_temperatures_checked": len(dates) * len(temperatures),
            "matching_cases_checked": sum(len(v) for r in summaries.values() for v in r.values()),
            "summaries": summaries}
