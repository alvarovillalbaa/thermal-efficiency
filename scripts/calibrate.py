"""Frozen pilot-only rule tuning and synthetic grouped surrogate calibration."""

from dataclasses import asdict
from datetime import datetime, timedelta, timezone
import itertools
import json
import math
from pathlib import Path

from thermal_efficiency.fixtures import plant, scenario
from thermal_efficiency.model import simulate
from thermal_efficiency.surrogate import evaluate_surrogate, fit_surrogate, two_node_step
from study import ROOT, encode, sha, source_hashes


def tune():
    protocol = json.loads((ROOT/"experiments/tuning-protocol.json").read_text())
    rows, choices = [], []
    for threshold, charge in itertools.product(protocol["thresholds_eur_kwh"], protocol["charge_kw"]):
        score = 0.
        for use, architecture in itertools.product(protocol["use_cases"], protocol["architectures"]):
            s = scenario(use)
            control = {"kind": "rule", "threshold_eur_kwh": threshold, "charge_kw": charge}
            result = simulate(plant(architecture), s, control)
            baseline = simulate(plant("reference"), s, "rule")
            score += result["metrics"]["cost_eur"]/baseline["metrics"]["cost_eur"] if result["status"] == "feasible" else 1e6
            rows.append({"use_case": use, "architecture": architecture, "controller": control,
                         "status": result["status"], "metrics": result["metrics"]})
        choices.append({"score": score, "threshold_eur_kwh": threshold, "charge_kw": charge})
    if len(rows) != protocol["scheduled_count"]:
        raise ValueError("tuning denominator")
    chosen = min(choices, key=lambda c: (c["score"], c["charge_kw"], c["threshold_eur_kwh"]))
    return {"protocol_sha256": sha(ROOT/"experiments/tuning-protocol.json"),
            "chosen": chosen, "choices": choices, "rows": rows, "scheduled_count": len(rows),
            "baseline_evaluations": len(rows), "provider_calls": 0, "purchased_spend_eur": 0}


def teacher_rows(protocol):
    training, heldout = [], []
    groups = protocol["calibration_groups"]+protocol["holdout_groups"]
    for group, outside in zip(groups, [-6., 8., 30., 36., -12., 40.]):
        start = datetime(2026, 3 if group.startswith("holdout") else 1, 1, tzinfo=timezone.utc)
        air = mass = 20.
        for i in range(192):
            dt = .25
            weather = outside+3*math.sin(2*math.pi*i/96)
            base_heat = .15*(20-outside)
            heat = base_heat+2*math.sin(i*.7)
            if group.startswith("holdout") and 60 <= i < 80:
                heat += 5 if outside < 20 else -5
            nxt, new_mass = two_node_step(air, mass, weather, heat, dt)
            r = {"group": group, "start_utc": (start+timedelta(hours=i*dt)).isoformat(),
                 "end_utc": (start+timedelta(hours=(i+1)*dt)).isoformat(),
                 "dt_h": dt, "temperature_c": air, "next_temperature_c": nxt,
                 "outdoor_c": weather, "net_heat_kw": heat, "mass_temperature_c": mass}
            (heldout if group.startswith("holdout") else training).append(r)
            air, mass = nxt, new_mass
    return training, heldout


def calibrate():
    protocol = json.loads((ROOT/"experiments/surrogate-protocol.json").read_text())
    training, holdout = teacher_rows(protocol)
    model = fit_surrogate(training, protocol)
    assessment = evaluate_surrogate(model, holdout)
    return {"protocol_sha256": sha(ROOT/"experiments/surrogate-protocol.json"), "model": model,
            "assessment": assessment, "calibration_rows": len(training), "holdout_rows": len(holdout),
            "calibration_data": training, "holdout_data": holdout,
            "use_in_main_control": False,
            "reason": "Main uses analytical physics, independent of surrogate acceptance; surrogate is separately evaluated."}


def run(replay=False):
    freeze = json.loads((ROOT/"experiments/calibration-freeze.json").read_text())
    for f, digest in freeze["files"].items():
        if sha(ROOT/f) != digest:
            raise ValueError("calibration source/protocol changed after freeze")
    result = {"tuning": tune(), "surrogate": calibrate()}
    p = ROOT/"results/calibration.json"
    if replay:
        if result != json.loads(p.read_text()):
            raise ValueError("calibration replay differs")
    else:
        if p.exists():
            raise ValueError("outcomes already exist")
        p.write_bytes(encode(result))
    print(json.dumps({"rule": result["tuning"]["chosen"], "surrogate": result["surrogate"]["assessment"]}))


if __name__ == "__main__":
    import sys
    run("--replay" in sys.argv)
