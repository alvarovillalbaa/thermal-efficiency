"""Check exact optimality and held-out scores without invoking the fit."""

from collections import defaultdict
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path

from run import bind, observations


HERE = Path(__file__).resolve().parent


def check(condition, message):
    if not condition:
        raise ValueError(message)


def increment(row, values, ratio, index):
    own, neighbor = row.start[index], row.start[1 - index]
    outside, power, difference = row.drivers
    b, conductance, electric, duct = values[4 * index:4 * index + 4]
    response = b + conductance * (outside - own) + electric * power + duct * difference
    if ratio is not None:
        response += values[8] * (neighbor - own) / (ratio if index else 1)
    return response


def certificate(rows, label, card, values, ratio):
    derivatives = [Q(0)] * len(values)
    for row in rows:
        for index in (0, 1):
            origin = row.start[index]
            error = origin + increment(row, values, ratio, index) - row.target[index]
            temperature, power, duct = row.drivers
            feature_values = (1, temperature - origin, power, duct)
            for offset, feature in enumerate(feature_values):
                derivatives[4 * index + offset] += error * feature
            if ratio is not None:
                gradient = row.start[1 - index] - origin
                derivatives[8] += error * gradient / (ratio if index else 1)
    multipliers = {k: Q(v) for k, v in card["active_multipliers"].items()}
    check(all(v >= 0 for v in multipliers.values()), f"dual feasible {label}")
    if label == "signed_diagnostic":
        check(not multipliers, "diagnostic is unrestricted")
    else:
        coefficient = values[-1] if ratio is not None else Q(0)
        for i, room in enumerate(("living", "bedroom")):
            exterior = values[4 * i + 1]
            divisor = ratio if i and ratio is not None else Q(1)
            low = multipliers.pop(room + "_outdoor_nonnegative", Q(0))
            high = multipliers.pop(room + "_self_weight_nonnegative", Q(0))
            self_weight = 1 - exterior - coefficient / divisor
            check(exterior >= 0 and self_weight >= 0, f"passive room update {label}")
            check(low * exterior == high * self_weight == 0, f"complementarity {label}")
            derivatives[4 * i + 1] += high - low
            if ratio is not None:
                derivatives[8] += high / divisor
        if ratio is not None:
            exchange = multipliers.pop("exchange_nonnegative", Q(0))
            check(coefficient >= 0 and exchange * coefficient == 0, f"passive exchange {label}")
            derivatives[8] -= exchange
        check(not multipliers, f"registered constraint names {label}")
    check(not any(derivatives), f"exact least-squares stationarity {label}")


def parse_score(data):
    return {key: Q(val) if key.endswith("_K") else val for key, val in data.items()}


def main():
    plan = json.loads((HERE / "protocol.json").read_bytes())
    outcome = json.loads((HERE / "results/study.json").read_bytes())
    rooms, periods = observations(plan, bind(plan))
    check(list(rooms) == outcome["rooms"], "room labels")
    for phase, rows in periods.items():
        raw = json.dumps([r.issue.isoformat() for r in rows], separators=(",", ":")) + "\n"
        check(outcome["rosters"][phase] == {"pairs": len(rows),
                                          "issue_sha256": sha256(raw.encode()).hexdigest()}, "paired UTC roster")
    models = outcome["models"]
    expected = {"zero_exchange": None, "signed_diagnostic": Q(plan["primary_capacity_ratio"])}
    expected.update({f"passive_{Q(r)}": Q(r) for r in plan["capacity_ratios_bedroom_to_living"]})
    check(set(models) == set(expected), "registered model coverage")
    cards = {}
    for name, card in models.items():
        ratio = None if card["capacity_ratio"] is None else Q(card["capacity_ratio"])
        check(ratio == expected[name], "registered capacity ratio")
        values = tuple(map(Q, card["coefficients"]))
        check(len(values) == (8 if ratio is None else 9), "signed fit dimensions")
        certificate(periods["train"], name, card, values, ratio)
        cards[name] = ratio, values

    score_blocks = exchange_cancellations = 0
    threshold = Q(plan["temperature_separation_threshold_K"])
    primary_label = f"passive_{Q(plan['primary_capacity_ratio'])}"
    deltas = {}
    for year in ("year1", "year2"):
        deltas[year] = {}
        for name, (ratio, coefficients) in cards.items():
            if ratio is None or name == "signed_diagnostic":
                continue
            for row in periods[year]:
                change_living = coefficients[-1] * (row.start[1] - row.start[0])
                change_bedroom = coefficients[-1] * (row.start[0] - row.start[1]) / ratio
                check(change_living + ratio * change_bedroom == 0, "internal heat exchange balance")
                exchange_cancellations += 1
        for index, room in enumerate(rooms):
            grouped = defaultdict(list)
            for row in periods[year]:
                errors = {"persistence": row.start[index] - row.target[index]}
                for label, (ratio, coefficients) in cards.items():
                    errors[label] = errors["persistence"] + increment(row, coefficients, ratio, index)
                item = (row.issue.date(), errors)
                grouped["all"].append(item)
                if row.issue.month in plan["matched_utc_months"]:
                    grouped["common_months"].append(item)
                    difference = abs(row.start[0] - row.start[1])
                    grouped["common_months_separation_ge_1K" if difference >= threshold
                            else "common_months_separation_lt_1K"].append(item)
            registered = ("all", "common_months", "common_months_separation_ge_1K", "common_months_separation_lt_1K")
            check(set(outcome["scores"][year][room]) == set(registered), "registered score groups")
            for group in registered:
                samples = grouped[group]
                recorded = outcome["scores"][year][room][group]
                check(recorded["count"] == len(samples), "forecast count")
                check(set(recorded["arms"]) == ({"persistence", *cards} if samples else set()), "forecast arms")
                if not samples:
                    continue
                for label, arm in recorded["arms"].items():
                    ordered = sorted(abs(errors[label]) for _, errors in samples)
                    days = defaultdict(Q)
                    for date, errors in samples:
                        days[date] += abs(errors[label]) - abs(errors["zero_exchange"])
                    n = len(ordered)
                    expected_score = {
                        "MAE_K": sum(ordered) / n, "bias_K": sum(e[label] for _, e in samples) / n,
                        "maximum_K": ordered[-1], "p95_K": ordered[(95 * n + 99) // 100 - 1],
                        "paired_days_vs_zero": {"utc_days": len(days), "wins": sum(d < 0 for d in days.values()),
                                               "losses": sum(d > 0 for d in days.values()),
                                               "ties": sum(d == 0 for d in days.values())},
                    }
                    check(parse_score(arm) == expected_score, f"independent forecast scores {year} {room} {group} {label}")
                    score_blocks += 1
            errors = grouped["common_months"]
            deltas[year][room] = sum(abs(e[primary_label]) - abs(e["zero_exchange"]) for _, e in errors) / len(errors)
    positive = cards[primary_label][1][-1] > 0
    check(outcome["primary"] == {
        "criterion_met": positive and all(x < 0 for values in deltas.values() for x in values.values()),
        "paired_delta_MAE_K": {year: {room: str(mae) for room, mae in rooms.items()} for year, rooms in deltas.items()},
        "positive_exchange": positive,
    }, "primary conclusion")
    print(json.dumps({"status": "PASS", "fit_certificates": len(cards), "score_blocks": score_blocks,
                      "capacity_weighted_exchange_balances": exchange_cancellations}))


if __name__ == "__main__":
    main()
