"""Freeze, capture, or replay periodic radiant updates on the NIST room tape."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys

from cadence import HOUR, MICRO, aggregate, choose, origins, phase_scores, reading

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
DRIVERS = HERE.with_name("nist-room-radiant-drivers-v1")
RECEIPT = OWNER / "docs/results/2026/11-26/nist-room-radiant-drivers-verification.json"
FILES = ("README.md", "protocol.json", "cadence.py", "run_cadence.py", "audit_cadence.py", "tests/test_cadence.py")

sys.path.insert(0, str(DRIVERS))
import run_drivers as drivers
from gap_model import estimate, features
from run_drivers import digest, encode, need, read
sys.path.pop(0)


def bind(plan):
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned frozen driver comparison")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and receipt["source"]["dataset"] == plan["dataset"], "same NIST archive")
    for name, pin in receipt["files_sha256"].items():
        need(digest(OWNER / name) == pin, f"unchanged driver evidence {name}")
    prior = read(DRIVERS / "protocol.json")
    drivers.frozen(prior, receipt["files_sha256"][f"successors/{DRIVERS.name}/freeze.json"])
    return drivers.bind(prior), read(DRIVERS / "results/study.json")


def evaluate(rows, tape, table, rooms, fits, thermal, radiant_plan, periods, lead, metric):
    from memory import encode_weights, forecast

    limited = tuple(radiant_plan["radiant_screen_degC"])
    bounds = tuple(x * MICRO for x in limited)
    offset = radiant_plan["origin_radiant_label_before_issue_hours"] * HOUR
    weights = encode_weights(tuple(map(Q, thermal["coefficients"])))
    coeffs = [encode_weights(tuple(map(Q, fits[room]["drivers_only"]))) for room in rooms]
    count = len(rooms)
    controls = [{"hourly": [], "always_drivers": [], "persistence": []} for _ in rooms]
    choices = [[] for _ in rooms]
    actual = [Counter() for _ in rooms]
    codes = [Counter() for _ in rooms]
    for row, target in rows:
        issue = row.issue
        prior = tape[issue - HOUR]
        est = tuple(estimate(row.start[i], features(row, prior, i), coeffs[i], bounds)[0] for i in range(count))

        def propagate(temps):
            end = forecast(row._replace(history=temps), thermal, Q(1), lead, weights)
            return tuple(x - y for x, y in zip(end, target, strict=True))

        driver_error = propagate(est)
        by_age = [{} for _ in rooms]
        for age in range(max(periods)):
            when = issue - age * HOUR
            old = tape.get(when)
            values = []
            for i in range(count):
                sensor, status = reading(table, when, offset, limited, i)
                if age == 0:
                    actual[i][status] += 1
                values.append(choose(age, row.start[i], old.start[i] if old else None, sensor, est[i], bounds, True))
            errors = propagate(tuple(v for v, _ in values))
            for i, (_, selected) in enumerate(values):
                by_age[i][age] = errors[i], selected
        for i in range(count):
            for key, value in (("always_drivers", driver_error[i]), ("hourly", by_age[i][0][0]), ("persistence", row.start[i] - target[i])):
                controls[i][key].append(value)
            codes[i][by_age[i][0][1]] += 1
            choices[i].append(by_age[i])

    return {room: {"actual_issue_status": dict(actual[i]), "hourly_uses": dict(codes[i]),
                   "controls": {label: metric(err) for label, err in controls[i].items()},
                   "cadences": phase_scores(rows, controls[i], choices[i], periods, metric)}
            for i, room in enumerate(rooms)}


def study(plan, bound, pin):
    source, prior = bound
    delay_plan, (radiant, rad_plan, _, ref), _ = source
    rooms, tape, _, _, metric = drivers.load_tapes(source)
    periods, lead_grid = plan["cadence_hours"], delay_plan["horizons_hours"]
    need(all(p > 0 and 24 % p == 0 for p in periods) and periods[0] == 1, "UTC cadences divide one day")
    thermal = ref["models"]["radiant"]
    need(thermal["memory"] and not thermal["exchange"], "independent room coefficients")
    scores = {}
    for year in ("year1", "year2"):
        table = radiant.table(rad_plan, year)
        scores[year] = {}
        for lead in lead_grid:
            rows = list(origins(tape[year], lead, delay_plan["utc_months"]))
            dates = [row.issue.isoformat() for row, _ in rows]
            results = evaluate(rows, tape[year], table, rooms, prior["coefficients"], thermal, rad_plan, periods, lead, metric)
            scores[year][str(lead)] = {"pairs": len(rows), "issue_sha256": sha256(encode(dates)).hexdigest(), "rooms": results}
    margins = [plan["maximum_mae_penalty_K"], plan["maximum_p95_penalty_K"]]
    return {"study": plan["study"], "freeze_sha256": pin, "scores": scores,
            "primary": aggregate(scores, periods, margins)}


def manifest(plan):
    return {"study": plan["study"], "before_first_cadence_scores": True,
            "files_sha256": {f: digest(HERE / f) for f in FILES}}


def frozen(plan, pin):
    p = HERE / "freeze.json"
    need(pin == digest(p) and read(p) == manifest(plan), "external pin and unchanged cadence method")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    bound = bind(plan)

    def save(path, obj):
        blob = encode(obj)
        if args.action == "replay":
            need(path.read_bytes() == blob, f"exact replay {path.name}")
        else:
            with path.open("xb") as stream:
                stream.write(blob)

    if args.action == "freeze":
        save(HERE / "freeze.json", manifest(plan))
        print(digest(HERE / "freeze.json"))
        return
    pin = args.freeze_sha256
    frozen(plan, pin)
    folder = HERE / "results"
    if args.action == "capture":
        folder.mkdir()
    save(folder / "first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    save(folder / "study.json", study(plan, bound, pin))
    print(json.dumps({"status": "PASS", "study_sha256": digest(folder / "study.json")}))


if __name__ == "__main__":
    main()
