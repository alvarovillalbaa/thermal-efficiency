"""Integrate date-matched auxiliary and outdoor-unit energy from Figure 37."""

import argparse
from datetime import date, timedelta
from fractions import Fraction as Q
import gzip
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nrel-warm-bin-residual-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/nrel-warm-bin-residual-verification.json"
IMAGE = HERE / "figure37-trace.ppm.gz"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"

sys.path.insert(0, str(PARENT))
import run_warm_bin as parent
from run_warm_bin import band, claim, digest, encode, need, read, runs


def bind():
    plan = read(HERE / "protocol.json")
    receipt = read(RECEIPT)
    pin = plan["parent_verification_sha256"]
    need(pin == digest(RECEIPT) and receipt["exact_replay"] and receipt["gitless"]
         and receipt["status"] == receipt["independent_audit"]["status"] == "PASS",
         "accepted warm-bin source")
    paths = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)): pin}
    for path, want in paths.items():
        src = OWNER / path
        need(src.is_relative_to(OWNER) and src.resolve() == src and digest(src) == want,
             "confined verified parent bytes")
    earlier, _, table, rows, _, _, method = parent.bind()
    need(read(parent.FREEZE) == method and digest(parent.FREEZE) == receipt["freeze_sha256"]
         and digest(parent.STUDY) == receipt["study_sha256"]
         and plan["report_sha256"] == earlier["report_sha256"], "same report and table")
    site, = (row for row in rows if int(row["site"]) == 2)
    names = ("README.md", "protocol.json", IMAGE.name, "run_outage.py", "audit_outage.py")
    freeze = {"study": plan["study"], "source_sha256": paths,
              "files_sha256": {name: digest(HERE / name) for name in names}}
    return plan, table, site, freeze


def raster(plan):
    width, height = plan["image_dimensions"]
    header = f"P6\n{width} {height}\n255\n".encode()
    raw = gzip.decompress(IMAGE.read_bytes())
    need(raw.startswith(header) and len(raw) == len(header) + 3 * width * height, "native RGB raster")
    return raw[len(header):]


def extract(plan, pixels):
    width, height = plan["image_dimensions"]

    def pixel(x, y):
        i = 3 * (width * y + x)
        return pixels[i:i + 3]

    grid = bytes.fromhex(plan["grid_rgb_hex"])
    guide_row = plan["tick_scan_row"]
    ticks = runs(x for x in range(width) if pixel(x, guide_row) == grid)
    need(len(ticks) == len(plan["month_ticks"]) and set(map(len, ticks)) == {2}, "visible date ticks")
    centres = [Q(tick[0] + tick[-1], 2) for tick in ticks]
    scan_start, scan_end = plan["horizontal_grid_interior"]
    rules = runs(y for y in range(guide_row)
                 if all(pixel(x, y) == grid for x in range(scan_start, scan_end)))
    need(len(rules) == 1 and len(rules[0]) == 2, "visible upper plot rule")
    top = Q(sum(rules[0]), 2)
    tick_top = min(y for y in range(rules[0][-1], guide_row)
                   if pixel(ticks[0][0], y) == grid and pixel(ticks[0][0], y + 1) == grid)
    zero = Q(2 * tick_top - 1, 2)
    first, *_, last = map(date.fromisoformat, plan["month_ticks"])
    scale = (centres[-1] - centres[0]) / (last - first).days
    expected = [centres[0] + (date.fromisoformat(d) - first).days * scale for d in plan["month_ticks"]]
    residual = max(abs(a - b) for a, b in zip(centres, expected, strict=True))
    need(residual <= plan["max_tick_registration_residual_px"] and zero > top, "linear calendar and energy axes")
    geometry = {"tick_centres_px": centres, "max_tick_residual_px": residual,
                "pixels_per_day": scale, "energy_top_px": top, "energy_zero_px": zero}
    palette = {name: bytes.fromhex(value) for name, value in plan["rgb_hex"].items()}
    # Each column stores the visible y extent by trace. Missing color stays explicit.
    lanes = {name: {} for name in palette}
    for x in range(ticks[0][0] - 3, ticks[-1][-1] + 4):
        for name, color in palette.items():
            ys = [y for y in range(int(top), int(zero) + 2) if pixel(x, y) == color]
            if ys:
                lanes[name][x] = min(ys), max(ys)
    return geometry, lanes


def scan_intervals(plan, geometry, lanes, radius, day_count):
    top, zero = geometry["energy_top_px"], geometry["energy_zero_px"]
    cap, allowance = plan["max_energy_kWh"], plan["vertical_allowance_px"]
    ratio = cap / (zero - top)

    def bounds(name, x):
        visible = [lanes[name][c] for c in range(x - radius, x + radius + 1) if c in lanes[name]]
        if not visible:
            return (0, cap, False)
        lower = max(0, (zero - max(hi for _, hi in visible) - allowance) * ratio)
        upper = min(cap, (zero - min(lo for lo, _ in visible) + allowance) * ratio)
        return lower, upper, True

    origin = geometry["tick_centres_px"][0]
    scale = geometry["pixels_per_day"]
    return {name: [bounds(name, round(origin + day * scale)) for day in range(day_count)]
            for name in lanes}


def aggregate(records):
    return {"days": len(records), "days_without_visible_color": sum(not r[2] for r in records),
            "kWh": [sum(r[i] for r in records) for i in (0, 1)]}


def summarize(traces, plan, printed, dates):
    first, last = dates[0], dates[-1]
    fault_start, fault_stop = plan["fault"]
    interior_start, interior_stop = plan["fault_interior"]
    chosen = {"pre_fault": (first, fault_start), "reported_fault": (fault_start, fault_stop),
              "fault_interior": (interior_start, interior_stop), "post_fault": (fault_stop, last)}
    by_period = {
        key: {name: aggregate([r for d, r in zip(dates, trace, strict=True) if start <= d < stop])
              for name, trace in traces.items()}
        for key, (start, stop) in chosen.items()
    }

    winters = {}
    for key, stop in plan["winter_end_exclusive"].items():
        records = {d: r for d, r in zip(dates, traces["auxiliary"], strict=True) if d < stop}
        total = aggregate(list(records.values()))
        seasons = {}
        for window in ("reported_fault", "fault_interior"):
            start_fault, stop_fault = chosen[window]
            inside = [r for d, r in records.items() if start_fault <= d < stop_fault]
            outside = [r for d, r in records.items() if not start_fault <= d < stop_fault]
            f, n = aggregate(inside), aggregate(outside)
            lo, hi = f["kWh"]
            nlo, nhi = n["kWh"]
            need(lo + nhi > 0 and hi + nlo > 0, "positive share denominators")
            seasons[window] = {"inside": f, "outside": n,
                               "share": [Q(lo, lo + nhi), Q(hi, hi + nlo)]}
        winters[key] = {"total": total, "windows": seasons,
                        "overlaps_Table_11": max(total["kWh"][0], printed[0]) <= min(total["kWh"][1], printed[1])}
    return {"periods": by_period, "winters": winters, "daily_kWh_bounds_and_color": traces}


def build(plan, table, site, marker):
    need(plan["no_visible_colour"] == "full_axis_interval", "registered missing-trace rule")
    geometry, lanes = extract(plan, raster(plan))
    first = date.fromisoformat(plan["month_ticks"][0])
    stop = date.fromisoformat(plan["month_ticks"][-1])
    dates = [(first + timedelta(days=d)).isoformat() for d in range((stop - first).days + 1)]
    printed = band(site["auxiliary_kWh"], table["energy_print_halfwidth_kWh"])
    cases = {str(r): summarize(scan_intervals(plan, geometry, lanes, r, len(dates)), plan, printed, dates)
             for r in plan["horizontal_radii_px"]}
    return marker | {"calendar": dates, "geometry": geometry, "Table_11_heating_kWh": printed,
                     "Table_11_hours": int(site["hours"]), "cases": cases}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not STUDY.parent.exists(), "fresh Site 2 outage study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned Site 2 outage method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first, marker)
        claim(STUDY, build(*inputs, marker))
        print(digest(STUDY))
        return
    need(read(first) == marker and digest(STUDY) == args.study_sha256, "pinned Site 2 outage result")
    if args.action == "replay":
        need(encode(build(*inputs, marker)) == STUDY.read_bytes(), "byte-identical Site 2 outage replay")
        print(args.study_sha256)
    else:
        from audit_outage import audit
        sys.stdout.buffer.write(encode(audit(*inputs, raster(inputs[0]), read(STUDY), marker)
                                       | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
