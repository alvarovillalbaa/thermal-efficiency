"""Reconcile printed heat-pump ledgers and audit COP boundary sensitivity."""

import argparse
import csv
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path

from ledger import defrost_boundary, reconstruction

HERE = Path(__file__).resolve().parent
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def emit(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def claim(path, value):
    with path.open("xb") as file:
        file.write(emit(value))


def bind():
    plan = read(HERE / "protocol.json")
    with (HERE / "site-rows.csv").open(newline="") as file:
        roster = list(csv.DictReader(file, strict=True))
    with (HERE / "metric-rows.csv").open(newline="") as file:
        crosscheck = list(csv.DictReader(file, strict=True))
    need([int(row["site"]) for row in roster] == plan["site_roster"], "complete site roster")
    need([row["metric"] for row in crosscheck] == list(roster[0])[1:], "matching metric roster")
    need(all(row[metric["metric"]] == metric[row["site"]] for row in roster for metric in crosscheck),
         "both text transcriptions agree")
    method = {
        "study": plan["study"],
        "files_sha256": {name: digest(HERE / name) for name in (
            "protocol.json", "README.md", "site-rows.csv", "metric-rows.csv", "ledger.py", "run.py", "audit.py",
        )},
    }
    return plan, roster, method


def intervals(row, plan):
    bands = {}
    for key in ("compressor_kWh", "blower_kWh", "auxiliary_kWh", "defrost_kWh", "compressor_COP",
                "compressor_heat_fraction", "system_COP"):
        if row[key]:
            units = ("energy_print_halfwidth_kWh" if key.endswith("_kWh")
                     else "COP_print_halfwidth" if key.endswith("_COP") else "heat_fraction_print_halfwidth")
            value, halfwidth = Q(row[key]), Q(plan[units])
            bands[key] = value - halfwidth, min(Q(1), value + halfwidth) if key.endswith("_fraction") else value + halfwidth
    return bands


def compute(plan, rows, marker):
    outcomes = []
    for row in rows:
        site = int(row["site"])
        entry = {"site": site, "hours": int(row["hours"]), "source_defrost_time_pct": row["defrost_time_pct"]}
        box = intervals(row, plan)
        if site in plan["missing_system_data_sites"]:
            need(not {"system_COP", "auxiliary_kWh", "compressor_heat_fraction"} & box.keys(), "gas input unmetered")
            outcomes.append(entry | {"status": "incomplete_fuel_measurement"})
        else:
            outcomes.append(entry | {
                "status": "all_electric",
                "heating_ledger": reconstruction(box),
                "defrost_boundary": defrost_boundary(box, plan),
            })
    return marker | {"sites": outcomes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, rows, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh boundary study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned heating-boundary freeze")
    marker = {"study": plan["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
    else:
        need(read(first) == marker and digest(result) == args.study_sha256, "pinned heating-boundary outcome")
    if args.action == "audit":
        from audit import audit
        out = audit(plan, [(row, intervals(row, plan)) for row in rows], marker, read(result))
        print(emit(out | {"study_sha256": args.study_sha256}).decode(), end="")
        return
    out = compute(plan, rows, marker)
    if args.action == "capture":
        claim(result, out)
    else:
        need(result.read_bytes() == emit(out), "byte-identical heating-boundary replay")
    print(digest(result))


if __name__ == "__main__":
    main()
