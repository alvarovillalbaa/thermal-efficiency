"""Check causal cohorts, exact regression certificates and temperature errors."""

import argparse
from collections import Counter
from datetime import timedelta
from fractions import Fraction as Q
from hashlib import sha256
from itertools import groupby
import json
from math import lcm
import sys

from run_drivers import HERE, bind, delay, digest, encode, frozen, need, read

HOUR = timedelta(hours=1)
UNIT = 10**6


def axes(row, last, i):
    _, temperature, (outdoor, electric, delta_duct), _, bulk = row
    t = temperature[i]
    return [UNIT, outdoor - t, electric, delta_duct, t - last[1][i], bulk[i] - t]


def integer_card(record):
    exact = list(map(Q, record))
    scale = lcm(*(n.denominator for n in exact))
    return [int(x * scale) for x in exact], scale


def certificate(columns, beta, bound):
    weights, den = integer_card(beta)
    gradients = [0] * len(weights)
    for values, target in columns:
        residual = sum(x * b for x, b in zip(values, weights, strict=True)) - target * den
        for j, value in enumerate(values):
            gradients[j] += residual * value
    if bound:
        s = Q(beta[-1])
        need(0 <= s <= 1 and all(v == 0 for v in gradients[:-1]), "legal slope and free-coordinate stationarity")
        g = gradients[-1]
        need(g >= 0 if s == 0 else g <= 0 if s == 1 else g == 0, "exact constrained slope stationarity")
    else:
        need(not any(gradients), "exact unconstrained stationarity")
    return weights, den


def calibrations(train, old_tape, rooms, ages, saved):
    cards = []
    need(list(saved.keys()) == sorted(rooms), "same two calibration rooms")
    for i, room in enumerate(rooms):
        row = saved[room]
        y = [(axes(x, old_tape[x[0] - HOUR], i), current[i] - x[1][i]) for x, current, _, _ in train]
        pure = certificate(y, row["drivers_only"], False)
        with_age = {}
        need(set(row["drivers_and_stale"]) == set(map(str, ages)), "each registered age has a fitted model")
        for j, a in enumerate(ages):
            prev = [case[2][j] for case in train]
            sample = [([*x, reading[i] - past[1][i]], target) for (x, target), (past, reading) in zip(y, prev, strict=True)]
            with_age[a] = certificate(sample, row["drivers_and_stale"][str(a)], True)
        cards.append((pure, with_age))
    return cards


def metrics_for(cases, old_tape, fits, ages, horizon, rooms, typical, old, thermal, score, prediction, nearest, limits, checks):
    input_errors = [dict() for _ in rooms]
    air_errors = [dict() for _ in rooms]
    clipped = [Counter() for _ in rooms]
    days = []

    def predict_gap(card, x):
        weights, den = card
        return nearest(sum(a * b for a, b in zip(weights, x, strict=True)), den)

    def rounded(q):
        return nearest(q.numerator, q.denominator)

    for row, current, past, target in cases:
        time, air, weather, _, _ = row
        days.append(time.date())
        proxies = {"timely": list(current)}
        for i in range(len(rooms)):
            data = axes(row, old_tape[time - HOUR], i)
            no_radiance, mix = fits[i]
            gap = {"drivers_only": predict_gap(no_radiance, data), "mean_gap": typical[i]}
            for a, (past_row, past_reading) in zip(ages, past, strict=True):
                previous_gap = past_reading[i] - past_row[1][i]
                intercept, slope = old[a][i]
                gap[f"{a}:aged_gap"] = rounded(intercept + slope * previous_gap)
                gap[f"{a}:drivers_and_stale"] = predict_gap(mix[a], [*data, previous_gap])
            for k, g in gap.items():
                estimate = air[i] + g
                if k == "drivers_only" or k.endswith(":drivers_and_stale"):
                    trimmed = sorted((limits[0], estimate, limits[1]))[1]
                    clipped[i][k] += estimate != trimmed
                    estimate = trimmed
                proxies.setdefault(k, []).append(estimate)
                input_errors[i].setdefault(k, []).append(estimate - current[i])
                checks["input_errors"] += 1
        forecast = {name: prediction((time, air, weather, target, values), thermal, Q(1), horizon) for name, values in proxies.items()}
        forecast["persistence"] = air
        for name, endpoint in forecast.items():
            for j in range(len(rooms)):
                air_errors[j].setdefault(name, []).append(endpoint[j] - target[j])
                checks["air_errors"] += 1

    def sign_by_day(x, y):
        counts = {"better": 0, "tie": 0, "worse": 0}
        for _, day in groupby(zip(days, x, y, strict=True), key=lambda row: row[0]):
            diff = sum(abs(first) - abs(second) for _, first, second in day)
            counts["better" if diff < 0 else "worse" if diff > 0 else "tie"] += 1
        return counts

    result = {}
    for i, name in enumerate(rooms):
        errors = air_errors[i]
        result[name] = {"air": {tag: score(values) for tag, values in errors.items()},
                       "radiant_reconstruction": {tag: score(values) for tag, values in input_errors[i].items()},
                       "clipped": clipped[i], "daily_signs": {}}
        if horizon == 1:
            result[name]["daily_signs"] = {tag: sign_by_day(errors[a], errors[b]) for tag, a, b in (
                ("combined_vs_drivers", "1:drivers_and_stale", "drivers_only"),
                ("combined_vs_aged", "1:drivers_and_stale", "1:aged_gap"),
                ("drivers_vs_mean", "drivers_only", "mean_gap"))}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    frozen(plan, args.freeze_sha256)
    design, (_, radiant_plan, (memory, bound, _), reference), delayed = bind(plan)
    sys.path.insert(0, str(delay.HERE))
    from audit_delay import matched
    sys.path.pop(0)
    sys.path.insert(0, str(delay.PARENT))
    from audit_radiant import audit_join, decode, score
    sys.path.pop(0)
    sys.path.insert(0, str(delay.MEMORY))
    from audit import compile_model, interpolate, nearest, prediction
    sys.path.pop(0)

    output = HERE / "results"
    path = output / "study.json"
    data = read(path)
    need(read(output / "first-attempt.json") == {"exclusive": True, "freeze_sha256": args.freeze_sha256} and
         (data["study"], data["freeze_sha256"]) == (plan["study"], args.freeze_sha256), "same frozen study and first attempt")
    rooms, source = memory.source(bound)
    retention = Q(radiant_plan["air_proxy_retention"])
    warmed = {name: list(interpolate(rows, retention, radiant_plan["history_hours"])) for name, rows in source.items()}
    tables = {name: decode(radiant_plan, name) for name in ("year1", "year2")}
    available = {}
    for name, rows in warmed.items():
        available[name], screening = audit_join(rows, tables["year2" if name == "year2" else "year1"], radiant_plan, nearest)
        need(screening == reference["origin_sensor_dispositions"][name], "same independent radiation screening")
    hourly = {name: {row[0]: row for row in rows} for name, rows in warmed.items()}
    ages = design["extra_delay_hours"]
    train = list(matched(warmed["train"], available["train"], ages, 1, None))

    def cohort(cases):
        return {"pairs": len(cases), "issue_sha256": sha256(encode([c[0][0].isoformat() for c in cases])).hexdigest()}

    need(cohort(train) == data["training"] == delayed["training"], "identical fitting time roster")
    fitted = calibrations(train, hourly["train"], rooms, ages, data["coefficients"])
    card = compile_model(reference["models"]["radiant"], (True, False))
    old = {a: [tuple(Q(r[k]) for k in ("intercept_micro", "slope")) for r in delayed["calibration"][str(a)]] for a in ages}
    typical = [Q(r["mean_gap_micro"]) for r in delayed["calibration"][str(ages[0])]]
    typical = [nearest(q.numerator, q.denominator) for q in typical]
    limits = [n * UNIT for n in radiant_plan["radiant_screen_degC"]]
    counters = {"input_errors": 0, "air_errors": 0}
    delta = {}
    for year in ("year1", "year2"):
        delta[year] = {}
        for lead in design["horizons_hours"]:
            saved = data["scores"][year][str(lead)]
            cases = list(matched(warmed[year], available[year], ages, lead, design["utc_months"]))
            need(all(saved[k] == delayed["scores"][year][str(lead)][k] == v for k, v in cohort(cases).items()), "same evaluation dates")
            independent = metrics_for(cases, hourly[year], fitted, ages, lead, rooms, typical, old, card, score,
                                      prediction, nearest, limits, counters)
            need(json.loads(encode(independent)) == saved["rooms"], "all forecasts, sensor estimates and day signs independently reproduced")
            if lead == 1:
                for room, results in independent.items():
                    m = results["air"]
                    mae = lambda tag: m[tag]["MAE_K"]
                    delta[year][room] = {"combined_minus_drivers_K": mae("1:drivers_and_stale") - mae("drivers_only"),
                                         "combined_minus_aged_K": mae("1:drivers_and_stale") - mae("1:aged_gap"),
                                         "drivers_minus_mean_K": mae("drivers_only") - mae("mean_gap")}
    improved = all(max(m["combined_minus_drivers_K"], m["combined_minus_aged_K"]) < 0 for rows in delta.values() for m in rows.values())
    need(data["primary"] == json.loads(encode({"criterion_met": improved, "room_deltas": delta})), "same registered test criterion")
    print(json.dumps({"status": "PASS", "study_sha256": digest(path), "certificates": len(rooms) * (1 + len(ages)), **counters}))


if __name__ == "__main__":
    main()
