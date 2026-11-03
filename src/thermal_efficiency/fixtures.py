"""Transparent invented forcing and equipment; not benchmark observations."""

from dataclasses import asdict
from datetime import datetime, timedelta, timezone
import math

from .model import ThermalPlant, ThermalScenario


def scenario(use_case="heating", regime=0, world=0, fault="nominal", hours=24):
    if use_case not in ("heating", "cooling", "process") or regime not in (0, 1, 2):
        raise ValueError("unknown fixture")
    start = datetime(2026, 1+regime, 1+world, tzinfo=timezone.utc)
    stamp = lambda d: d.isoformat().replace("+00:00", "Z")
    rows = []
    # Joint parameter corners: colder/hotter forcing coincides with higher loss.
    severity = (world-1)*.8
    for i in range(hours):
        outdoor = (5-regime*3-severity if use_case != "cooling" else 29+regime*3+severity)+3*math.sin(2*math.pi*(i-8)/24)
        heat = (8+regime+world*.4)*(1.4 if 9 <= i < 15 else .7) if use_case == "process" else 0.
        if fault == "demand_spike" and i in (12, 13):
            heat += 22 if use_case == "process" else 0.
            outdoor += -18 if use_case == "heating" else 18 if use_case == "cooling" else 0.
        rows.append({"start_utc": stamp(start+timedelta(hours=i)),
                     "end_utc": stamp(start+timedelta(hours=i+1)),
                     "forecast_issued_utc": stamp(start), "outdoor_c": outdoor,
                     "forecast_outdoor_c": outdoor if fault != "forecast_error" else outdoor+4,
                     "internal_kw": .5+(.5 if 8 <= i < 18 else 0),
                     "heat_kw": heat, "cool_kw": 3. if use_case == "process" and 8 <= i < 18 else 0.,
                     "price_eur_kwh": .12 if i < 7 else .36 if 16 <= i < 22 else .22,
                     "emissions_kg_kwh": .25 if i < 7 else .10,
                     "occupied": True})
    target = 24. if use_case == "cooling" else 20.
    return ThermalScenario(scenario_id=f"{use_case}-r{regime}-w{world}-{fault}", use_case=use_case,
                           intervals=tuple(rows), supply_c=7. if use_case == "cooling" else 60. if use_case == "process" else 35.,
                           return_c=12. if use_case == "cooling" else 45. if use_case == "process" else 30.,
                           initial_c=target, target_c=target, lower_c=target-.5, upper_c=target+.5,
                           conductance_kw_k=.2*(1+(world-1)*.1),
                           capacitance_kwh_k=5*(1+(world-1)*.1),
                           sensor_bias_c=1. if fault == "sensor_bias" else 0.,
                           map_factor=.8 if fault == "map_error" else 1.,
                           actuator_delay=1 if fault == "actuator_delay" else 0)


def plant(architecture="reference"):
    if architecture not in ("reference", "recovery", "storage", "recovery-storage"):
        raise ValueError("unknown architecture")
    return ThermalPlant(plant_id=architecture, heat_recovery="recovery" in architecture,
                        storage_kwh=6. if "storage" in architecture else 0.)


def demo_inputs():
    return {"plant": asdict(plant("recovery-storage")), "scenario": asdict(scenario("process"))}
