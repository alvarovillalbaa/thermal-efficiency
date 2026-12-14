"""Read the blue daily-temperature trace in the registered Figure 37 geometry."""

from fractions import Fraction as Q

from run_outage import raster, runs, need


def scan(plan, parent_plan, geometry, calendar):
    width, height = parent_plan["image_dimensions"]
    pixels = raster(parent_plan)

    def pixel(x, y):
        i = 3 * (width * y + x)
        return pixels[i:i + 3]

    grey = bytes.fromhex(parent_plan["grid_rgb_hex"])
    blue = bytes.fromhex(plan["temperature_rgb_hex"])
    top, zero = [Q(geometry[key]) for key in ("energy_top_px", "energy_zero_px")]
    horizontal_a, horizontal_b = parent_plan["horizontal_grid_interior"]
    rules = runs(y for y in range(int(top), int(zero))
                 if sum(pixel(x, y) == grey for x in range(horizontal_a, horizontal_b)) >= plan["gray_rule_minimum"])
    need(len(rules) == len(plan["nonzero_temperature_ticks_F"]) and set(map(len, rules)) == {2},
         "seven blue-scale horizontal rules")
    tick_view = [Q(row[0] + row[-1], 2) for row in rules]
    temps = plan["nonzero_temperature_ticks_F"]
    base = plan["temperature_zero_F"]
    rate = (temps[0] - base) / (zero - top)
    residual = max(abs(pos - (zero - (temp - base) / rate))
                   for pos, temp in zip(tick_view, temps, strict=True))
    need(residual <= Q(plan["maximum_grid_residual_px"]) and int(zero) + 2 <= height,
         "shared energy and temperature axis geometry")
    origin, *_, end = map(Q, geometry["tick_centres_px"])
    radius_limit = max(parent_plan["horizontal_radii_px"])
    table = {}
    for x in range(round(origin) - radius_limit - 1, round(end) + radius_limit + 1):
        ys = [y for y in range(int(top), int(zero) + 2) if pixel(x, y) == blue]
        if ys:
            table[x] = min(ys), max(ys)
    cases = {}
    for radius in parent_plan["horizontal_radii_px"]:
        values = []
        for day in range(len(calendar)):
            x = round(origin + day * Q(geometry["pixels_per_day"]))
            obs = [table[i] for i in range(x - radius, x + radius + 1) if i in table]
            if obs:
                lowest = min(v[0] for v in obs)
                highest = max(v[1] for v in obs)
                pad = parent_plan["vertical_allowance_px"]
                values.append([max(base, base + (zero - highest - pad) * rate),
                               min(temps[0], base + (zero - lowest + pad) * rate), True])
            else:
                values.append([base, temps[0], False])
        cases[str(radius)] = values
    return {"temperature_tick_centres_px": tick_view, "max_temperature_tick_residual_px": residual,
            "degrees_per_pixel": rate, "daily_F_bounds_and_color": cases}
