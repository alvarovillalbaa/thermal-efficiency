"""Freeze, select and evaluate a one-read-per-block radiant trigger."""

import argparse
from datetime import datetime
from fractions import Fraction as Q
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
import sys

from trigger import HOUR, MICRO, action_digest, blocks, decision, deltas, errors, oracle, requests, stats, summarize

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
CADENCE = HERE.with_name("nist-room-radiant-cadence-v1")
RECEIPT = OWNER / "docs/results/2026/11-26/nist-room-radiant-cadence-verification.json"
FILES = ("README.md", "protocol.json", "trigger.py", "run_trigger.py", "audit_trigger.py", "tests/test_trigger.py")
sys.path.insert(0, str(CADENCE))
import run_cadence as parent
from run_cadence import digest, encode, need, read
from cadence import reading
sys.path.pop(0)


def bind(plan):
    need(digest(RECEIPT) == plan["cadence_receipt_sha256"], "pinned cadence receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and receipt["source"]["dataset"] == plan["dataset"], "accepted measured archive")
    for name, pin in receipt["files_sha256"].items():
        need(digest(OWNER / name) == pin, f"unchanged cadence evidence {name}")
    older = read(CADENCE / "protocol.json")
    frozen_file = CADENCE / "freeze.json"
    parent.frozen(older, digest(frozen_file))
    bound = parent.bind(older)
    ref = read(CADENCE / "results/study.json")
    need(ref["freeze_sha256"] == digest(frozen_file) and plan["test_months"] == bound[0][0]["utc_months"] and plan["margins_K"] == [
        older["maximum_mae_penalty_K"], older["maximum_p95_penalty_K"]], "same cadence limits and parent method")
    return bound, ref


class RoomModel:
    def __init__(self, plan, bound):
        source, driver_record = bound
        _, (self.radiant, self.radiant_plan, _, retained), _ = source
        self.rooms, self.tapes, _, _, _ = parent.drivers.load_tapes(source)
        from memory import encode_weights, forecast
        self.forecast = forecast
        self.card = retained["models"]["radiant"]
        need(self.card["memory"] and not self.card["exchange"], "frozen independent rooms")
        self.coefficients = encode_weights(tuple(map(Q, self.card["coefficients"])))
        self.proxies = [encode_weights(tuple(map(Q, driver_record["coefficients"][r]["drivers_only"]))) for r in self.rooms]
        self.limits = self.radiant_plan["radiant_screen_degC"]
        self.bounds = tuple(c * MICRO for c in self.limits)
        self.offset = self.radiant_plan["origin_radiant_label_before_issue_hours"] * HOUR
        self.plan = plan

    def period(self, name):
        begin, end = tuple(map(datetime.fromisoformat, self.plan["periods"][name]))
        tape = self.tapes[name]
        table = self.radiant.table(self.radiant_plan, "year1" if name == "train" else name)
        eligible = [t for t in tape if begin <= t < end and t - HOUR in tape
                    and (t + HOUR < end if name == "train" else t.month in self.plan["test_months"])]
        need(eligible and eligible == sorted(eligible), "chronological complete training and test cohorts")

        @cache
        def proxy(issue):
            now, before = tape.get(issue), tape.get(issue - HOUR)
            if now is None or before is None:
                return None
            return tuple(parent.estimate(now.start[i], parent.features(now, before, i), w, self.bounds)[0]
                         for i, w in enumerate(self.proxies))

        @cache
        def measured(issue):
            return tuple(reading(table, issue, self.offset, self.limits, i)[0] for i in range(len(self.rooms)))

        @cache
        def predict(issue, sensors):
            row = tape[issue]._replace(history=sensors)
            return self.forecast(row, self.card, Q(1), 1, self.coefficients)

        def sample(issue):
            if issue not in tape:
                return None
            sensors = measured(issue)
            if None in sensors:
                return None
            return tuple(v - t for v, t in zip(sensors, tape[issue].start, strict=True))

        def risk(issue, last):
            values = proxy(issue)
            if values is None:
                return None
            if last is None or issue - last[0] > self.plan["cache_max_age_h"] * HOUR:
                return max(self.plan["threshold_mK"]) * 1000
            lo, hi = self.bounds
            carry = tuple(min(hi, max(lo, t + g)) for t, g in zip(tape[issue].start, last[1], strict=True))
            return max(abs(a - b) for a, b in zip(predict(issue, values), predict(issue, carry), strict=True))

        rows = {}
        for issue in eligible:
            values = proxy(issue)
            actual = tuple(d if s is None else s for d, s in zip(values, measured(issue), strict=True))
            target = tape[issue].target
            rows[issue] = tuple(tuple(a - b for a, b in zip(predict(issue, x), target, strict=True)) for x in (values, actual))
        return rows, {phase: list(blocks(begin, end, phase)) for phase in (0, 1)}, risk, sample


def stats_for(rows, selected, rooms):
    picked = set(selected)
    return {room: stats(errors(rows, picked, i)) for i, room in enumerate(rooms)}


def action_stats(rows, selected, rooms):
    return {"calendar_requests": len(selected), "requests_on_scored_issues": sum(t in rows for t in selected),
            "request_sha256": action_digest(selected), "rooms": stats_for(rows, selected, rooms)}


def calibration(plan, model, pin):
    rows, phases, risk, sample = model.period("train")
    hourly = stats_for(rows, rows, model.rooms)
    trials = []
    for threshold in plan["threshold_mK"]:
        by_phase = {str(p): action_stats(rows, list(requests(calendar, threshold * 1000, risk, sample)), model.rooms)
                    for p, calendar in phases.items()}
        penalties = {p: {r: deltas(air, hourly[r]) for r, air in card["rooms"].items()} for p, card in by_phase.items()}
        trials.append({"threshold_mK": threshold, "worst_penalties_K": summarize(penalties),
                       "sum_room_phase_mae_K": sum(m["MAE_K"] for card in by_phase.values() for m in card["rooms"].values()),
                       "phases": by_phase})
    chosen = decision(trials, list(map(Q, plan["margins_K"])))
    return {"freeze_sha256": pin, "pairs": len(rows), "issue_sha256": sha256(encode([t.isoformat() for t in rows])).hexdigest(),
            "hourly": hourly, "trials": trials, "threshold_mK": chosen["threshold_mK"]}


def evaluation(plan, model, parent_record, chosen, pin, calibration_pin):
    result, primary = {}, {}
    limits = dict(zip(("MAE_K", "p95_K"), map(Q, plan["margins_K"]), strict=True))
    for name in ("year1", "year2"):
        rows, calendars, risk, sample = model.period(name)
        earlier = parent_record["scores"][name]["1"]
        issue_hash = sha256(encode([t.isoformat() for t in rows])).hexdigest()
        need(earlier["pairs"] == len(rows) and earlier["issue_sha256"] == issue_hash, "same admitted test clock")
        hourly, drivers = (stats_for(rows, selected, model.rooms) for selected in (rows, ()))
        for room in model.rooms:
            previous = earlier["rooms"][room]["controls"]
            need(encode(hourly[room]) == encode(previous["hourly"]) and
                 encode(drivers[room]) == encode(previous["always_drivers"]), "exact frozen one-hour controls")
        phases, room_penalties = {}, {}
        for p, calendar in calendars.items():
            fixed_first, fixed_second = (action_stats(rows, [pair[i] for pair in calendar], model.rooms) for i in (0, 1))
            for room in model.rooms:
                for clock, card in ((p, fixed_first), (1 - p, fixed_second)):
                    previous = earlier["rooms"][room]["cadences"]["2"][str(clock)]
                    need(previous["scheduled_issues"] == card["requests_on_scored_issues"] and
                         encode(previous["drivers_between_polls"]["air"]) == encode(card["rooms"][room]),
                         "exact matched fixed-cadence metrics and issue count")
            selected = action_stats(rows, list(requests(calendar, chosen * 1000, risk, sample)), model.rooms)
            bounds = {room: oracle(rows, calendar, i) for i, room in enumerate(model.rooms)}
            phases[str(p)] = {"blocks": len(calendar), "first": fixed_first, "second": fixed_second,
                              "selected": selected, "hindsight": bounds}
            room_penalties[str(p)] = {room: deltas(card, hourly[room]) for room, card in selected["rooms"].items()}
        primary[name] = room_penalties
        result[name] = {"pairs": len(rows), "issue_sha256": issue_hash, "hourly": hourly,
                        "always_drivers": drivers, "phases": phases}
    worst = {tag: max(summarize(phases)[tag] for phases in primary.values()) for tag in limits}
    return {"study": plan["study"], "freeze_sha256": pin, "calibration_sha256": calibration_pin, "threshold_mK": chosen,
            "scores": result, "primary": {"criterion_met": all(worst[k] <= v for k, v in limits.items()),
                                           "worst_penalties_K": worst, "all_penalties_K": primary}}


def manifest(plan):
    return {"study": plan["study"], "before_first_trigger_selection": True,
            "files_sha256": {name: digest(HERE / name) for name in FILES}}


def frozen(plan, pin):
    path = HERE / "freeze.json"
    need(pin == digest(path) and read(path) == manifest(plan), "external pin and unchanged trigger method")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    bound, earlier = bind(plan)

    def save(path, value):
        body = encode(value)
        if args.action == "replay":
            need(path.read_bytes() == body, f"byte-identical {path.name}")
        else:
            with path.open("xb") as file:
                file.write(body)

    if args.action == "freeze":
        save(HERE / "freeze.json", manifest(plan))
        print(digest(HERE / "freeze.json"))
        return
    pin = args.freeze_sha256
    frozen(plan, pin)
    folder = HERE / "results"
    if args.action == "capture":
        folder.mkdir()
    save(folder / "first-attempt.json", {"freeze_sha256": pin, "exclusive": True})
    model = RoomModel(plan, bound)
    card = calibration(plan, model, pin)
    choice = folder / "calibration.json"
    save(choice, card)
    output = folder / "study.json"
    save(output, evaluation(plan, model, earlier, card["threshold_mK"], pin, digest(choice)))
    print(json.dumps({"status": "PASS", "study_sha256": digest(output)}))


if __name__ == "__main__":
    main()
