"""Capture or replay the causal-input and measured-driver comparisons."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
import json

from drivers import CHANNELS, Drivers, audit_decay, blend, fit_decay, history_forecast, profiles, values
from observations import HERE, HOUR, PARENT, digest, encoded, load, require, source, windows


def forcing_cases(current, actual, history, weights):
    return {
        "hold": [current] * len(actual),
        "same_clock": history,
        "damped": [blend(current, prior, row) for prior, row in zip(history, weights, strict=True)],
        "measured_outdoor_only": [Drivers(row.outdoor, current.power, current.duct) for row in actual],
        "measured_hvac_only": [Drivers(current.outdoor, row.power, row.duct) for row in actual],
        "measured_all": actual,
    }


def closed_form(card, horizon):
    coefficient = card["coefficients"]
    thermal = coefficient["external_gradient_K"]
    carry = 1 - thermal
    power = coefficient["power_kW"]
    duct = coefficient["supply_minus_return_K"]
    response = [carry**(horizon - i - 1) for i in range(horizon)]
    steady = sum(response) * card["intercept_K"]
    weights = [(r * thermal, r * power, r * duct) for r in response]
    return carry**horizon, steady, weights


def check_endpoint(initial, rows, closure):
    carry, steady, weights = closure
    return carry * initial + steady + sum(a * b for row, terms in zip(rows, weights, strict=True)
                                           for a, b in zip(row, terms, strict=True))


def scores(records, arms):
    if not records:
        return {"windows": 0, "errors": {}}
    n = len(records)
    outputs = {}
    for arm in arms:
        signed = [item[arm] for item in records]
        distances = list(map(abs, signed))
        comparisons = {}
        for label in ("persistence", "hold"):
            changes = [a - abs(item[label]) for a, item in zip(distances, records, strict=True)]
            comparisons[label] = {"wins": sum(d < 0 for d in changes), "ties": sum(d == 0 for d in changes),
                                  "losses": sum(d > 0 for d in changes)}
        outputs[arm] = {"MAE_K": sum(distances) / n, "bias_K": sum(signed) / n,
                        "maximum_K": max(distances), "comparisons": comparisons}
    avg = {name: outputs[name]["MAE_K"] for name in outputs}
    return {"windows": n, "errors": outputs,
            "measured_driver_MAE_interaction_K": avg["measured_all"] - avg["measured_outdoor_only"]
            - avg["measured_hvac_only"] + avg["hold"]}


def check_baseline(result, saved):
    lineage = {"persistence": "persistence", "direct_hvac": "direct_hvac",
               "hold": "recursive_hold_hvac", "measured_all": "recursive_measured_hvac"}
    require(result["windows"] == saved["windows"], "same matched endpoint count")
    for name, original in lineage.items():
        for key in ("MAE_K", "bias_K", "maximum_K"):
            require(result["errors"][name][key] == Q(saved["errors"][original][key]),
                    f"exact earlier score for {name} and {key}")


def evaluate_horizon(samples, past, rho, card, direct, prior, parent, plan, horizon):
    weights = [tuple(value**i for value in rho) for i in range(horizon)]
    closure = closed_form(card, horizon)
    driver_error_sums = {name: [Q(0)] * 3 for name in ("hold", "same_clock", "damped")}
    records = []
    history_tape = sha256()
    missing = checked = 0
    minimum_lead_hours = None
    for window in samples:
        first, last = window.edges[0], window.edges[-1]
        current = values(first)
        history, available = history_forecast(window.origin, current, horizon, past)
        history_tape.update(encoded([window.origin.isoformat(),
                                     [value.isoformat() if value else None for value in available]]))
        for end in available:
            if end is None:
                missing += 1
            else:
                hours = (window.origin - end) // HOUR
                require(hours >= 24 - horizon, "historical edge availability margin")
                minimum_lead_hours = hours if minimum_lead_hours is None else min(hours, minimum_lead_hours)
                checked += 1
        observed = [values(edge) for edge in window.edges]
        cases = forcing_cases(current, observed, history, weights)
        predicted = {"persistence": first.room,
                     "direct_hvac": first.room + parent.prediction(direct, parent.features(first))}
        goal = last.target
        for name, drivers in cases.items():
            endpoint = parent.recursive(card, first.room, drivers)
            require(endpoint == check_endpoint(first.room, drivers, closure), "independent affine endpoint")
            predicted[name] = endpoint
            if name in driver_error_sums:
                totals = driver_error_sums[name]
                for forecast, actual in zip(drivers[1:], observed[1:], strict=True):
                    for i, (estimate, measured) in enumerate(zip(forecast, actual, strict=True)):
                        totals[i] += abs(estimate - measured)
        require(set(predicted) == set(plan["arms"]), "all registered comparisons")
        records.append((window.regime, {name: value - goal for name, value in predicted.items()}))
    pooled = scores([row for _, row in records], plan["arms"])
    check_baseline(pooled, prior["pooled"])
    roles = len(samples) * (horizon - 1)
    return {
        "pooled": pooled,
        "regimes": {label: scores([row for regime, row in records if regime == label], plan["arms"])
                    for label in ("all_low", "all_high", "threshold_crossing")},
        "later_driver_MAE": {name: {tag: value / roles for tag, value in zip(CHANNELS, totals, strict=True)}
                             for name, totals in driver_error_sums.items()},
        "history": {"dependency_tape_sha256": history_tape.hexdigest(), "trailing_profile_slots": checked,
                    "origin_fallback_slots": missing, "minimum_history_margin_hours": minimum_lead_hours},
    }


def calculate(plan, pin):
    parent, protocol, study, cards, stamps, edges, dates = source(plan)
    horizons = plan["horizons_hours"]
    calibration = plan["calibration_horizon_hours"]
    grid = tuple(map(Q, plan["decay_grid"]))
    require(grid[0] == 0 and grid[-1] == 1 and sorted(set(grid)) == list(grid), "ordered closed blend grid")
    rooms = {}
    counts = Counter()
    for name, room in edges.items():
        periods, dispositions, tape = windows(stamps, room, protocol["horizons_hours"], dates)
        saved = study["rooms"][name]
        require(dispositions == saved["window_dispositions"] and tape == saved["window_tape_sha256"],
                "reproduce every earlier window disposition")
        past = profiles(room, stamps, plan["history_days"])
        training = periods[calibration, "train"]
        require(len(training) == saved["horizons"][str(calibration)]["training_windows"] and training,
                "same complete training window origins")
        selected = fit_decay(training, past, grid, calibration)
        audit_decay(training, past, grid, selected, calibration)
        rho = tuple(selected[key]["rho"] for key in CHANNELS)
        card = parent.convert(cards["rooms"][name]["fits"]["both"])
        outputs = {}
        for h in horizons:
            prior = saved["horizons"][str(h)]
            direct = parent.convert(prior["direct_fits"]["hvac"])
            matching = periods[h, "test"]
            require(matching, "nonempty test windows")
            outputs[str(h)] = evaluate_horizon(matching, past, rho, card, direct, prior, parent, plan, h)
            counts["test_windows"] += len(matching)
            counts["closed_form_endpoint_checks"] += 6 * len(matching)
            counts["trailing_profile_slots"] += outputs[str(h)]["history"]["trailing_profile_slots"]
            counts["origin_fallback_slots"] += outputs[str(h)]["history"]["origin_fallback_slots"]
        rooms[name] = {"fit": selected, "calibration_windows": len(training),
                       "horizons": outputs, "source_window_tape_sha256": tape}
        counts["training_windows"] += len(training)
        counts["independently_decoded_room_edges"] += len(room)
        counts["independently_checked_driver_grid_losses"] += len(CHANNELS) * len(grid)
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin,
            "source_study_sha256": digest(PARENT / "results/study.json"), "source_version": study["version"],
            "counts": dict(counts), "rooms": rooms}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("capture", "replay"))
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args()
    pin = args.freeze_sha256
    plan = load(HERE / "protocol.json")
    freeze = load(HERE / "freeze.json")
    require(pin == digest(HERE / "freeze.json") and freeze["version"] == plan["version"]
            and freeze["before_first_calculation"], "externally pinned forecast experiment")
    for name, sha in freeze["files_sha256"].items():
        require(digest(HERE / name) == sha, f"unchanged frozen file {name}")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()
        with (out / "first-attempt.json").open("xb") as stream:
            stream.write(encoded({"exclusive": True, "freeze_sha256": pin}))
    data = calculate(plan, pin)
    payload = encoded(data)
    result = out / "study.json"
    if args.action == "capture":
        with result.open("xb") as stream:
            stream.write(payload)
    else:
        require(result.read_bytes() == payload, "byte-identical forcing study")
    print(json.dumps({"status": "PASS", "counts": data["counts"], "freeze_sha256": pin,
                      "scientific_sha256": digest(result)}))


if __name__ == "__main__":
    main()
