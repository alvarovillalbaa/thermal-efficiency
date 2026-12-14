"""Freeze, capture and replay the NIST complete-day band comparison."""

import argparse
from collections import defaultdict
from datetime import date
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path

from bands import Group, calibrate, complete_days, max_errors, score


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
TRANSFER = HERE.parent / "nist-room-transfer-v1"
RECEIPT = OWNER / "docs/results/2026/11-25/nist-room-transfer-verification.json"
FROZEN = ("README.md", "protocol.json", "bands.py", "run.py", "tests/test_bands.py")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def upstream(plan):
    require(digest(RECEIPT) == plan["transfer_receipt_sha256"], "pinned transfer receipt")
    evidence = load(RECEIPT)
    require(evidence["status"] == "PASS", "accepted transfer study")
    for filename, pin in evidence["files_sha256"].items():
        require(digest(OWNER / filename) == pin, f"unchanged transfer evidence {filename}")
    freeze = load(TRANSFER / "freeze.json")
    for name, pin in freeze["files_sha256"].items():
        require(digest(TRANSFER / name) == pin, f"unchanged transfer source {name}")
    spec = importlib.util.spec_from_file_location("frozen_room_transfer", TRANSFER / "run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, load(TRANSFER / "protocol.json"), load(TRANSFER / "results/study.json")


def index_scores(p, module, parent_plan, transfer):
    old, accepted = module.bind(parent_plan)
    paths = module.bodies(parent_plan)
    parent, design, reference, _, stamps, edges, bounds = module.source(old)
    scorer, hourly_design, prior, _, fields, reader, _ = parent.bind(design)
    new_stamps, new_edges, new_bounds, raw_counts = module.year2(
        parent_plan, parent, hourly_design, prior, fields, paths, reader, scorer)
    delay = p["forecast_delay_extra_hours"]
    history = max(parent_plan["extra_delay_hours"])
    require(delay in parent_plan["extra_delay_hours"] and delay == 1, "registered room delay")
    arms = module.ARMS
    indexed = {"year1": {}, "year2": {}}
    count = 0
    for name, series in sorted(edges.items()):
        for lead in p["horizons_hours"]:
            group = Group(name, lead)
            y1 = module.admitted(stamps, series, bounds, history, lead)
            y2 = module.admitted(new_stamps, new_edges[name], new_bounds, history, lead)
            source_fit = accepted["rooms"][name][str(lead)]
            source_transfer = transfer["rooms"][name][str(lead)]
            require((y1[1], y1[2]) == (source_fit["dispositions"], source_fit["issue_tape_sha256"])
                    and (y2[1], y2[2]) == (source_transfer["year2_dispositions"],
                                            source_transfer["year2_issue_tape_sha256"]),
                    "archived Year 1 and Year 2 window dispositions")
            nominal = parent.convert(reference["rooms"][name]["horizons"][str(lead)]["direct_fits"]["hvac"])
            frozen = source_fit["delays"][str(delay)]["fits"]
            for year, y in (("year1", y1), ("year2", y2)):
                points = module.forecasts(y[0]["test"], lead, history, delay, nominal, frozen, parent)
                inherited = source_transfer["delays"][str(delay)][year]["all"]
                metrics = {arm: module.metrics([e[arm] for _, e in points]) for arm in arms}
                require(len(points) == inherited["issues"] and json.loads(encode(metrics)) == inherited["scores"],
                        "frozen forecast errors and cohort parity")
                count += len(arms)
                days = defaultdict(dict)
                for issue, errors in points:
                    target = issue + lead * module.HOUR
                    day = target.date().isoformat()
                    require(target.utcoffset().total_seconds() == 0
                            and target.minute == target.second == target.microsecond == 0
                            and target.hour not in days[day], "unique UTC hourly target")
                    days[day][target.hour] = errors
                indexed[year][group] = days
    require(len(indexed["year1"]) == len(indexed["year2"]) == 4 and count == 32,
            "both rooms and leads, all frozen model scores")
    return indexed, arms, count, raw_counts


def study(p, pin, indexed, arms, parity_checks, raw_counts):
    leads = p["horizons_hours"]
    periods = {
        "calibration": ("year1", p["calibration_target_dates"]),
        "matched_transfer": ("year2", p["primary_transfer_target_dates"]),
        "full_transfer": ("year2", p["transfer_target_dates"]),
    }
    samples = {}
    admission = {}
    for name, (year, dates) in periods.items():
        boundaries = list(map(date.fromisoformat, dates))
        days, counts = complete_days(indexed[year], *boundaries)
        require(days and counts["calendar_days"] == sum(counts.get(k, 0) for k in (
            "complete_days", "partial_days", "days_without_endpoints")), "complete and excluded date accounting")
        samples[name] = days
        admission[name] = counts
    require(samples["matched_transfer"].keys() <= samples["full_transfer"].keys(), "matched days in full transfer")
    groups = tuple(indexed["year1"])
    level, floor, limit = map(Q, (p["rank_level"], p["positive_scale_floor_K"], p["diagnostic_excursion_K"]))
    result = {}
    for arm in arms:
        widths, ranks, cal_max = calibrate(samples["calibration"], groups, leads, level, floor, arm)
        full_max = {day: max_errors(item, groups, arm) for day, item in samples["full_transfer"].items()}
        audit_max = {"calibration": cal_max, "full_transfer": full_max}
        out = {"calibration_ranks": ranks, "comparisons": {},
               "daily_absolute_max_K": {block: {day: {g.name: e for g, e in v.items()} for day, v in table.items()}
                                        for block, table in audit_max.items()}}
        for method, radii in widths.items():
            maxima = {"calibration": cal_max, "matched_transfer": full_max, "full_transfer": full_max}
            out["comparisons"][method] = {
                "half_widths_K": {g.name: q for g, q in radii.items()},
                "scores": {name: score(d, maxima[name], radii, groups, leads, limit, arm)
                           for name, d in samples.items()}
            }
        result[arm] = out
    primary = result["age_aware"]["comparisons"]["joint_day"]["scores"]["matched_transfer"]
    return {"status": "PASS", "version": p["version"], "freeze_sha256": pin,
            "source_checks": {"prior_metric_groups_reconciled": parity_checks, "year2_channel_rows": raw_counts},
            "admission": admission, "groups": [g.name for g in groups], "arms": result,
            "primary_joint_attained_90_percent": Q(primary["joint_covered_days"], primary["days"]) >= level}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = load(HERE / "protocol.json")
    parents = upstream(plan)
    freeze = HERE / "freeze.json"
    expected = {"version": plan["version"], "before_first_day_band_scores": True,
                "files_sha256": {p: digest(HERE / p) for p in FROZEN}}
    if args.action == "freeze":
        with freeze.open("xb") as stream:
            stream.write(encode(expected))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == expected, "external pin and unchanged interval study")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()

    def retain(name, obj):
        path = out / name
        body = encode(obj)
        if args.action == "capture":
            with path.open("xb") as stream:
                stream.write(body)
        else:
            require(path.read_bytes() == body, f"byte-identical replay {name}")

    retain("first-attempt.json", {"freeze_sha256": pin, "exclusive": True})
    value = study(plan, pin, *index_scores(plan, *parents))
    retain("study.json", value)
    print(json.dumps({"status": "PASS", "study_sha256": digest(out / "study.json"),
                      "admission": value["admission"]}))


if __name__ == "__main__":
    main()
