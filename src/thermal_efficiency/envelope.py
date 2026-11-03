"""A feasibility witness plus executable intertemporal constraints, not a box."""

from dataclasses import asdict
import hashlib
import json

from .model import ThermalPlant, ThermalScenario, simulate, validate_action


def digest(record):
    return hashlib.sha256(json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def export_flexibility(state, horizon):
    """Export the full initial-conditioned model and a validated witness schedule.

    state has plant/scenario records; horizon is the exact number of intervals.
    Consumers must validate trajectories, not add independent power bounds.
    """
    plant = ThermalPlant.from_record(state["plant"])
    scenario = ThermalScenario.from_record(state["scenario"])
    if horizon != len(scenario.intervals):
        raise ValueError("horizon mismatch; terminal obligation may not be truncated")
    trace = simulate(plant, scenario, "predictive")
    return {"schema_version": "0.1.0", "record_type": "ThermalEnvelope",
            "asset_id": scenario.scenario_id, "control_owner": "thermal-efficiency",
            "initial_state": {"temperature_c": scenario.initial_c, "store_kwh": scenario.initial_store_kwh},
            "valid_from_utc": scenario.intervals[0]["start_utc"], "valid_to_utc": scenario.intervals[-1]["end_utc"],
            "model": state, "model_sha256": digest(state),
            "witness_actions": [r["action"] for r in trace["trace"]],
            "witness_status": trace["status"], "witness_electrical_kw": [r["electrical_kw"] for r in trace["trace"]],
            "constraints": ["equipment map and flow domain", "thermal service at every occupied interval",
                            "storage dynamics and losses", "terminal store equality", "no double scheduling"],
            "uncertainty": {"kind": "hypothetical-scenario-conditional", "probabilistic_guarantee": False},
            "limitations": ["Synthetic feasibility witness only; no certified operating envelope.",
                            "Conditions, sources and service may not be changed without revalidation."]}


def validate_trajectory(envelope, actions):
    """Independently validate the full storage/service trajectory for this model.

    Commands specify heat/cool production, bounded heat backup and storage.
    """
    from .model import conversion, duration, loads, zone_step
    if envelope["schema_version"] != "0.1.0" or digest(envelope["model"]) != envelope["model_sha256"]:
        raise ValueError("envelope model version/hash mismatch")
    p = ThermalPlant.from_record(envelope["model"]["plant"])
    s = ThermalScenario.from_record(envelope["model"]["scenario"])
    if s.sensor_bias_c or s.actuator_delay or s.map_factor != 1:
        raise ValueError("disturbed models are not exportable as nominal feasibility")
    if len(actions) != len(s.intervals):
        raise ValueError("incomplete trajectory")
    store, t = s.initial_store_kwh, s.initial_c
    powers = []
    for row, a in zip(s.intervals, actions):
        validate_action(p, s, row, a, store)
        dt = duration(row)
        heat, cool = loads(s, row, t)
        h, c = a["heat_kw"]+a["backup_kw"], a["cool_kw"]
        if s.use_case == "cooling":
            c += a["discharge_kw"]-a["charge_kw"]
        else:
            h += a["discharge_kw"]-a["charge_kw"]
        if h < heat-1e-6 or c < cool-1e-6:
            raise ValueError("service obligation violated")
        store = store*(1-p.loss_per_h*dt)+dt*(p.charge_efficiency*a["charge_kw"]-a["discharge_kw"]/p.discharge_efficiency)
        if s.use_case != "process":
            t = zone_step(t, row["outdoor_c"], row["internal_kw"], h-c, s.capacitance_kwh_k, s.conductance_kw_k, dt)
            if row["occupied"] and not s.lower_c-1e-6 <= t <= s.upper_c+1e-6:
                raise ValueError("comfort obligation violated")
        ph, pc, _, _ = conversion(p, s, row, a["heat_kw"], a["cool_kw"])
        powers.append(ph+pc+a["backup_kw"]+p.control_kw+(p.fan_kw+p.pump_kw if ph+pc+a["backup_kw"] else 0.))
    if abs(store-s.terminal_store_kwh) > 1e-6:
        raise ValueError("terminal energy/rebound obligation violated")
    return {"valid": True, "electrical_kw": powers, "terminal_store_kwh": store}
