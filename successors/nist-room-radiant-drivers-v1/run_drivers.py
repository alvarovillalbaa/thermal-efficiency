"""Fit frozen causal radiant proxies and score their room forecasts."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as Q
import json
from pathlib import Path
import sys

from gap_model import MICRO, estimate, features, fit

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nist-room-radiant-delay-v1")
RECEIPT = OWNER / "docs/results/2026/11-26/nist-room-radiant-delay-verification.json"
FILES = ("README.md", "protocol.json", "gap_model.py", "run_drivers.py", "audit_drivers.py", "tests/test_drivers.py")

sys.path.insert(0, str(PARENT))
import run_delay as delay
from delay import HOUR, gap, sensor_estimates, windows
from run_delay import digest, encode, issue_hash, need, read
sys.path.pop(0)


def bind(plan):
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned radiant delay receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and receipt["source"]["dataset"] == plan["dataset"], "same NIST tape")
    for name, pin in receipt["files_sha256"].items():
        need(digest(OWNER / name) == pin, f"unchanged radiant delay output {name}")
    for name, pin in read(PARENT / "freeze.json")["files_sha256"].items():
        need(digest(PARENT / name) == pin, f"unchanged radiant delay method {name}")
    design = read(PARENT / "protocol.json")
    return design, delay.bind(design), read(PARENT / "results/study.json")


def load_tapes(source):
    from memory import admit

    _, (radiant, design, (memory, inputs, _), reference), _ = source
    sys.path.insert(0, str(delay.PARENT))
    try:
        from radiant import metrics, origins
    finally:
        sys.path.pop(0)
    rooms, raw = memory.source(inputs)
    readings = {year: radiant.table(design, year) for year in ("year1", "year2")}
    tape, available = {}, {}
    for period, rows in raw.items():
        warm = list(admit(rows, Q(design["air_proxy_retention"]), design["history_hours"]))
        tape[period] = {row.issue: row for row in warm}
        available[period], disposition = origins(warm, readings["year2" if period == "year2" else "year1"], design)
        need(disposition == reference["origin_sensor_dispositions"][period], "same origin and radiation screens")
    return rooms, tape, available, inputs[-1], metrics


def calibrate(cases, tape, ages, solver):
    records = []
    for room in range(2):
        samples = []
        for row, current, prior, _ in cases:
            axis = features(row, tape[row.issue - HOUR], room)
            stale = {a: gap(prior[a][0].start, prior[a][1])[room] for a in ages}
            samples.append((axis, current[room] - row.start[room], stale))
        center = fit([(axis, y) for axis, y, _ in samples], solver)
        mixed = {str(a): fit([((*axis, old[a]), y) for axis, y, old in samples], solver, True) for a in ages}
        records.append({"drivers_only": center, "drivers_and_stale": mixed})
    return records


def daily_count(errors, dates, first, second):
    paired = defaultdict(int)
    for day, a, b in zip(dates, errors[first], errors[second], strict=True):
        paired[day] += abs(a) - abs(b)
    return {"better": sum(x < 0 for x in paired.values()), "tie": sum(x == 0 for x in paired.values()),
            "worse": sum(x > 0 for x in paired.values())}


def score(cases, tape, fit_cards, aged, thermal, ages, lead, rooms, metric, limits):
    from memory import encode_weights, forecast

    names = ("mean_gap", "drivers_only", *(f"{a}:{k}" for a in ages for k in ("aged_gap", "drivers_and_stale")))
    sensor = [{k: [] for k in names} for _ in rooms]
    air = [{k: [] for k in (*names, "timely", "persistence")} for _ in rooms]
    clips = [Counter() for _ in rooms]
    weights = encode_weights(thermal["coefficients"])
    pure = [encode_weights(c["drivers_only"]) for c in fit_cards]
    mixed = [{a: encode_weights(c["drivers_and_stale"][str(a)]) for a in ages} for c in fit_cards]
    mean = [round(c["mean_gap_micro"]) for c in aged[ages[0]]]
    dates = []
    for row, current, prior, target in cases:
        dates.append(row.issue.date())
        previous = tape[row.issue - HOUR]
        x = [features(row, previous, i) for i in range(len(rooms))]
        inputs = {"mean_gap": tuple(t + g for t, g in zip(row.start, mean, strict=True)), "timely": current}

        def proxy(name, axes, coeff):
            outputs = []
            for j, (axis, weight) in enumerate(zip(axes, coeff, strict=True)):
                value, clipped = estimate(row.start[j], axis, weight, limits)
                outputs.append(value)
                clips[j][name] += clipped
            inputs[name] = tuple(outputs)

        proxy("drivers_only", x, pure)
        for age in ages:
            past, sensor_then = prior[age]
            old = gap(past.start, sensor_then)
            inputs[f"{age}:aged_gap"] = sensor_estimates(row.start, past.start, sensor_then, aged[age])["adapted_gap"]
            proxy(f"{age}:drivers_and_stale", [(*axis, g) for axis, g in zip(x, old, strict=True)], [v[age] for v in mixed])
        end = {tag: forecast(row._replace(history=value), thermal, Q(1), lead, weights) for tag, value in inputs.items()}
        end["persistence"] = row.start
        for i in range(len(rooms)):
            for tag, buffer in sensor[i].items():
                buffer.append(inputs[tag][i] - current[i])
            for tag, buffer in air[i].items():
                buffer.append(end[tag][i] - target[i])
    return {room: {"air": {tag: metric(errors) for tag, errors in air[i].items()},
                   "radiant_reconstruction": {tag: metric(errors) for tag, errors in sensor[i].items()}, "clipped": clips[i],
                   "daily_signs": {tag: daily_count(air[i], dates, lhs, rhs) for tag, lhs, rhs in (
                       ("combined_vs_drivers", "1:drivers_and_stale", "drivers_only"),
                       ("combined_vs_aged", "1:drivers_and_stale", "1:aged_gap"),
                       ("drivers_vs_mean", "drivers_only", "mean_gap"))} if lead == 1 else {}}
            for i, room in enumerate(rooms)}


def primary(result):
    deltas = {}
    for period, leads in result.items():
        deltas[period] = {}
        for room, metric in leads["1"]["rooms"].items():
            air = {tag: m["MAE_K"] for tag, m in metric["air"].items()}
            deltas[period][room] = {"combined_minus_drivers_K": air["1:drivers_and_stale"] - air["drivers_only"],
                                    "combined_minus_aged_K": air["1:drivers_and_stale"] - air["1:aged_gap"],
                                    "drivers_minus_mean_K": air["drivers_only"] - air["mean_gap"]}
    passes = all(d["combined_minus_drivers_K"] < 0 and d["combined_minus_aged_K"] < 0
                 for rooms in deltas.values() for d in rooms.values())
    return {"criterion_met": passes, "room_deltas": deltas}


def analyze(plan, source, pin):
    inherited, (_, radiant_design, _, radiant), old = source
    rooms, tape, available, solver, metric = load_tapes(source)
    ages = inherited["extra_delay_hours"]
    cases = list(windows(tape["train"], available["train"], ages, 1))
    training = {"pairs": len(cases), "issue_sha256": issue_hash(cases)}
    need(training == old["training"], "same paired calibration dates")
    fitted = calibrate(cases, tape["train"], ages, solver)
    thermal = radiant["models"]["radiant"]
    thermal = {**thermal, "coefficients": list(map(Q, thermal["coefficients"]))}
    aged = {int(a): [{k: Q(v) for k, v in row.items()} for row in fit] for a, fit in old["calibration"].items()}
    limits = [v * MICRO for v in radiant_design["radiant_screen_degC"]]
    result = {}
    for year in ("year1", "year2"):
        result[year] = {}
        for lead in inherited["horizons_hours"]:
            key = str(lead)
            cases = list(windows(tape[year], available[year], ages, lead, inherited["utc_months"]))
            roster = {"pairs": len(cases), "issue_sha256": issue_hash(cases)}
            previous = old["scores"][year][key]
            need(all(previous[k] == v for k, v in roster.items()), "same evaluation cohort, including chronology")
            metrics = score(cases, tape[year], fitted, aged, thermal, ages, lead, rooms, metric, limits)
            for room, record in metrics.items():
                ref = previous["rooms"][room]
                pairs = [(tag, ref["common"][old_tag]) for tag, old_tag in (
                         ("persistence", "persistence"), ("mean_gap", "mean_gap"), ("timely", "timely_radiant"))]
                pairs += [(f"{a}:aged_gap", ref["delayed"][str(a)]["adapted_gap"]) for a in ages]
                need(all(json.loads(encode(record["air"][name])) == prior for name, prior in pairs), "exact prior comparator scores")
            result[year][key] = {**roster, "rooms": metrics}
    return {"study": plan["study"], "freeze_sha256": pin, "training": training,
            "coefficients": dict(zip(rooms, fitted, strict=True)), "scores": result, "primary": primary(result)}


def manifest(plan):
    return {"study": plan["study"], "before_first_driver_gap_fit": True,
            "files_sha256": {name: digest(HERE / name) for name in FILES}}


def frozen(plan, pin):
    path = HERE / "freeze.json"
    need(pin == digest(path) and read(path) == manifest(plan), "external pin and unchanged driver gap method")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    source = bind(plan)

    def save(path, obj):
        payload = encode(obj)
        if args.action == "replay":
            need(path.read_bytes() == payload, f"exact replay {path.name}")
        else:
            with path.open("xb") as handle:
                handle.write(payload)

    if args.action == "freeze":
        save(HERE / "freeze.json", manifest(plan))
        print(digest(HERE / "freeze.json"))
        return
    pin = args.freeze_sha256
    frozen(plan, pin)
    output = HERE / "results"
    if args.action == "capture":
        output.mkdir()
    save(output / "first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    card = analyze(plan, source, pin)
    save(output / "study.json", card)
    print(json.dumps({"status": "PASS", "criterion_met": card["primary"]["criterion_met"],
                      "study_sha256": digest(output / "study.json")}))


if __name__ == "__main__":
    main()
