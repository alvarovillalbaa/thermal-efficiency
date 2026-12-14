"""Freeze, capture and replay causal residual updates across NIST years."""

import argparse
from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
import importlib.util
import json
from pathlib import Path

from residuals import MICRO, Point, candidates, corrections, score


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nist-room-transfer-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/nist-room-transfer-verification.json"
FILES = ("README.md", "protocol.json", "residuals.py", "run.py", "audit.py", "tests/test_residuals.py")


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def bind(plan):
    require(digest(RECEIPT) == plan["transfer_receipt_sha256"], "pinned transfer receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS", "accepted transfer study")
    for name, pin in receipt["files_sha256"].items():
        require(digest(OWNER / name) == pin, f"unchanged transfer evidence {name}")
    for name, pin in load(PARENT / "freeze.json")["files_sha256"].items():
        require(digest(PARENT / name) == pin, f"unchanged transfer code {name}")
    spec = importlib.util.spec_from_file_location("bound_room_transfer", PARENT / "run.py")
    transfer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(transfer)
    return transfer, load(PARENT / "protocol.json"), load(PARENT / "results/study.json")


def endpoints(plan, bound, year):
    source, source_plan, reference = bound
    old, accepted = source.bind(source_plan)
    parent, design, coefficients, _, stamps, edges, bounds = source.source(old)
    scorer, hourly, prior, _, fields, reader, _ = parent.bind(design)
    if year == "year2":
        paths = source.bodies(source_plan)
        stamps, edges, bounds, _ = source.year2(source_plan, parent, hourly, prior, fields, paths, reader, scorer)
    delay = plan["room_delay_hours"]
    history = max(source_plan["extra_delay_hours"])
    threshold = Fraction(plan["low_power_threshold_kW"])
    months = plan["matched_utc_months"]
    require(delay == 1 and delay in source_plan["extra_delay_hours"]
            and months == source_plan["comparison_utc_months"]
            and threshold * 1000 == prior["low_power_limit_W"], "registered availability, months and power regime")
    total = 0
    for room, series in sorted(edges.items()):
        for lead in plan["horizons_hours"]:
            lead_key = str(lead)
            archived = reference["rooms"][room][lead_key]
            trained = accepted["rooms"][room][lead_key]
            dispositions = (trained["dispositions"], trained["issue_tape_sha256"]) if year == "year1" else (
                archived["year2_dispositions"], archived["year2_issue_tape_sha256"])
            admitted, tally, tape = source.admitted(stamps, series, bounds, history, lead)
            require((tally, tape) == dispositions, f"unchanged issue roster {year} {room} {lead}")
            rows = admitted["test"]
            total += len(rows)
            nominal = parent.convert(coefficients["rooms"][room]["horizons"][lead_key]["direct_fits"]["hvac"])
            fits = trained["delays"][str(delay)]["fits"]
            forecasts = source.forecasts(rows, lead, history, delay, nominal, fits, parent)
            baseline = archived["delays"][str(delay)][year]
            for arm in plan["forecast_arms"]:
                values = [errors[arm] for _, errors in forecasts]
                matched = [errors[arm] for issue, errors in forecasts if issue.month in months]
                for block, valueset in (("all", values), ("common_months", matched)):
                    require(len(valueset) == baseline[block]["issues"] and
                            json.loads(encode(source.metrics(valueset))) == baseline[block]["scores"][arm],
                            f"exact anchor metrics {year} {room} {lead} {arm} {block}")
                driver_index = history - (delay if arm == "age_aware" else 0)
                points = []
                for (label, path), (issue, errors) in zip(rows, forecasts, strict=True):
                    require(issue == label + source.HOUR, "unchanged issue clock")
                    points.append(Point(issue, path[driver_index].power <= threshold, round(errors[arm] * MICRO)))
                yield (room, lead, arm), points
    require(total == reference["counts"][f"{year}_matched_windows"], "complete inherited endpoint population")


def matched_indices(points, months):
    return [i for i, point in enumerate(points) if point.issue.month in months]


def partition_score(points, offsets, indices):
    return score([points[i] for i in indices], [offsets[i] for i in indices])


def select(plan, bound, pin):
    lag = plan["target_feedback_release_hours"][0]
    policies = candidates(plan)
    selection = []
    for (room, lead, arm), points in endpoints(plan, bound, "year1"):
        indices = matched_indices(points, plan["matched_utc_months"])
        offsets = corrections(points, lead, lag, policies, plan)
        scores = {key: partition_score(points, offsets[key], indices) for key in policies}
        winner = min(policies, key=lambda key: scores[key]["corrected_MAE_K"])
        selection.append({"room": room, "lead_hours": lead, "arm": arm, "selected": winner,
                          "candidates": [{"policy": key, **scores[key]} for key in policies]})
    return {"freeze_sha256": pin, "selection_year": "year1", "feedback_lag_hours": lag, "groups": selection}


def evaluate(plan, bound, pin, selection, selection_pin):
    chosen = {(row["room"], row["lead_hours"], row["arm"]): tuple(row["selected"])
              for row in selection["groups"]}
    groups = []
    for key, points in endpoints(plan, bound, "year2"):
        room, lead, arm = key
        method = chosen.pop(key)
        indices = matched_indices(points, plan["matched_utc_months"])
        months = defaultdict(list)
        for i, point in enumerate(points):
            months[point.issue.strftime("%Y-%m")].append(i)
        evaluations = {}
        for lag in plan["target_feedback_release_hours"]:
            offsets = corrections(points, lead, lag, [method], plan)[method]
            evaluations[str(lag)] = {
                "all": score(points, offsets), "common_months": partition_score(points, offsets, indices),
                "months": {month: partition_score(points, offsets, rows) for month, rows in months.items()},
            }
        groups.append({"room": room, "lead_hours": lead, "arm": arm, "selected": method, "feedback": evaluations})
    require(not chosen, "every selected policy carried to Year 2")
    main_lag = str(plan["target_feedback_release_hours"][0])
    primary = {row["room"]: row["feedback"][main_lag]["common_months"]["delta_MAE_K"]
               for row in groups if row["lead_hours"] == 1 and row["arm"] == "timely_drivers"}
    require(len(primary) == 2, "both primary rooms scored")
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin,
            "selection_sha256": selection_pin, "evaluation_year": "year2",
            "primary": {"delta_MAE_K": primary, "both_rooms_improved": all(v < 0 for v in primary.values())},
            "groups": groups}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    bound = bind(plan)
    freeze = HERE / "freeze.json"
    payload = {"version": plan["version"], "before_first_scoring": True,
               "files_sha256": {name: digest(HERE / name) for name in FILES}}
    if args.action == "freeze":
        with freeze.open("xb") as stream:
            stream.write(encode(payload))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == payload, "external freeze pin and unchanged method")
    output = HERE / "results"
    if args.action == "capture":
        output.mkdir()

    def retain(name, value):
        path, body = output / name, encode(value)
        if args.action == "capture":
            with path.open("xb") as stream:
                stream.write(body)
        else:
            require(path.read_bytes() == body, f"byte-identical replay {name}")
        return digest(path)

    retain("first-attempt.json", {"freeze_sha256": pin, "exclusive": True})
    selection = select(plan, bound, pin)
    selection_pin = retain("selection.json", selection)
    result = evaluate(plan, bound, pin, selection, selection_pin)
    print(json.dumps({"status": "PASS", "selection_sha256": selection_pin,
                      "study_sha256": retain("study.json", result), "primary": result["primary"]}, default=str))


if __name__ == "__main__":
    main()
