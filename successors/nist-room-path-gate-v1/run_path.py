"""Seal, capture and replay the comparison of endpoint and path decisions."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q
import json
from pathlib import Path
import sys

from path_gate import Window, day_scores, summarize

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
BANDS = HERE.with_name("nist-room-day-bands-v1")
GATE = HERE.with_name("nist-room-excursion-gate-v1")
sys.path[:0] = [str(BANDS), str(GATE)]
import run as earlier
from gate import cutoff
from run import digest, encode, load, require

FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("README.md", "protocol.json", "path_gate.py", "run_path.py", "audit_path.py", "tests/test_path.py")
DAY_RECEIPT = OWNER / "docs/results/2026/11-25/nist-room-day-bands-verification.json"
GATE_RECEIPT = OWNER / "docs/results/2026/11-28/nist-room-excursion-gate-verification.json"


def bind():
    plan = load(HERE / "protocol.json")
    upstream = ((BANDS, DAY_RECEIPT, "day_band_receipt_sha256", "sha256"),
                (GATE, GATE_RECEIPT, "previous_gate_receipt_sha256", "files_sha256"))
    for directory, receipt, key, map_key in upstream:
        require(digest(receipt) == plan[key], f"pinned receipt {receipt.name}")
        known = load(receipt)
        require(known["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in known[map_key].items()),
                f"unchanged evidence {receipt.name}")
        require(all(digest(directory / p) == pin for p, pin in load(directory / "freeze.json")["files_sha256"].items()),
                f"unchanged upstream method {directory.name}")
    original = load(BANDS / "protocol.json")
    accepted = load(BANDS / "results/study.json")
    freeze = {"study": plan["study"], "files_sha256": {p: digest(HERE / p) for p in FILES},
              "day_band_receipt_sha256": plan["day_band_receipt_sha256"],
              "previous_gate_receipt_sha256": plan["previous_gate_receipt_sha256"]}
    return plan, original, accepted, earlier.upstream(original), freeze


def extract_studies(plan, original, accepted, upstream):
    transfer, source_plan, study = upstream
    lead = plan["horizon_hours"]
    history = max(source_plan["extra_delay_hours"])
    delay = original["forecast_delay_extra_hours"]
    require(lead == 12 and delay == 1 and lead in original["horizons_hours"], "frozen horizon and delay")
    old, fitted = transfer.bind(source_plan)
    inputs = transfer.bodies(source_plan)
    horizon, design, reference, _, stamps, edges, bounds = transfer.source(old)
    scorer, design2, prior, bodies, fields, reader, _ = horizon.bind(design)
    stamps2, edges2, bounds2, _ = transfer.year2(source_plan, horizon, design2, prior, fields, inputs, reader, scorer)
    selected = accepted["arms"]["age_aware"]["daily_absolute_max_K"]
    periods = {}
    for name, samples, source, span, days in (
        ("year1", stamps, edges, bounds, selected["calibration"]),
        ("year2", stamps2, edges2, bounds2, selected["full_transfer"]),
    ):
        windows = {d: defaultdict(dict) for d in days}
        for room, series in sorted(source.items()):
            roster, disposition, pin = transfer.admitted(samples, series, span, history, lead)
            train = fitted["rooms"][room][str(lead)]
            holdout = study["rooms"][room][str(lead)]
            expected = ((train["dispositions"], train["issue_tape_sha256"]) if name == "year1"
                        else (holdout["year2_dispositions"], holdout["year2_issue_tape_sha256"]))
            require((disposition, pin) == expected, "frozen 12-hour issue roster")
            nominal = horizon.convert(reference["rooms"][room]["horizons"][str(lead)]["direct_fits"]["hvac"])
            card = train["delays"][str(delay)]["fits"]
            forecast = transfer.forecasts(roster["test"], lead, history, delay, nominal, card, horizon)
            known = holdout["delays"][str(delay)][name]["all"]
            metrics = {arm: transfer.metrics([e[arm] for _, e in forecast]) for arm in transfer.ARMS}
            require(len(forecast) == known["issues"] and json.loads(encode(metrics)) == known["scores"],
                    "all inherited 12-hour forecast metrics")
            daily_maxima = defaultdict(Q)
            for (label, chain), (issue, errors) in zip(roster["test"], forecast, strict=True):
                target = issue + lead * transfer.HOUR
                day = target.date().isoformat()
                if day not in windows:
                    continue
                stale = chain[history - delay].room
                changes = tuple(edge.target - stale for edge in chain[history:])
                hour = target.hour
                require(len(changes) == lead and issue == label + transfer.HOUR and target.utcoffset().total_seconds() == 0
                        and target.minute == target.second == target.microsecond == 0
                        and errors["persistence"] == -changes[-1] and hour not in windows[day][room],
                        "source label, same stale reference and unique target clock")
                score = abs(errors["age_aware"] - errors["persistence"])
                windows[day][room][hour] = Window(stale, changes, score)
                daily_maxima[day] = max(daily_maxima[day], abs(errors["age_aware"]))
            require(daily_maxima == {d: Q(row[f"{room}/{lead}h"]) for d, row in days.items()},
                    "inherited age-aware absolute error maxima on every complete day")
        for daily in windows.values():
            require(daily.keys() == source.keys() and all(set(rows) == set(range(24)) for rows in daily.values()),
                    "both complete room target-days")
            for room, hours in daily.items():
                daily[room] = tuple(hours[i] for i in range(24))
        periods[name] = windows

    lo, hi = original["primary_transfer_target_dates"]
    groups = {"calibration": periods["year1"],
              "matched_transfer": {d: v for d, v in periods["year2"].items() if lo <= d < hi},
              "full_transfer": periods["year2"]}
    require({k: len(v) for k, v in groups.items()}
            == {k: v["complete_days"] for k, v in accepted["admission"].items()}, "same complete-day denominators")
    return groups, {"year1": bodies["indoor"], "year2": inputs["indoor"]}, prior["indoor_columns"]


def calculate(plan, accepted, groups, pin):
    limit, budget = Q(plan["excursion_K"]), Q(plan["daily_error_budget"])
    thresholds = {name: cutoff(days, budget) for name, days in day_scores(groups["calibration"], limit).items()}
    active = {name: card["strict_cutoff_K"] for name, card in thresholds.items()}
    return {"study": plan["study"], "freeze_sha256": pin, "admission": accepted["admission"],
            "calibration_thresholds": thresholds,
            "scores": {part: summarize(days, limit, active) for part, days in groups.items()}}


def claim(path, value):
    with path.open("xb") as stream:
        stream.write(encode(value))


def admit(expected, pin):
    require(digest(FREEZE) == pin and load(FREEZE) == expected, "externally pinned path-gate method")
    return {"study": expected["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    require(load(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned path-gate result")
    return load(path)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, expected = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh path-gate study")
        claim(FREEZE, expected)
        print(digest(FREEZE))
        return
    marker = admit(expected, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    groups, _, _ = extract_studies(*inputs)
    result = calculate(inputs[0], inputs[2], groups, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        require(path.read_bytes() == encode(result), "byte-identical path-gate replay")
    print(digest(path))


if __name__ == "__main__":
    main()
