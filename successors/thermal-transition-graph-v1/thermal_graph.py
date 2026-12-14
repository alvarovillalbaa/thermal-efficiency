"""Finite original-plant transitions at fixed useful heating service; data only."""

import argparse
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import thermal_efficiency.model as original

VERSION = "en04-thermal-transition-graph/1.0.0"
HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
LOADED_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
ORIGINAL_FREEZE_SHA256 = "9aefaa2beb7c386c87c4b37ae63828c481b600e9bd2ed9822b74d34bbc81f0d2"
REFERENCE_SHA256 = "91ae8bc84386790c842a32428d6a1e8ee27ed3485b4bae2bf4645783b39920b0"
REFERENCE_PROTOCOL_SHA256 = "85281c1e36f9b42d22776be94ffae9abee9396781345ed53a3c2e3dfd05d2b7b"
STATES = tuple(range(7))
UNITS = {"power": "kW", "electrical_energy": "kWh", "thermal_energy": "kWh_th",
         "temperature": "degC", "flow": "kg/s", "time": "UTC"}
TOLERANCES = {"power_kw": 1e-8, "store_kwh": 1e-8, "temperature_c": 1e-8,
              "thermal_balance_kwh": 1e-8}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def source_binding():
    require(hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == LOADED_SHA256,
            "loaded thermal graph source changed")
    require(Path(original.__file__).resolve() == OWNER / "src/thermal_efficiency/model.py",
            "unsupported original thermal import")
    raw = (OWNER / "experiments/main-freeze.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == ORIGINAL_FREEZE_SHA256, "original thermal freeze changed")
    sources = json.loads(raw)["source_sha256"]
    for name, expected in sources.items():
        require(hashlib.sha256((OWNER / name).read_bytes()).hexdigest() == expected,
                "original frozen source changed: " + name)
    return {"original": sources, "original_freeze_sha256": ORIGINAL_FREEZE_SHA256,
            "implementation_sha256": LOADED_SHA256, "v1_exchange_file_sha256": REFERENCE_SHA256,
            "v1_protocol_sha256": REFERENCE_PROTOCOL_SHA256}


def reference_exchange():
    raw = (OWNER / "successors/thermal-response-exchange-v1/results/producer.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == REFERENCE_SHA256, "registered v1 input changed")
    value = json.loads(raw)
    require(value["artifact_id"] == digest({k: v for k, v in value.items() if k != "artifact_id"}),
            "v1 exchange identity differs")
    require(value["protocol_sha256"] == digest(value["protocol"]) == REFERENCE_PROTOCOL_SHA256,
            "registered v1 protocol differs")
    return value


def transition(plant, scenario, row, source_state, target_state, tolerances=TOLERANCES):
    """One attempted edge, retaining invalid derived actions without execution.

    Fixed target-reaching service removes temperature from the graph state.
    The raw computed store endpoint remains visible, including roundoff; no
    out-of-domain action or negative required production is repaired into an edge.
    """
    source_binding()
    return _transition(plant, scenario, row, source_state, target_state, tolerances)


def _transition(plant, scenario, row, source_state, target_state, tolerances):
    require(type(source_state) is int and source_state in STATES and
            type(target_state) is int and target_state in STATES, "integer states0..6 required")
    require(tolerances == TOLERANCES, "registered arithmetic tolerances required")
    require(scenario.use_case == "heating" and not plant.heat_recovery and
            scenario.initial_c == scenario.target_c == 20. and scenario.sensor_bias_c == 0 and
            scenario.map_factor == 1 and scenario.actuator_delay == 0,
            "fixed20C nominal heating-only model required")
    dt = original.duration(row)
    require(dt == 1., "one-hour thermal intervals required")
    heat, cool = original.loads(scenario, row, 20.)
    require(cool == 0, "heating-only useful service required")
    charge, discharge = original.store_action(plant, float(source_state), float(target_state), dt)
    production = heat + charge - discharge
    hp = min(max(production, 0.), plant.rated_kw)
    backup = max(0., production - plant.rated_kw)
    action = {"observation_id": row["start_utc"], "end_utc": row["end_utc"],
              "supply_c": scenario.supply_c, "heat_kw": hp, "cool_kw": 0., "backup_kw": backup,
              "charge_kw": charge, "discharge_kw": discharge,
              "flow_kg_s": (hp + backup) / (4.18 * (scenario.supply_c - scenario.return_c))}
    reasons = ["negative_production"] if production < 0 else []
    original_error = None
    try:
        original.validate_action(plant, scenario, row, action, float(source_state))
    except ValueError as exc:
        original_error = str(exc)
        reasons.append("original_action_invalid")
    compressor, cooling, recovered, ambient = original.conversion(plant, scenario, row, hp, 0.)
    require(cooling == recovered == 0, "unsupported recovery or cooling")
    useful = hp + backup + discharge - charge
    store_after = source_state * (1 - plant.loss_per_h * dt) + dt * (
        plant.charge_efficiency * charge - discharge / plant.discharge_efficiency)
    loss = source_state * plant.loss_per_h * dt + dt * (
        charge * (1 - plant.charge_efficiency) + discharge * (1 / plant.discharge_efficiency - 1))
    temperature = original.zone_step(20., row["outdoor_c"], row["internal_kw"], useful,
                                     scenario.capacitance_kwh_k, scenario.conductance_kw_k, dt)
    auxiliary = plant.control_kw + (plant.pump_kw + plant.fan_kw if hp + backup else 0.)
    thermal_residual = dt * (compressor + backup + ambient - useful) - (store_after - source_state + loss)
    zone_delta = scenario.capacitance_kwh_k * (temperature - 20.)
    if abs(useful - heat) > tolerances["power_kw"]:
        reasons.append("fixed_useful_service")
    if abs(temperature - 20.) > tolerances["temperature_c"]:
        reasons.append("fixed_temperature")
    if abs(store_after - target_state) > tolerances["store_kwh"]:
        reasons.append("target_store")
    if abs(thermal_residual) > tolerances["thermal_balance_kwh"]:
        reasons.append("thermal_balance")
    edge = {"source_state": source_state, "target_state": target_state,
            "source_store_kwh": float(source_state), "target_store_kwh": float(target_state),
            "action": action, "required_production_kw": production,
            "electrical_kw": compressor + backup + auxiliary,
            "compressor_electrical_kw": compressor, "backup_electrical_kw": backup,
            "auxiliary_kw": auxiliary, "ambient_heat_absorbed_kw": ambient,
            "useful_heating_kw": useful, "store_after_kwh": store_after, "loss_kwh": loss,
            "temperature_before_c": 20., "temperature_after_c": temperature,
            "thermal_balance_residual_kwh": thermal_residual, "zone_delta_kwh": zone_delta,
            "envelope_exchange_kwh": zone_delta - dt * (row["internal_kw"] + useful),
            "valid": not reasons, "rejections": reasons, "original_validation_error": original_error}
    edge["edge_id"] = digest(edge)
    return edge


def hour_record(plant, scenario, hour_index):
    source_binding()
    require(type(hour_index) is int and 0 <= hour_index < len(scenario.intervals), "registered hour index required")
    row = scenario.intervals[hour_index]
    return {"hour_index": hour_index, "start_utc": row["start_utc"], "end_utc": row["end_utc"],
            "forecast_issued_utc": row["forecast_issued_utc"], "outdoor_c": row["outdoor_c"],
            "internal_kw": row["internal_kw"], "cop": plant.heating.evaluate(row["outdoor_c"], scenario.supply_c),
            "required_useful_heat_kw": original.loads(scenario, row, 20.)[0],
            "price_eur_kwh": row["price_eur_kwh"],
            "edges": [_transition(plant, scenario, row, before, after, TOLERANCES)
                      for before in STATES for after in STATES]}


def produce():
    """Build the complete registered graph; first execution requires review/freeze."""
    binding = source_binding()
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    reference = reference_exchange()
    binding["v1_artifact_id"] = reference["artifact_id"]
    require(protocol["schema"] == VERSION and protocol["thermal_states_kwh"] == list(STATES) and
            protocol["tolerances"] == TOLERANCES, "unsupported graph protocol")
    require([c["scenario_id"] for c in reference["cases"]] == protocol["registered_scenarios"], "registered case order differs")
    cases = []
    for case in reference["cases"]:
        plant = original.ThermalPlant.from_record(case["plant"])
        scenario = original.ThermalScenario.from_record(case["scenario"])
        require(digest(asdict(plant)) == case["plant_configuration_sha256"] == protocol["plant_configuration_sha256"],
                "registered hardware differs")
        require(digest(case["scenario"]["intervals"]) == protocol["forcing_sha256"][case["scenario_id"]],
                "registered forcing differs")
        require(all(case[key] == protocol[key] for key in ("physical_asset_id", "control_owner", "control_variable")),
                "physical asset or control ownership differs")
        require(len(scenario.intervals) == protocol["hours"] == 48, "complete48hour forcing required")
        cases.append({key: deepcopy(case[key]) for key in ("scenario_id", "physical_asset_id", "control_owner",
                     "control_variable", "plant", "plant_configuration_sha256", "scenario")})
        cases[-1].update(forcing_sha256=digest(case["scenario"]["intervals"]),
                         hours=[hour_record(plant, scenario, hour) for hour in range(48)])
    attempted = sum(len(hour["edges"]) for case in cases for hour in case["hours"])
    require(attempted == protocol["scheduled_transitions"] == 7056, "all3x48x49 attempts required")
    value = {"schema": VERSION, "protocol": protocol, "protocol_sha256": digest(protocol), "source_binding": binding,
             "units": dict(UNITS), "path_requirements": deepcopy(protocol["path_requirements"]),
             "authorship": deepcopy(protocol["authorship"]),
             "scheduled_cases": 3, "scheduled_hours": 144, "scheduled_transitions": 7056,
             "attempted_transitions": attempted, "cases": cases,
             "evidence_class": "simulated", "empirical_validation": False, "control_authority": "none",
             "exploratory_reuse": "All three invented worlds and hardware reused unchanged from retained v1; zero new measured or independent confirmatory units"}
    value["artifact_id"] = digest(value)
    return value


def write_new(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(canonical(value) + b"\n")


def envelope(path, value):
    return {"schema_version": "0.1.0", "artifact_id": "EN-04:" + value["artifact_id"], "project_id": "EN-04",
            "artifact_type": "ThermalTransitionGraph", "producer_version": VERSION, "payload_path": path.name,
            "payload_sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "payload_schema": VERSION,
            "evidence_class": "simulated", "units": dict(UNITS),
            "provenance": {"source_refs": [value["protocol"]["protocol_id"], "retained-v1-thermal-response"],
                "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "producer_revision": LOADED_SHA256,
                "parent_artifact_ids": ["EN-04:" + value["source_binding"]["v1_artifact_id"]]},
            "limitations": ["Finite transitions under reused invented heating forcing; no measured equipment validation.",
                "Only complete valid-edge paths with matched stocks and full electrical supply can establish conditional modeled service."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    sidecar = args.out.with_name(args.out.name + ".artifact.json")
    require(not args.out.exists() and not sidecar.exists(), "refusing existing graph evidence")
    require((HERE / "freeze.json").is_file(), "review and freeze source before first registered graph")
    for name, expected in json.loads((HERE / "freeze.json").read_bytes())["files"].items():
        require(hashlib.sha256((HERE / name).read_bytes()).hexdigest() == expected, "frozen graph changed: " + name)
    value = produce()
    write_new(args.out, value)
    write_new(sidecar, envelope(args.out, value))
    print(json.dumps({"artifact_id": value["artifact_id"], "attempted_transitions": value["attempted_transitions"]}))


if __name__ == "__main__":
    main()
