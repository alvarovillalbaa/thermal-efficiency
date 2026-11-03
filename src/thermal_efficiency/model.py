"""Interval-average thermal accounting, a one-zone RC model and a process loop."""

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import math
import time


class PlanningInfeasible(ValueError):
    """No predictive path satisfies the declared forecast and terminal state."""


def finite(value, name, minimum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be finite")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} below {minimum}")
    return value


def utc(value):
    d = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if d.tzinfo is None or d.utcoffset().total_seconds() != 0:
        raise ValueError("timestamps must have an explicit UTC offset")
    return d.astimezone(timezone.utc)


@dataclass(frozen=True)
class EquipmentMap:
    source_c: tuple = (-10., 10., 30., 65.)
    supply_c: tuple = (7., 35., 60.)
    cop: tuple = ((2.8, 2.4, 1.8), (4.0, 3.4, 2.4),
                  (4.8, 4.2, 3.0), (5.0, 4.5, 3.3))
    map_id: str = "invented-heating-v1"

    def __post_init__(self):
        for axis in (self.source_c, self.supply_c):
            if len(axis) < 2 or any(not math.isfinite(x) for x in axis):
                raise ValueError("map needs finite axes")
            if any(b <= a for a, b in zip(axis, axis[1:])):
                raise ValueError("map axes must increase")
        if len(self.cop) != len(self.source_c) or any(len(row) != len(self.supply_c) for row in self.cop):
            raise ValueError("map dimensions")
        for row in self.cop:
            for x in row:
                finite(x, "COP", 1.01)

    def evaluate(self, source_c, supply_c):
        """Bilinear interpolation only; out-of-domain inputs are rejected."""
        finite(source_c, "source_c")
        finite(supply_c, "supply_c")
        if not self.source_c[0] <= source_c <= self.source_c[-1] or not self.supply_c[0] <= supply_c <= self.supply_c[-1]:
            raise ValueError("equipment map extrapolation rejected")
        def bracket(axis, x):
            i = min(next((i for i in range(len(axis)-1) if x <= axis[i+1]), len(axis)-2), len(axis)-2)
            return i, (x-axis[i])/(axis[i+1]-axis[i])
        i, a = bracket(self.source_c, source_c)
        j, b = bracket(self.supply_c, supply_c)
        return ((1-a)*((1-b)*self.cop[i][j]+b*self.cop[i][j+1])
                + a*((1-b)*self.cop[i+1][j]+b*self.cop[i+1][j+1]))


def cooling_map():
    # Independent invented cooling map; high condenser temperature reduces COP.
    return EquipmentMap(cop=((5.0, 5.0, 5.0), (4.5, 4.5, 4.5),
                             (3.3, 3.3, 3.3), (1.7, 1.7, 1.7)), map_id="invented-cooling-v1")


@dataclass(frozen=True)
class ThermalPlant:
    plant_id: str = "reference"
    rated_kw: float = 16.
    backup_kw: float = 6.
    pump_kw: float = .12
    fan_kw: float = .08
    control_kw: float = .02
    flow_max_kg_s: float = 2.
    storage_kwh: float = 0.
    storage_power_kw: float = 6.
    loss_per_h: float = .01
    charge_efficiency: float = .95
    discharge_efficiency: float = .95
    heat_recovery: bool = False
    heating: EquipmentMap = field(default_factory=EquipmentMap)
    cooling: EquipmentMap = field(default_factory=cooling_map)
    schema_version: str = "0.1.0"
    units: dict = field(default_factory=lambda: {"power": "kW", "energy": "kWh", "temperature": "degC", "flow": "kg/s"})

    def __post_init__(self):
        if self.schema_version != "0.1.0" or self.units != {"power": "kW", "energy": "kWh", "temperature": "degC", "flow": "kg/s"}:
            raise ValueError("plant version/units")
        for name in ("rated_kw", "backup_kw", "pump_kw", "fan_kw", "control_kw",
                     "storage_kwh", "storage_power_kw", "loss_per_h"):
            finite(getattr(self, name), name, 0)
        finite(self.flow_max_kg_s, "flow_max_kg_s", .001)
        for name in ("charge_efficiency", "discharge_efficiency"):
            if not 0 < finite(getattr(self, name), name) <= 1:
                raise ValueError("invalid storage efficiency")
        if not isinstance(self.heat_recovery, bool):
            raise ValueError("heat_recovery must be boolean")

    @classmethod
    def from_record(cls, data):
        data = dict(data)
        for name in ("heating", "cooling"):
            if name in data:
                data[name] = EquipmentMap(**data[name])
        return cls(**data)


@dataclass(frozen=True)
class ThermalScenario:
    scenario_id: str
    use_case: str
    intervals: tuple
    supply_c: float
    return_c: float
    initial_c: float = 20.
    target_c: float = 20.
    lower_c: float = 19.5
    upper_c: float = 20.5
    capacitance_kwh_k: float = 5.
    conductance_kw_k: float = .2
    initial_store_kwh: float = 0.
    terminal_store_kwh: float = 0.
    sensor_bias_c: float = 0.
    map_factor: float = 1.
    actuator_delay: int = 0
    source_ids: tuple = ("invented-scenarios-v1",)
    schema_version: str = "0.1.0"
    source_timezone: str = "UTC"
    units: dict = field(default_factory=lambda: {"power": "kW", "energy": "kWh", "temperature": "degC", "time": "UTC"})

    def __post_init__(self):
        if self.units != {"power": "kW", "energy": "kWh", "temperature": "degC", "time": "UTC"}:
            raise ValueError("scenario units")
        if self.schema_version != "0.1.0" or self.use_case not in ("heating", "cooling", "process"):
            raise ValueError("unknown version or use case")
        if not self.intervals or self.source_timezone != "UTC" or not self.source_ids:
            raise ValueError("missing intervals, UTC policy or source IDs")
        for name in ("supply_c", "return_c", "initial_c", "target_c", "lower_c", "upper_c", "sensor_bias_c"):
            finite(getattr(self, name), name)
        for name in ("capacitance_kwh_k", "conductance_kw_k", "map_factor"):
            finite(getattr(self, name), name, 1e-9)
        for name in ("initial_store_kwh", "terminal_store_kwh"):
            finite(getattr(self, name), name, 0)
        if not self.lower_c <= self.target_c <= self.upper_c:
            raise ValueError("target outside service band")
        if self.use_case == "process" and not 30 <= self.supply_c <= 100:
            raise ValueError("process outside registered low-temperature boundary")
        if (self.supply_c-self.return_c)*(1 if self.use_case != "cooling" else -1) <= 0:
            raise ValueError("supply/return sign")
        if self.actuator_delay not in (0, 1):
            raise ValueError("only zero/one-interval delay represented")
        previous = None
        for row in self.intervals:
            start, end = utc(row["start_utc"]), utc(row["end_utc"])
            if end <= start or (previous is not None and start != previous):
                raise ValueError("nonpositive, overlapping or missing intervals")
            previous = end
            if utc(row["forecast_issued_utc"]) > start:
                raise ValueError("future forecast vintage")
            for key in ("outdoor_c", "internal_kw", "forecast_outdoor_c"):
                finite(row[key], key)
            for key in ("heat_kw", "cool_kw", "price_eur_kwh", "emissions_kg_kwh"):
                finite(row[key], key, 0)
            if not isinstance(row["occupied"], bool):
                raise ValueError("occupancy must be boolean")

    @classmethod
    def from_record(cls, data):
        return cls(**data)


def duration(row):
    return (utc(row["end_utc"])-utc(row["start_utc"])).total_seconds()/3600


def zone_step(t, outdoor, internal, signed_heat, c, h, dt):
    decay = math.exp(-h*dt/c)
    equilibrium = outdoor+(internal+signed_heat)/h
    return equilibrium+(t-equilibrium)*decay


def loads(scenario, row, t, forecast=False):
    if scenario.use_case == "process":
        return row["heat_kw"], row["cool_kw"]
    outdoor = row["forecast_outdoor_c"] if forecast else row["outdoor_c"]
    free = zone_step(t, outdoor, row["internal_kw"], 0,
                     scenario.capacitance_kwh_k, scenario.conductance_kw_k, duration(row))
    gain = -math.expm1(-scenario.conductance_kw_k*duration(row)/scenario.capacitance_kwh_k)/scenario.conductance_kw_k
    q = (scenario.target_c-free)/gain
    return (max(0., q), 0.) if scenario.use_case == "heating" else (0., max(0., -q))


def validate_action(plant, scenario, row, action, store):
    """Reject malformed/domain-invalid proposals before any state transition."""
    if action["observation_id"] != row["start_utc"] or action["end_utc"] != row["end_utc"]:
        raise ValueError("stale action")
    for key in ("heat_kw", "cool_kw", "backup_kw", "charge_kw", "discharge_kw", "flow_kg_s"):
        finite(action[key], key, 0)
    if action["heat_kw"] > plant.rated_kw+1e-9 or action["cool_kw"] > plant.rated_kw+1e-9:
        raise ValueError("compressor capacity")
    if action["backup_kw"] > plant.backup_kw+1e-9:
        raise ValueError("backup capacity")
    if action["charge_kw"] and action["discharge_kw"]:
        raise ValueError("simultaneous storage charge/discharge")
    if max(action["charge_kw"], action["discharge_kw"]) > plant.storage_power_kw+1e-9:
        raise ValueError("storage power")
    if action["flow_kg_s"] > plant.flow_max_kg_s+1e-9:
        raise ValueError("flow outside equipment domain")
    if action["supply_c"] != scenario.supply_c:
        raise ValueError("unregistered supply setpoint")
    if action["heat_kw"]:
        plant.heating.evaluate(row["outdoor_c"], scenario.supply_c)
    if action["cool_kw"]:
        plant.cooling.evaluate(scenario.supply_c if plant.heat_recovery and action["heat_kw"] else row["outdoor_c"], 7.)
    dt = duration(row)
    if dt*plant.loss_per_h >= 1:
        raise ValueError("storage step outside loss model domain")
    end = store*(1-plant.loss_per_h*dt)+dt*(plant.charge_efficiency*action["charge_kw"]-action["discharge_kw"]/plant.discharge_efficiency)
    if not -1e-8 <= end <= plant.storage_kwh+1e-8:
        raise ValueError("storage state outside bounds")
    hot_delta = abs(scenario.supply_c-scenario.return_c)
    cool_delta = hot_delta if scenario.use_case == "cooling" else 5.
    expected_flow = (action["heat_kw"]+action["backup_kw"])/(4.18*hot_delta)+action["cool_kw"]/(4.18*cool_delta)
    if abs(action["flow_kg_s"]-expected_flow) > 1e-8:
        raise ValueError("flow/heat inconsistency")


def conversion(plant, scenario, row, heat, cool, factor=1.):
    """Two heat-pump circuits; recovered condenser heat displaces heating."""
    cool_cop = plant.cooling.evaluate(scenario.supply_c if plant.heat_recovery and heat and cool else row["outdoor_c"], 7.)*factor if cool else 1.
    pc = cool/cool_cop
    recovered = min(heat, cool+pc) if plant.heat_recovery else 0.
    heat_cop = plant.heating.evaluate(row["outdoor_c"], scenario.supply_c)*factor if heat > recovered else 1.
    ph = (heat-recovered)/heat_cop
    # Signed net environmental heat absorbed; rejected heat is negative.
    source = heat-recovered-ph-(cool+pc-recovered)
    return ph, pc, recovered, source


def store_action(plant, store, next_store, dt):
    delta = next_store-store*(1-plant.loss_per_h*dt)
    return (max(0., delta)/(plant.charge_efficiency*dt),
            max(0., -delta)*plant.discharge_efficiency/dt)


def storage_plan(plant, scenario, controller):
    """Predictive DP on a declared 1 kWh grid, or a fixed tariff rule."""
    options = controller if isinstance(controller, dict) else {"kind": controller}
    controller = options["kind"]
    threshold = finite(options.get("threshold_eur_kwh", .18), "rule threshold", 0)
    charge_limit = finite(options.get("charge_kw", 2.), "rule charge", 0)
    if controller not in ("rule", "predictive"):
        raise ValueError("unknown controller")
    if max(scenario.initial_store_kwh, scenario.terminal_store_kwh) > plant.storage_kwh:
        raise ValueError("initial/terminal store outside capacity")
    if not plant.storage_kwh:
        return [0.] * len(scenario.intervals)
    states = sorted(set([0., plant.storage_kwh, scenario.initial_store_kwh,
                         scenario.terminal_store_kwh]+[float(i) for i in range(1, math.ceil(plant.storage_kwh))]))
    if controller == "rule":
        plan, store = [], scenario.initial_store_kwh
        for i, row in enumerate(scenario.intervals):
            dt = duration(row)
            heat, cool = loads(scenario, row, scenario.target_c, True)
            demand = cool if scenario.use_case == "cooling" else heat
            # Reserve the last six hours for recovery; no terminal free-energy credit.
            if row["price_eur_kwh"] <= threshold and i < len(scenario.intervals)-6:
                target = min(plant.storage_kwh, store*(1-plant.loss_per_h*dt)+plant.charge_efficiency*min(charge_limit, plant.storage_power_kw)*dt)
            else:
                target = max(0., store*(1-plant.loss_per_h*dt)-min(demand, plant.storage_power_kw)*dt/plant.discharge_efficiency)
            plan.append(target)
            store = target
        return plan
    costs = {scenario.initial_store_kwh: (0., [])}
    for i, row in enumerate(scenario.intervals):
        choices = [scenario.terminal_store_kwh] if i == len(scenario.intervals)-1 else states
        heat, cool = loads(scenario, row, scenario.target_c, True)
        nxt = {}
        predicted = dict(row, outdoor_c=row["forecast_outdoor_c"])
        for old, (cost, path) in costs.items():
            for new in choices:
                charge, discharge = store_action(plant, old, new, duration(row))
                if max(charge, discharge) > plant.storage_power_kw+1e-9:
                    continue
                h, c = (heat, cool+charge-discharge) if scenario.use_case == "cooling" else (heat+charge-discharge, cool)
                if min(h, c) < -1e-9 or h > plant.rated_kw+plant.backup_kw or c > plant.rated_kw:
                    continue
                try:
                    ph, pc, _, _ = conversion(plant, scenario, predicted, min(h, plant.rated_kw), min(c, plant.rated_kw))
                except ValueError:
                    continue
                backup = max(0., h-plant.rated_kw)
                value = cost+duration(row)*row["price_eur_kwh"]*(ph+pc+backup+plant.control_kw+(plant.pump_kw+plant.fan_kw if h+c else 0))
                if new not in nxt or value < nxt[new][0]:
                    nxt[new] = (value, path+[new])
        costs = nxt
    if scenario.terminal_store_kwh not in costs:
        raise PlanningInfeasible("no predictive path; using deterministic rule fallback")
    return costs[scenario.terminal_store_kwh][1]


def simulate(plant, scenario, controller="rule"):
    """Simulate a complete horizon, retaining every failed-service interval."""
    if isinstance(plant, dict):
        plant = ThermalPlant.from_record(plant)
    if isinstance(scenario, dict):
        scenario = ThermalScenario.from_record(scenario)
    started = time.perf_counter()
    planning_fallback = None
    try:
        plan = storage_plan(plant, scenario, controller)
    except PlanningInfeasible as error:
        planning_fallback = str(error)
        plan = storage_plan(plant, scenario, "rule")
    t, store = scenario.initial_c, scenario.initial_store_kwh
    trace, previous_command = [], (0., 0.)
    for i, row in enumerate(scenario.intervals):
        dt = duration(row)
        wanted_h, wanted_c = loads(scenario, row, t+scenario.sensor_bias_c)
        actual_h, actual_c = loads(scenario, row, t)
        charge, discharge = store_action(plant, store, plan[i], dt)
        demand = wanted_c if scenario.use_case == "cooling" else wanted_h
        discharge = max(0., min(discharge, demand, store*(1-plant.loss_per_h*dt)*plant.discharge_efficiency/dt, plant.storage_power_kw))
        charge = min(charge, plant.storage_power_kw, max(0., plant.storage_kwh-store*(1-plant.loss_per_h*dt))/(plant.charge_efficiency*dt))
        h, c = (wanted_h, max(0., wanted_c+charge-discharge)) if scenario.use_case == "cooling" else (max(0., wanted_h+charge-discharge), wanted_c)
        command = min(h, plant.rated_kw), min(c, plant.rated_kw)
        executed = previous_command if scenario.actuator_delay else command
        previous_command = command
        h_hp, c_hp = executed
        # Flow is shared across the two explicitly represented service circuits.
        hot_delta = abs(scenario.supply_c-scenario.return_c)
        cool_delta = hot_delta if scenario.use_case == "cooling" else 5.
        needed_flow = h_hp/(4.18*hot_delta)+c_hp/(4.18*cool_delta)
        scale = min(1., plant.flow_max_kg_s/needed_flow) if needed_flow else 1.
        h_hp, c_hp = h_hp*scale, c_hp*scale
        backup = min(plant.backup_kw, max(0., h-h_hp))
        action = {"observation_id": row["start_utc"], "end_utc": row["end_utc"],
                  "supply_c": scenario.supply_c, "heat_kw": h_hp, "cool_kw": c_hp,
                  "backup_kw": backup, "charge_kw": charge, "discharge_kw": discharge,
                  "flow_kg_s": (h_hp+backup)/(4.18*hot_delta)+c_hp/(4.18*cool_delta)}
        fallback, rejection = False, None
        try:
            validate_action(plant, scenario, row, action, store)
        except ValueError as error:
            fallback, rejection = True, str(error)
            h_hp = c_hp = 0.
            charge = discharge = 0.
            backup = min(plant.backup_kw, wanted_h)
            action.update(heat_kw=0., cool_kw=0., backup_kw=backup, charge_kw=0., discharge_kw=0.,
                          flow_kg_s=backup/(4.18*hot_delta))
            validate_action(plant, scenario, row, action, store)
        ph, pc, recovered, source = conversion(plant, scenario, row, h_hp, c_hp, scenario.map_factor)
        # Storage cannot charge with undelivered heat/cooling. Curtail first.
        supply = c_hp if scenario.use_case == "cooling" else h_hp+backup
        charge = min(charge, max(0., supply-demand+discharge))
        action["charge_kw"] = charge
        before = store
        loss = store*plant.loss_per_h*dt
        store = store-loss+dt*(charge*plant.charge_efficiency-discharge/plant.discharge_efficiency)
        if abs(store) < 1e-10:
            store = 0.
        storage_loss = loss+dt*(charge*(1-plant.charge_efficiency)+discharge*(1/plant.discharge_efficiency-1))
        heating = h_hp+backup+(discharge-charge if scenario.use_case != "cooling" else 0.)
        cooling = c_hp+(discharge-charge if scenario.use_case == "cooling" else 0.)
        useful_h, useful_c = max(0., heating), max(0., cooling)
        old_t = t
        if scenario.use_case != "process":
            t = zone_step(t, row["outdoor_c"], row["internal_kw"], useful_h-useful_c,
                          scenario.capacitance_kwh_k, scenario.conductance_kw_k, dt)
        discomfort = max(0., scenario.lower_c-t, t-scenario.upper_c)*dt if row["occupied"] and scenario.use_case != "process" else 0.
        shortfall = max(0., actual_h-useful_h)*dt+max(0., actual_c-useful_c)*dt
        aux = plant.control_kw+(plant.pump_kw+plant.fan_kw if h_hp+c_hp+backup else 0.)
        electrical = ph+pc+backup+aux
        # Cooling stores contain a cooling potential, not positive sensible heat.
        store_sign = -1 if scenario.use_case == "cooling" else 1
        residual = dt*(ph+pc+backup+source+useful_c-useful_h)-store_sign*(store-before+storage_loss)
        # Exact RC-integrated environmental exchange from the analytical solution.
        zone_delta = scenario.capacitance_kwh_k*(t-old_t) if scenario.use_case != "process" else 0.
        envelope_exchange = zone_delta-dt*(row["internal_kw"]+useful_h-useful_c) if scenario.use_case != "process" else 0.
        trace.append({"start_utc": row["start_utc"], "end_utc": row["end_utc"], "dt_h": dt,
                      "action": action, "outdoor_c": row["outdoor_c"], "temperature_c": t,
                      "initial_temperature_c": old_t, "electrical_kw": electrical,
                      "compressor_heating_kw": ph, "compressor_cooling_kw": pc,
                      "backup_kw": backup, "auxiliary_kw": aux, "source_exchange_kw": source,
                      "useful_heating_kw": useful_h, "useful_cooling_kw": useful_c,
                      "required_heating_kw": actual_h, "required_cooling_kw": actual_c,
                      "recovered_heat_kw": recovered, "initial_store_kwh": before,
                      "store_kwh": store, "storage_loss_kwh": storage_loss,
                      "balance_residual_kwh": residual, "zone_delta_kwh": zone_delta,
                      "envelope_exchange_kwh": envelope_exchange, "internal_kw": row["internal_kw"],
                      "comfort_kh": discomfort, "shortfall_kwh": shortfall,
                      "fallback": fallback, "rejection": rejection,
                      "price_eur_kwh": row["price_eur_kwh"], "emissions_kg_kwh": row["emissions_kg_kwh"]})
    def energy(key):
        return sum(r[key]*r["dt_h"] for r in trace)
    e = energy("electrical_kw")
    comfort = sum(r["comfort_kh"] for r in trace)
    shortfall = sum(r["shortfall_kwh"] for r in trace)
    terminal_error = abs(store-scenario.terminal_store_kwh)
    requested = energy("required_heating_kw")+energy("required_cooling_kw")
    on = [r["compressor_heating_kw"]+r["compressor_cooling_kw"] > 1e-9 for r in trace]
    bad = [i for i, r in enumerate(trace) if r["shortfall_kwh"] > 1e-6 or r["comfort_kh"] > 1e-6]
    recovery = None if bad and bad[-1] == len(trace)-1 else (0. if not bad else sum(r["dt_h"] for r in trace[bad[0]:bad[-1]+2]))
    metrics = {"electrical_kwh": e, "heating_kwh": energy("useful_heating_kw"),
               "cooling_kwh": energy("useful_cooling_kw"), "required_service_kwh": requested,
               "recovered_kwh": energy("recovered_heat_kw"), "backup_kwh": energy("backup_kw"),
               "auxiliary_kwh": energy("auxiliary_kw"), "peak_electrical_kw": max(r["electrical_kw"] for r in trace),
               "cost_eur": sum(r["electrical_kw"]*r["price_eur_kwh"]*r["dt_h"] for r in trace),
               "emissions_kg": sum(r["electrical_kw"]*r["emissions_kg_kwh"]*r["dt_h"] for r in trace),
               "comfort_kh": comfort, "shortfall_kwh": shortfall,
               "undelivered_service_fraction": shortfall/requested if requested else 0.,
               "terminal_store_error_kwh": terminal_error,
               "seasonal_heating_cop": energy("useful_heating_kw")/e if e else None,
               "seasonal_cooling_cop": energy("useful_cooling_kw")/e if e else None,
               "compressor_starts": sum(a and not b for a, b in zip(on, [False]+on[:-1])),
               "recovery_h": recovery, "fallback_intervals": sum(r["fallback"] for r in trace),
               "planning_fallback": planning_fallback is not None,
               "maximum_normalized_balance_residual": max(abs(r["balance_residual_kwh"])/max(1., r["electrical_kw"]*r["dt_h"], r["useful_heating_kw"]*r["dt_h"], r["useful_cooling_kw"]*r["dt_h"]) for r in trace)}
    return {"schema_version": "0.1.0", "record_type": "ThermalTrace", "plant_id": plant.plant_id,
            "scenario_id": scenario.scenario_id, "controller": controller,
            "evidence_class": "simulated", "planning_fallback": planning_fallback,
            "status": "feasible" if comfort < 1e-6 and shortfall < 1e-6 and terminal_error < 1e-6 else "infeasible",
            "metrics": metrics, "trace": trace, "computation_s": time.perf_counter()-started}
