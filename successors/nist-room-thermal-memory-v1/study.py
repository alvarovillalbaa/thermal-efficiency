"""Freeze and replay the NIST passive thermal-memory comparison."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

from memory import HOUR, MICRO, admit, encode_weights, fit, forecast

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nist-room-coupling-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/nist-room-coupling-verification.json"
FROZEN = ("README.md", "protocol.json", "memory.py", "study.py", "audit.py", "tests/test_memory.py")
ARMS = {"base": (False, False), "exchange": (False, True), "memory": (True, False), "memory_exchange": (True, True)}


def require(condition, label):
    if not condition:
        raise ValueError(label)


def encode(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False) + "\n").encode()


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def bind(plan):
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned parent coupling receipt")
    receipt = load(RECEIPT)
    require(receipt["source"]["dataset"] == plan["dataset"], "same NIST archive")
    for path, pin in receipt["files_sha256"].items():
        require(digest(OWNER / path) == pin, f"unchanged coupling artifact {path}")
    for path, pin in load(PARENT / "freeze.json")["files_sha256"].items():
        require(digest(PARENT / path) == pin, f"unchanged coupling source {path}")
    spec = importlib.util.spec_from_file_location("room_coupling_parent", PARENT / "run.py")
    parent = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(PARENT))
    try:
        spec.loader.exec_module(parent)
    finally:
        sys.path.pop(0)
    protocol = load(PARENT / "protocol.json")
    transfer = parent.bind(protocol)
    solve = transfer.module("memory_linear_solver", transfer.HVAC / "regression.py").solve
    return parent, protocol, transfer, solve


def source(bound):
    parent, inherited, transfer, _ = bound
    rooms, periods = parent.observations(inherited, transfer)
    reference = load(PARENT / "results/study.json")
    for name, rows in periods.items():
        before = reference["rosters"][name]
        tape = sha256(encode([r.issue.isoformat() for r in rows])).hexdigest()
        require(len(rows) == before["pairs"] and tape == before["issue_sha256"], "unchanged parent admitted input roster")
    return rooms, periods


def fitted(rows, use_memory, exchange, solve):
    return {"memory": use_memory, "exchange": exchange, **fit(rows, use_memory, exchange, solve)}


def selection(plan, raw, solve):
    scores = []
    for label in plan["retention_candidates"]:
        retention = Q(label)
        samples = list(admit(raw, retention, plan["history_hours"]))
        boundary = int(len(samples) * Q(plan["development_fraction"]))
        dev, validation = samples[:boundary-1], samples[boundary:]
        require(dev[-1].issue + HOUR < validation[0].issue, "inner fit excludes the boundary target")
        model = fitted(dev, True, False, solve)
        weights = encode_weights(model["coefficients"])
        error = sum(abs(a-b) for row in validation for a,b in zip(forecast(row, model, retention, 1, weights), row.target))
        scores.append({"retention": label, "calibration_pairs": len(dev), "validation_pairs": len(validation),
                       "pooled_MAE_K": Q(error, 2 * len(validation) * MICRO), "model": model})
    return min(scores, key=lambda a: a["pooled_MAE_K"])["retention"], scores


def matching(rows, lead, months):
    by_issue = {r.issue: r for r in rows}
    for row in rows:
        if row.issue.month not in months:
            continue
        chain = [by_issue.get(row.issue + j * HOUR) for j in range(lead)]
        if all(r is not None for r in chain):
            yield row, chain[-1].target


def metrics(errors):
    size = len(errors)
    magnitude = sorted(map(abs, errors))
    return {"MAE_K": Q(sum(magnitude), size * MICRO), "bias_K": Q(sum(errors), size * MICRO),
            "p95_K": Q(magnitude[(95 * size + 99)//100 - 1], MICRO)}


def score(rows, models, retention, lead, months, rooms):
    weights = {k: encode_weights(v["coefficients"]) for k,v in models.items()}
    errors, dates = {arm: [[], []] for arm in ("persistence", *models)}, []
    for row, target in matching(rows, lead, months):
        dates.append(row.issue.isoformat())
        simulated = {name: forecast(row, model, retention, lead, weights[name]) for name, model in models.items()}
        for name, pair in {**simulated, "persistence": row.start}.items():
            for j in range(2):
                errors[name][j].append(pair[j] - target[j])
    require(bool(dates), "nonempty matched evaluation")
    return {"pairs": len(dates), "issue_sha256": sha256(encode(dates)).hexdigest(),
            "rooms": {room: {arm: metrics(value[j]) for arm,value in errors.items()} for j,room in enumerate(rooms)}}


def analyze(plan, bound, pin):
    rooms, periods = source(bound)
    solve = bound[-1]
    selected, candidates = selection(plan, periods["train"], solve)
    retention = Q(selected)
    filtered = {name: list(admit(rows, retention, plan["history_hours"])) for name,rows in periods.items()}
    models = {name: fitted(filtered["train"], *params, solve) for name,params in ARMS.items()}
    results = {year: {str(lead): score(filtered[year], models, retention, lead, plan["utc_months"], rooms)
                      for lead in plan["evaluation_horizons_hours"]} for year in ("year1", "year2")}
    delta = {year: {room: by_arm["memory"]["MAE_K"] - by_arm["base"]["MAE_K"]
                    for room, by_arm in outcome["1"]["rooms"].items()} for year, outcome in results.items()}
    return {"study": plan["study"], "freeze_sha256": pin, "selected_retention": selected, "selection": candidates,
            "warm_rosters": {key: {"parent_pairs": len(periods[key]), "filtered_pairs": len(rows)} for key, rows in filtered.items()},
            "models": models, "scores": results, "primary": {"deltas_MAE_K": delta,
                    "criterion_met": all(d < 0 for values in delta.values() for d in values.values())}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    bound = bind(plan)
    freeze = HERE / "freeze.json"
    manifest = {"study": plan["study"], "before_first_memory_fit": True,
                "files_sha256": {name: digest(HERE / name) for name in FROZEN}}

    def retain(path, obj):
        content = encode(obj)
        if args.operation == "replay":
            require(path.read_bytes() == content, f"byte-identical replay {path.name}")
        else:
            with path.open("xb") as writer:
                writer.write(content)

    if args.operation == "freeze":
        retain(freeze, manifest)
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(pin == digest(freeze) and load(freeze) == manifest, "external pin and unchanged thermal memory protocol")
    out = HERE / "results"
    if args.operation == "capture":
        out.mkdir()
    retain(out / "first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    result = analyze(plan, bound, pin)
    retain(out / "study.json", result)
    print(json.dumps({"status": "PASS", "criterion_met": result["primary"]["criterion_met"],
                      "study_sha256": digest(out / "study.json")}))


if __name__ == "__main__":
    main()
