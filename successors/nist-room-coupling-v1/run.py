"""Capture and replay the registered reciprocal two-room forecast comparison."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path

from coupling import Pair, fit, predict, stats


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nist-room-transfer-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/nist-room-transfer-verification.json"
FILES = ("README.md", "protocol.json", "coupling.py", "run.py", "audit.py", "tests/test_coupling.py")


def need(condition, label):
    if not condition:
        raise ValueError(label)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(record):
    return (json.dumps(record, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def bind(plan):
    need(digest(RECEIPT) == plan["transfer_receipt_sha256"], "pinned thermal transfer receipt")
    receipt = load(RECEIPT)
    need(receipt["status"] == "PASS", "accepted previous study")
    for name, pin in receipt["files_sha256"].items():
        need(digest(OWNER / name) == pin, f"unchanged transfer evidence {name}")
    for name, pin in load(PARENT / "freeze.json")["files_sha256"].items():
        need(digest(PARENT / name) == pin, f"unchanged transfer method {name}")
    spec = importlib.util.spec_from_file_location("coupling_room_transfer", PARENT / "run.py")
    transfer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(transfer)
    return transfer


def paired(periods, room_names, phase, history, hour):
    left, right = (dict(x[phase]) for x in periods)
    pairs = []
    for label in sorted(left.keys() & right.keys()):
        a, b = left[label][history], right[label][history]
        drivers = (a.outdoor, a.power, a.duct)
        need(drivers == (b.outdoor, b.power, b.duct), f"shared inputs for {room_names}")
        pairs.append(Pair(label + hour, (a.room, b.room), drivers, (a.target, b.target)))
    return pairs


def observations(plan, transfer):
    source_plan = load(PARENT / "protocol.json")
    latency, accepted = transfer.bind(source_plan)
    archived = load(PARENT / "results/study.json")
    lead, history = plan["lead_hours"], plan["preissue_history_hours"]
    need(lead == 1 and lead in source_plan["horizons_hours"]
         and plan["extra_delay_hours"] == 0 and history == max(source_plan["extra_delay_hours"])
         and plan["matched_utc_months"] == source_plan["comparison_utc_months"], "inherited issue and target clock")
    horizon, design, _, _, stamps, edges, bounds = transfer.source(latency)
    scorer, hourly, prior, _, fields, reader, _ = horizon.bind(design)
    second_stamps, second_edges, second_bounds, _ = transfer.year2(
        source_plan, horizon, hourly, prior, fields, transfer.bodies(source_plan), reader, scorer)
    rooms = tuple(prior["indoor_columns"])
    need(len(rooms) == 2 and tuple(edges) == tuple(second_edges) == rooms, "registered room roles and order")
    selected = {}
    for year, times, series, limits in (("year1", stamps, edges, bounds),
                                       ("year2", second_stamps, second_edges, second_bounds)):
        periods = []
        for room in rooms:
            windows, dispositions, tape = transfer.admitted(times, series[room], limits, history, lead)
            if year == "year1":
                ref = accepted["rooms"][room][str(lead)]
                expected = ref["dispositions"], ref["issue_tape_sha256"]
            else:
                ref = archived["rooms"][room][str(lead)]
                expected = ref["year2_dispositions"], ref["year2_issue_tape_sha256"]
            need((dispositions, tape) == expected, f"unchanged {year} issue roster {room}")
            periods.append(windows)
        selected[year] = paired(periods, rooms, "test", history, transfer.HOUR)
        if year == "year1":
            selected["train"] = paired(periods, rooms, "train", history, transfer.HOUR)
    need(all(selected.values()) and selected["train"][-1].issue + transfer.HOUR <= selected["year1"][0].issue,
         "nonempty chronological partitions with separate training endpoints")
    return rooms, selected


def partitions(rows, plan):
    selected = [j for j, r in enumerate(rows) if r.issue.month in plan["matched_utc_months"]]
    threshold = Q(plan["temperature_separation_threshold_K"])
    split = [j for j in selected if abs(rows[j].start[0] - rows[j].start[1]) >= threshold]
    upper = set(split)
    return {"all": range(len(rows)), "common_months": selected, "common_months_separation_ge_1K": split,
            "common_months_separation_lt_1K": [j for j in selected if j not in upper]}


def scores(rows, rooms, cards, plan, transfer):
    roster = partitions(rows, plan)
    dates = [pair.issue.date().isoformat() for pair in rows]
    result = {}
    for index, room in enumerate(rooms):
        errors = {"persistence": [pair.start[index] - pair.target[index] for pair in rows]}
        for label, card in cards.items():
            ratio = card["capacity_ratio"]
            errors[label] = [predict(pair, index, ratio, card["coefficients"]) - pair.target[index] for pair in rows]
        summary = {}
        for group, indices in roster.items():
            reference = [errors["zero_exchange"][j] for j in indices]
            subset = [dates[j] for j in indices]
            values = {}
            if reference:
                for name, vector in errors.items():
                    delta = [vector[j] for j in indices]
                    days = transfer.paired_days(delta, reference, subset)
                    del days["per_day_delta_MAE_K"]
                    values[name] = {**transfer.metrics(delta), "paired_days_vs_zero": days}
            summary[group] = {"count": len(indices), "arms": values}
        result[room] = summary
    return result


def study(plan, pin, transfer):
    rooms, paired_rows = observations(plan, transfer)
    regression = transfer.module("coupling_linear_solver", transfer.HVAC / "regression.py")
    training = [stats(paired_rows["train"], j) for j in range(2)]
    primary = Q(plan["primary_capacity_ratio"])
    cards = {"zero_exchange": {"capacity_ratio": None, **fit(training, None, regression.solve)}}
    for ratio in map(Q, plan["capacity_ratios_bedroom_to_living"]):
        need(ratio > 0, "positive bedroom-to-living heat capacity ratio")
        cards[f"passive_{ratio}"] = {"capacity_ratio": ratio, **fit(training, ratio, regression.solve)}
    cards["signed_diagnostic"] = {"capacity_ratio": primary, **fit(training, primary, regression.solve, passive=False)}
    output = {y: scores(paired_rows[y], rooms, cards, plan, transfer) for y in ("year1", "year2")}
    primary_label = f"passive_{primary}"
    deltas = {}
    for year, summary in output.items():
        deltas[year] = {}
        for room, grouped in summary.items():
            arms = grouped["common_months"]["arms"]
            deltas[year][room] = arms[primary_label]["MAE_K"] - arms["zero_exchange"]["MAE_K"]
    positive = cards[primary_label]["coefficients"][-1] > 0
    criterion = positive and all(d < 0 for by_room in deltas.values() for d in by_room.values())
    rosters = {group: {"pairs": len(rows), "issue_sha256": sha256(encode([r.issue.isoformat() for r in rows])).hexdigest()}
               for group, rows in paired_rows.items()}
    return {"study": plan["study"], "freeze_sha256": pin, "rooms": rooms, "rosters": rosters, "models": cards,
            "scores": output, "primary": {"criterion_met": criterion, "positive_exchange": positive,
                                          "paired_delta_MAE_K": deltas}}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = load(HERE / "protocol.json")
    transfer = bind(plan)
    freeze = HERE / "freeze.json"
    baseline = {"study": plan["study"], "before_first_joint_fit": True,
                "files_sha256": {name: digest(HERE / name) for name in FILES}}
    if args.action == "freeze":
        with freeze.open("xb") as writer:
            writer.write(encode(baseline))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    need(digest(freeze) == pin and load(freeze) == baseline, "external pin and unchanged protocol")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()

    def retain(name, item):
        path = out / name
        content = encode(item)
        if args.action == "capture":
            with path.open("xb") as writer:
                writer.write(content)
        else:
            need(path.read_bytes() == content, f"byte-identical replay {name}")

    retain("first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    result = study(plan, pin, transfer)
    retain("study.json", result)
    print(json.dumps({"status": "PASS", "roster_counts": {k: v["pairs"] for k, v in result["rosters"].items()},
                      "criterion_met": result["primary"]["criterion_met"],
                      "study_sha256": digest(out / "study.json")}))


if __name__ == "__main__":
    main()
