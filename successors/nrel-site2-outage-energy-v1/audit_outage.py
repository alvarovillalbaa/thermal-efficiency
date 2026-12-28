"""Reconstruct the dated raster bounds and energy accounts in row order."""

from datetime import date, timedelta
from fractions import Fraction


def check(condition, message):
    if not condition:
        raise ValueError(message)


def audit(plan, table, site, pixels, result, marker):
    width, height = plan["image_dimensions"]
    row_bytes = 3 * width
    rows = [pixels[offset:offset + row_bytes] for offset in range(0, row_bytes * height, row_bytes)]
    grid = bytes.fromhex(plan["grid_rgb_hex"])
    guide = rows[plan["tick_scan_row"]]
    tick_columns = [x for x in range(width) if guide[3*x:3*x+3] == grid]
    tick_positions = []
    for left, right in zip(tick_columns[::2], tick_columns[1::2], strict=True):
        check(left + 1 == right, "two-pixel monthly tick")
        tick_positions.append(Fraction(left + right, 2))
    month_days = [date.fromisoformat(d) for d in plan["month_ticks"]]
    check(len(tick_positions) == len(month_days), "eight dated ticks")
    first, last = month_days[0], month_days[-1]
    count = (last - first).days
    left, right = tick_positions[0], tick_positions[-1]

    def column(day):
        return (left * (count - day) + right * day) / count

    a, b = plan["horizontal_grid_interior"]
    h_rules = [y for y, row in enumerate(rows[:plan["tick_scan_row"]]) if row[3*a:3*b] == grid * (b-a)]
    check(len(h_rules) == 2 and h_rules[1] - h_rules[0] == 1, "upper plotted energy rule")
    top = Fraction(sum(h_rules), 2)
    tick_left = 3 * int(left)
    baseline = plan["tick_scan_row"]
    while rows[baseline - 1][tick_left:tick_left+3] == grid:
        baseline -= 1
    zero = Fraction(baseline) - Fraction(1, 2)
    residual = max(abs(x - column((d-first).days)) for x, d in zip(tick_positions, month_days, strict=True))
    geometry = {"tick_centres_px": tick_positions, "max_tick_residual_px": residual,
                "pixels_per_day": (right-left)/count, "energy_top_px": top, "energy_zero_px": zero}
    for key, value in geometry.items():
        got = result["geometry"][key]
        check(([Fraction(x) for x in got] if isinstance(got, list) else Fraction(got)) == value,
              "independent axis measurement")
    check(residual <= plan["max_tick_registration_residual_px"], "calendar registration tolerance")
    check(all(result[key] == value for key, value in marker.items()), "study identity")

    dates = [(first + timedelta(days=day)).isoformat() for day in range(count + 1)]
    check(result["calendar"] == dates, "contiguous calendar")
    amount = Fraction(site["auxiliary_kWh"])
    half = Fraction(table["energy_print_halfwidth_kWh"])
    printed = amount-half, amount+half
    check(tuple(map(Fraction, result["Table_11_heating_kWh"])) == printed
          and result["Table_11_hours"] == int(site["hours"]), "pinned Table 11 site")
    cap, allowance = plan["max_energy_kWh"], plan["vertical_allowance_px"]
    energy = [max(0, min(cap, cap*(zero-y)/(zero-top))) for y in range(-allowance, height+allowance)]
    palette = {bytes.fromhex(color): name for name, color in plan["rgb_hex"].items()}
    colored = {name: [[] for _ in range(width)] for name in palette.values()}
    for y in range(int(top), int(zero) + 2):
        row = rows[y]
        for offset in range(0, row_bytes, 3):
            name = palette.get(row[offset:offset + 3])
            if name is not None:
                colored[name][offset//3].append(y)

    def compare_account(ledger, series):
        bound = tuple(sum(row[i] for row in series) for i in (0, 1))
        check(len(series) == ledger["days"] and sum(not row[2] for row in series) == ledger["days_without_visible_color"]
              and tuple(map(Fraction, ledger["kWh"])) == bound, "independent dated energy subtotal")
        return bound

    samples = comparisons = 0
    check(set(result["cases"]) == set(map(str, plan["horizontal_radii_px"])), "complete radius matrix")
    for radius in plan["horizontal_radii_px"]:
        case = result["cases"][str(radius)]
        for name, color_by_x in colored.items():
            saved = case["daily_kWh_bounds_and_color"][name]
            check(len(saved) == len(dates), "complete dated color series")
            for day, (lo, hi, visible) in enumerate(saved):
                x = round(column(day))
                ys = [y for column_ys in color_by_x[x-radius:x+radius+1] for y in column_ys]
                lower = energy[max(ys) + 2*allowance] if ys else 0
                upper = energy[min(ys)] if ys else cap
                check((Fraction(lo), Fraction(hi), visible) == (lower, upper, bool(ys)), "daily raster interval")
                samples += 1
        by_trace = {name: [(Fraction(lo), Fraction(hi), seen) for lo, hi, seen in saved]
                    for name, saved in case["daily_kWh_bounds_and_color"].items()}
        groups = {"pre_fault": (dates[0], plan["fault"][0]), "reported_fault": plan["fault"],
                  "fault_interior": plan["fault_interior"], "post_fault": (plan["fault"][1], dates[-1])}
        for name, (start, stop) in groups.items():
            for trace, series in by_trace.items():
                compare_account(case["periods"][name][trace], series[dates.index(start):dates.index(stop)])
                comparisons += 1
        for key, stop in plan["winter_end_exclusive"].items():
            aux = by_trace["auxiliary"]
            end = dates.index(stop)
            saved = case["winters"][key]
            bottom, top_energy = compare_account(saved["total"], aux[:end])
            check(saved["overlaps_Table_11"] == (bottom <= printed[1] and printed[0] <= top_energy),
                  "Table 11 rounding comparison")
            comparisons += 1
            for window in ("reported_fault", "fault_interior"):
                begin, finish = map(dates.index, groups[window])
                stop_position = min(end, finish)
                item = saved["windows"][window]
                use_low, use_high = compare_account(item["inside"], aux[begin:stop_position])
                outside_lo, outside_hi = compare_account(item["outside"], aux[:begin] + aux[stop_position:end])
                observed = tuple(map(Fraction, item["share"]))
                check(observed[0]*(use_low + outside_hi) == use_low
                      and observed[1]*(use_high + outside_lo) == use_high, "conditional share extrema")
                comparisons += 2
    return {"status": "PASS", "month_tick_marks": len(tick_positions), "daily_intervals": samples,
            "energy_accounts": comparisons, "winter_share_intervals": 2*2*len(result["cases"])}
