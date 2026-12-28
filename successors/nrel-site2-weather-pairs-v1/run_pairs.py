"""Bound the Site 2 outage contrast across temperature-matched dates."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nrel-site2-outage-energy-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/nrel-site2-outage-energy-verification.json"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"

sys.path.insert(0, str(PARENT))
import run_outage as parent
from run_outage import claim, digest, encode, need, read

from matching import compare
from temperature import scan


def bind():
    plan = read(HERE / "protocol.json")
    receipt = read(RECEIPT)
    pin = plan["parent_verification_sha256"]
    need(pin == digest(RECEIPT) and receipt["exact_replay"] and receipt["gitless"]
         and receipt["status"] == receipt["independent_audit"]["status"] == "PASS",
         "accepted Site 2 outage source")
    paths = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)): pin}
    for path, want in paths.items():
        source = OWNER / path
        need(source.is_relative_to(OWNER) and source.resolve() == source and digest(source) == want,
             "confined verified parent bytes")
    parent_plan, _, _, parent_method = parent.bind()
    need(read(parent.FREEZE) == parent_method and digest(parent.FREEZE) == receipt["freeze_sha256"]
         and digest(parent.STUDY) == receipt["study_sha256"], "pinned parent method and study")
    names = ("README.md", "protocol.json", "matching.py", "temperature.py", "run_pairs.py", "audit_pairs.py")
    method = {"study": plan["study"], "source_sha256": paths,
              "files_sha256": {name: digest(HERE / name) for name in names}}
    return plan, parent_plan, read(parent.STUDY), method


def build(plan, parent_plan, source, marker):
    need(plan["contrast"] == "outage_minus_pre_outage_outdoor_unit_plus_auxiliary_kWh", "registered contrast")
    dates, geometry = source["calendar"], source["geometry"]
    temperature = scan(plan, parent_plan, geometry, dates)
    height = Q(geometry["energy_zero_px"]) - Q(geometry["energy_top_px"])
    tick = Q(parent_plan["max_energy_kWh"], 2 * height)
    pre_indices = [i for i, d in enumerate(dates) if d < parent_plan["fault"][0]]
    start, stop = parent_plan["fault_interior"]
    fault_indices = {name: [i for i, d in enumerate(dates) if start <= d < min(stop, cutoff)]
                     for name, cutoff in parent_plan["winter_end_exclusive"].items()}
    windows = {name: {"pre_dates": [dates[i] for i in pre_indices], "outage_dates": [dates[i] for i in during]}
               for name, during in fault_indices.items()}

    cases = {}
    for radius, temps in temperature["daily_F_bounds_and_color"].items():
        traces = source["cases"][radius]["daily_kWh_bounds_and_color"]
        energy = []
        for aux, odu in zip(traces["auxiliary"], traces["odu"], strict=True):
            low, high = [(Q(aux[j]) + Q(odu[j])) / tick for j in (0, 1)]
            need(low.denominator == high.denominator == 1, "integer energy ticks")
            energy.append((int(low), int(high)))
        pre_temps = [temps[i][:2] for i in pre_indices]
        before = [energy[i] for i in pre_indices]
        cases[radius] = {}
        for name, during in fault_indices.items():
            fault_temps = [temps[i][:2] for i in during]
            after = [energy[i] for i in during]
            cases[radius][name] = {str(caliper): compare(pre_temps, fault_temps, caliper, before, after, tick)
                                   for caliper in plan["temperature_calipers_F"]}
    return marker | {"energy_tick_kWh": tick, "temperature": temperature, "windows": windows, "cases": cases}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not STUDY.parent.exists(), "fresh Site 2 weather pairs study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned Site 2 weather pairs method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first, marker)
        claim(STUDY, build(*inputs, marker))
        print(digest(STUDY))
        return
    need(read(first) == marker and digest(STUDY) == args.study_sha256, "pinned Site 2 weather pairs result")
    if args.action == "replay":
        need(encode(build(*inputs, marker)) == STUDY.read_bytes(), "byte-identical weather pairs replay")
        print(args.study_sha256)
    else:
        from audit_pairs import audit
        sys.stdout.buffer.write(encode(audit(*inputs, read(STUDY), marker) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
