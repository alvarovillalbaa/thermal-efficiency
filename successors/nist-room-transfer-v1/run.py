"""Test frozen Year 1 hourly room forecasts on the Year 2 NIST archive."""

import argparse
from collections import defaultdict
import csv
from hashlib import md5
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
LATENCY = HERE.parent / "nist-room-latency-v1"
FORCING = HERE.parent / "nist-room-forcing-v1"
HVAC = HERE.parent / "nist-hvac-forecast-v1"
DRIFT = HERE.parent / "nist-room-drift-v1"
SOURCE = HERE.parent / "nist-source-body-v1" / "raw"
RECEIPT = OWNER / "docs/results/2026/11-25/nist-room-latency-verification.json"
FROZEN = ("README.md", "protocol.json", "acquisition.json", "run.py", "tests/test_transfer.py")

sys.path.insert(0, str(LATENCY))
from latency import ARMS, HOUR, admitted, metrics, observation, paired_days, require
sys.path.pop(0)

sys.path.insert(0, str(FORCING))
from observations import digest, encoded, load, module, source
sys.path.pop(0)


def bind(plan):
    require(digest(RECEIPT) == plan["latency_owner_receipt_sha256"], "accepted latency receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS", "accepted Year 1 study")
    for role in ("freeze", "result"):
        artifact = receipt[role]
        require(digest(OWNER / artifact["path"]) == artifact["sha256"], f"unchanged latency {role}")
    frozen = load(LATENCY / "freeze.json")
    for name, expected in frozen["files_sha256"].items():
        require(digest(LATENCY / name) == expected, f"unchanged latency file {name}")
    old = load(LATENCY / "protocol.json")
    accepted = load(LATENCY / "results/study.json")
    require(accepted["freeze_sha256"] == receipt["freeze"]["sha256"]
            and accepted["status"] == "PASS"
            and set(plan["horizons_hours"]) <= set(old["horizons_hours"])
            and plan["extra_delay_hours"] == old["extra_delay_hours"],
            "identical observation schedule and frozen coefficients")
    require(digest(FORCING / "freeze.json") == old["forcing_freeze_sha256"]
            and digest(FORCING / "observations.py") == load(FORCING / "freeze.json")["files_sha256"]["observations.py"],
            "pinned observation importer")
    return old, accepted


def bodies(plan):
    index = SOURCE / "hashes-current.csv"
    require(digest(index) == plan["publisher_index_sha256"], "preserved publisher digest index")
    with index.open(newline="") as stream:
        listed = {row["#file"]: row for row in csv.DictReader(stream)}
    paths = {}
    for name, item in load(HERE / "acquisition.json")["bodies"].items():
        path = OWNER / item["owner_path"]
        body = path.read_bytes()
        entry = listed[item["url"]]
        require(digest(path) == item["sha256"] and len(body) == item["http_bytes"]
                and md5(body, usedforsecurity=False).hexdigest() == item["etag_md5"]
                and item["http_status"] == 200, f"retained HTTPS byte identity for {name}")
        require(entry["sha256hash"] == item["advertised_sha256"]
                and entry["md5hash"] == item["advertised_md5"]
                and int(entry["bytes"]) == item["index_bytes"]
                and item["sha256"] != item["advertised_sha256"],
                f"recorded publisher discrepancy for {name}")
        paths[name] = path
    require(set(paths) == {"metadata", "indoor", "outdoor", "hvac"}, "complete acquisition")
    return paths


def year2(plan, horizon, design, prior, fields, paths, reader, scorer):
    with paths["metadata"].open(newline="") as stream:
        metadata = {row[""]: row for row in csv.DictReader(stream)}
    power = set(prior["power_columns"])
    for names in fields.values():
        for name in names:
            row = metadata[name]
            require(row["Units"] == ("W" if name in power else "degrees C")
                    and row["Aggregation_Method"] == "Average", f"Year 2 units for {name}")
    tables = {name: reader.table(paths[name], columns) for name, columns in fields.items()}
    independent = module("transfer_independent", HVAC / "independent.py", scorer)
    for name, data in tables.items():
        decoded = independent.parse(paths[name], fields[name])
        require({t: (label, values) for t, (_, label, values) in data.items()} == decoded,
                f"independent Year 2 timestamp and value parity for {name}")
    stamps, edges = horizon.group_source(tables, design, prior, scorer)
    start, end = (reader.instant(plan[k]) for k in ("year2_start", "year2_end"))
    return stamps, edges, (start, start, end), {k: len(v) for k, v in tables.items()}


def forecasts(rows, lead, history, delay, nominal, frozen, parent):
    age_aware = parent.convert(frozen["age_aware"])
    timely = parent.convert(frozen["timely_drivers"])
    output = []
    for label, path in rows:
        room, delayed_features = observation(label, path, lead, history, delay, delay)
        same_room, timely_features = observation(label, path, lead, history, delay, 0)
        require(room == same_room, "identical target-room observation")
        residual = room - path[-1].target
        errors = {
            "persistence": residual,
            "frozen_nominal": residual + parent.prediction(nominal, delayed_features),
            "age_aware": residual + parent.prediction(age_aware, delayed_features),
            "timely_drivers": residual + parent.prediction(timely, timely_features),
        }
        output.append((label + HOUR, errors))
    return output


def summarize(rows):
    require(rows, "nonempty score partition")
    dates = [issue.date().isoformat() for issue, _ in rows]
    errors = {arm: [record[arm] for _, record in rows] for arm in ARMS}
    daily = paired_days(errors["timely_drivers"], errors["age_aware"], dates)
    daily.pop("per_day_delta_MAE_K")
    return {"issues": len(rows), "scores": {arm: metrics(values) for arm, values in errors.items()},
            "paired_days_timely_vs_delayed_drivers": daily}


def compare(years, months, previous):
    records = {}
    for year, rows in years.items():
        monthly = defaultdict(list)
        for row in rows:
            monthly[row[0].month].append(row)
        selected = [row for row in rows if row[0].month in months]
        require(set(months) <= monthly.keys(), "each registered comparison month represented")
        records[year] = {"all": summarize(rows), "common_months": summarize(selected),
                         "months": {str(m): summarize(items) for m, items in sorted(monthly.items())}}
    actual = records["year1"]["all"]["scores"]
    require(json.loads(encoded(actual)) == {
        arm: {k: v for k, v in previous[arm].items() if k != "paired_to_persistence"}
        for arm in ARMS
    }, "exact Year 1 latency score parity")
    return records


def evaluate(p, pin, old, accepted, paths):
    parent, protocol, reference, _, stamps, edges, bounds = source(old)
    scorer, design, prior, _, fields, reader, _ = parent.bind(protocol)
    other_stamps, other_edges, other_bounds, raw_counts = year2(p, parent, design, prior, fields, paths, reader, scorer)
    history = max(p["extra_delay_hours"])
    rooms = {}
    counts = {"year1_joined_labels": len(stamps), "year2_joined_labels": len(other_stamps),
              "year2_channel_rows": raw_counts, "year1_matched_windows": 0, "year2_matched_windows": 0,
              "endpoint_scores": 0, "exact_year1_fit_arm_metrics_groups": 0}
    for name, series in edges.items():
        rooms[name] = {}
        for lead in p["horizons_hours"]:
            older, disposition, tape = admitted(stamps, series, bounds, history, lead)
            newer, newer_disposition, newer_tape = admitted(other_stamps, other_edges[name], other_bounds, history, lead)
            prior_lead = accepted["rooms"][name][str(lead)]
            require(len(older["test"]) == prior_lead["test_windows"] and tape == prior_lead["issue_tape_sha256"]
                    and disposition == prior_lead["dispositions"], "exact Year 1 issue roster parity")
            counts["year1_matched_windows"] += len(older["test"])
            counts["year2_matched_windows"] += len(newer["test"])
            nominal = parent.convert(reference["rooms"][name]["horizons"][str(lead)]["direct_fits"]["hvac"])
            forecasts_by_delay = {}
            for delay in p["extra_delay_hours"]:
                registered = prior_lead["delays"][str(delay)]
                errors = {k: forecasts(v["test"], lead, history, delay, nominal, registered["fits"], parent)
                          for k, v in (("year1", older), ("year2", newer))}
                forecasts_by_delay[str(delay)] = compare(errors, p["comparison_utc_months"], registered["scores"])
                counts["endpoint_scores"] += (len(older["test"]) + len(newer["test"])) * len(ARMS)
                counts["exact_year1_fit_arm_metrics_groups"] += len(ARMS)
            rooms[name][str(lead)] = {"delays": forecasts_by_delay, "year2_dispositions": newer_disposition,
                                     "year2_issue_tape_sha256": newer_tape}
    primary = {}
    for name, horizons in rooms.items():
        primary[name] = {}
        for year, record in horizons["1"]["delays"]["1"].items():
            score = record["common_months"]["scores"]
            primary[name][year] = {
                "timely_minus_age_aware_MAE_K": score["timely_drivers"]["MAE_K"] - score["age_aware"]["MAE_K"],
                "age_aware_minus_persistence_MAE_K": score["age_aware"]["MAE_K"] - score["persistence"]["MAE_K"],
                "timely_minus_persistence_MAE_K": score["timely_drivers"]["MAE_K"] - score["persistence"]["MAE_K"],
            }
    benefit = all(v["timely_minus_age_aware_MAE_K"] < 0 for years in primary.values() for v in years.values())
    return {"status": "PASS", "version": p["version"], "freeze_sha256": pin, "counts": counts,
            "primary": {"timing_benefit_repeated": benefit, "pooled_common_months_deltas": primary}, "rooms": rooms}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = load(HERE / "protocol.json")
    old, accepted = bind(plan)
    paths = bodies(plan)
    freeze = HERE / "freeze.json"
    payload = {"version": plan["version"], "before_first_scoring": True,
               "files_sha256": {name: digest(HERE / name) for name in FROZEN}}
    if args.action == "freeze":
        with freeze.open("xb") as stream:
            stream.write(encoded(payload))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == payload, "external pin and frozen transfer study")
    output = HERE / "results"
    if args.action == "capture":
        output.mkdir()
        with (output / "first-attempt.json").open("xb") as stream:
            stream.write(encoded({"freeze_sha256": pin, "exclusive": True}))
    result = evaluate(plan, pin, old, accepted, paths)
    record = output / "study.json"
    if args.action == "capture":
        with record.open("xb") as stream:
            stream.write(encoded(result))
    else:
        require(record.read_bytes() == encoded(result), "exact transfer study replay")
    print(json.dumps({"status": "PASS", "counts": result["counts"], "study_sha256": digest(record)}))


if __name__ == "__main__":
    main()
