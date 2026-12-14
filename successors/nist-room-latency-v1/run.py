"""Evaluate room forecasts on a fixed issue/endpoint roster under delayed inputs."""

import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path

from latency import ARMS, FEATURES, HOUR, admitted, check_fit, metrics, observation, paired_days, require


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
FORCING = HERE.parent / "nist-room-forcing-v1"
FROZEN = ("README.md", "protocol.json", "latency.py", "run.py", "tests/test_latency.py")


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(",", ":")) + "\n").encode()


def parents(plan):
    frozen = FORCING / "freeze.json"
    prior = FORCING / "results/study.json"
    timing = OWNER / "docs/results/2026/11-21/nist-minute-parity-findings.md"
    require(digest(frozen) == plan["forcing_freeze_sha256"] and digest(prior) == plan["forcing_result_sha256"]
            and digest(timing) == plan["minute_parity_findings_sha256"],
            "accepted forecast result and selected timing evidence")
    observations = FORCING / "observations.py"
    require(digest(observations) == load(frozen)["files_sha256"]["observations.py"], "pinned observation importer")
    return observations


def cases(rows, horizon, history, delay, driver_delay):
    return [(room, features, path[-1].target) for label, path in rows
            for room, features in (observation(label, path, horizon, history, delay, driver_delay),)]


def fit_case(inputs, fit):
    samples = [(features, target - room) for room, features, target in inputs]
    card = fit(samples, FEATURES)
    check_fit(samples, card)
    return card


def evaluate_delay(periods, history, horizon, delay, frozen, parent):
    train, test = (cases(periods[phase], horizon, history, delay, delay) for phase in ("train", "test"))
    card = fit_case(train, parent.fit)
    if delay:
        timely = fit_case(cases(periods["train"], horizon, history, delay, 0), parent.fit)
        current = cases(periods["test"], horizon, history, delay, 0)
    else:
        timely, current = card, test
    errors = {name: [] for name in ARMS}
    for (room, features, target), (same, fresh, endpoint) in zip(test, current, strict=True):
        require(same == room and endpoint == target, "one target and room state for both age-aware arms")
        residual = room - target
        errors["persistence"].append(residual)
        errors["frozen_nominal"].append(residual + parent.prediction(frozen, features))
        errors["age_aware"].append(residual + parent.prediction(card, features))
        errors["timely_drivers"].append(residual + parent.prediction(timely, fresh))
    dates = [(label + HOUR).date().isoformat() for label, _ in periods["test"]]
    scores = {name: {**metrics(samples), "paired_to_persistence": paired_days(samples, errors["persistence"], dates)}
              for name, samples in errors.items()}
    return {"fits": {"age_aware": card, "timely_drivers": timely}, "scores": scores,
            "paired_timely_to_age_aware": paired_days(errors["timely_drivers"], errors["age_aware"], dates)}


def calculate(plan, pin):
    spec = importlib.util.spec_from_file_location("frozen_observation_loader", parents(plan))
    loader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loader)
    parent, _, reference, _, stamps, edges, boundaries = loader.source(plan)
    delays = plan["extra_delay_hours"]
    history = max(delays)
    rooms = {}
    test_count = fit_count = endpoints = 0
    for name, series in edges.items():
        forecasts = {}
        for horizon in plan["horizons_hours"]:
            periods, dispositions, tape = admitted(stamps, series, boundaries, history, horizon)
            require(periods["train"] and periods["test"], "both time partitions supported")
            frozen = parent.convert(reference["rooms"][name]["horizons"][str(horizon)]["direct_fits"]["hvac"])
            scores = {str(delay): evaluate_delay(periods, history, horizon, delay, frozen, parent) for delay in delays}
            forecasts[str(horizon)] = {
                "test_windows": len(periods["test"]), "train_windows": len(periods["train"]),
                "dispositions": dispositions, "issue_tape_sha256": tape, "delays": scores,
            }
            test_count += len(periods["test"])
            endpoints += len(periods["test"]) * len(delays) * len(ARMS)
            fit_count += len(delays) + sum(d > 0 for d in delays)
        rooms[name] = forecasts
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin,
            "counts": {"joined_hours": len(stamps), "room_edges_compared": sum(map(len, edges.values())),
                       "test_windows": test_count, "endpoint_scores": endpoints, "certified_fits": fit_count},
            "rooms": rooms}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = load(HERE / "protocol.json")
    freeze = HERE / "freeze.json"
    payload = {"version": plan["version"], "before_first_latency_comparison": True,
               "files_sha256": {name: digest(HERE / name) for name in FROZEN}}
    if args.action == "freeze":
        parents(plan)
        with freeze.open("xb") as stream:
            stream.write(encoded(payload))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == payload, "external pin and frozen study")
    output = HERE / "results"
    if args.action == "capture":
        output.mkdir()
        with (output / "first-attempt.json").open("xb") as stream:
            stream.write(encoded({"freeze_sha256": pin, "exclusive": True}))
    body = encoded(calculate(plan, pin))
    result = output / "study.json"
    if args.action == "capture":
        with result.open("xb") as stream:
            stream.write(body)
    else:
        require(result.read_bytes() == body, "exact latency result replay")
    print(json.dumps({"status": "PASS", "freeze_sha256": pin, "study_sha256": digest(result)}))


if __name__ == "__main__":
    main()
