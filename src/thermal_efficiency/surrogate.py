"""Grouped, chronological one-zone fitting and a two-node synthetic teacher."""

import math

from .model import finite, utc


def solve(matrix, vector):
    n = len(vector)
    a = [list(r)+[b] for r, b in zip(matrix, vector)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda i: abs(a[i][col]))
        if abs(a[pivot][col]) < 1e-12:
            raise ValueError("singular calibration design")
        a[col], a[pivot] = a[pivot], a[col]
        divisor = a[col][col]
        a[col] = [v/divisor for v in a[col]]
        for i in range(n):
            if i != col:
                v = a[i][col]
                a[i] = [x-v*y for x, y in zip(a[i], a[col])]
    return [r[-1] for r in a]


def fit_surrogate(calibration_data, protocol):
    """Fit dT = a*(Tout-T) + b*Q; no holdout rows are accepted."""
    groups = set(protocol["calibration_groups"])
    if groups & set(protocol["holdout_groups"]):
        raise ValueError("calibration/holdout group leakage")
    cutoff = utc(protocol["calibration_end_utc"])
    if not calibration_data:
        raise ValueError("empty calibration")
    xx, xy, yy, dx, dy = 0., 0., 0., 0., 0.
    for r in calibration_data:
        if r["group"] not in groups or utc(r["end_utc"]) > cutoff:
            raise ValueError("held-out group/time in calibration")
        for name in ("outdoor_c", "temperature_c", "next_temperature_c", "net_heat_kw", "dt_h"):
            finite(r[name], name)
        if r["dt_h"] <= 0:
            raise ValueError("nonpositive dt")
        x, y = r["outdoor_c"]-r["temperature_c"], r["net_heat_kw"]
        d = (r["next_temperature_c"]-r["temperature_c"])/r["dt_h"]
        xx += x*x
        xy += x*y
        yy += y*y
        dx += x*d
        dy += y*d
    a, b = solve([[xx, xy], [xy, yy]], [dx, dy])
    if a <= 0 or b <= 0:
        raise ValueError("nonphysical fitted RC parameters")
    return {"schema_version": "0.1.0", "record_type": "ThermalSurrogate",
            "model": "Euler-one-zone-RC", "conductance_kw_k": a/b, "capacitance_kwh_k": 1/b,
            "a_per_h": a, "b_k_kwh": b, "training_groups": sorted(groups),
            "training_end_utc": protocol["calibration_end_utc"],
            "domain": protocol["domain"], "source_ids": protocol["source_ids"],
            "thresholds": protocol["thresholds"], "evidence_class": "simulation",
            "limitations": ["Fit to an invented two-node teacher, not measured building data."]}


def predict(model, temperature, outdoor, heat, dt):
    d = model["domain"]
    if not d["outdoor_min_c"] <= outdoor <= d["outdoor_max_c"] or not d["heat_min_kw"] <= heat <= d["heat_max_kw"] or not 0 < dt <= d["max_dt_h"]:
        raise ValueError("surrogate outside fitted validity domain")
    return temperature+dt*(model["a_per_h"]*(outdoor-temperature)+model["b_k_kwh"]*heat)


def two_node_step(air, mass, outdoor, heat, dt, substeps=60):
    """Higher-order numerical reference; independently specified invented 2R2C."""
    if substeps < 1:
        raise ValueError("substeps")
    step = dt/substeps
    for _ in range(substeps):
        air, mass = (air+step*(.15*(outdoor-air)+.25*(mass-air)+heat)/2.,
                     mass+step*.25*(air-mass)/8.)
    return air, mass


def evaluate_surrogate(model, rows):
    if not rows:
        raise ValueError("empty holdout")
    errors, heat_errors = [], []
    for r in rows:
        if r["group"] in model["training_groups"] or utc(r["start_utc"]) <= utc(model["training_end_utc"]):
            raise ValueError("holdout must be a later separate group")
        p = predict(model, r["temperature_c"], r["outdoor_c"], r["net_heat_kw"], r["dt_h"])
        errors.append(p-r["next_temperature_c"])
        # Heat equivalent at the decision sensitivity of the fitted model.
        heat_errors.append(abs(errors[-1])/(model["b_k_kwh"]*r["dt_h"]))
    rmse = math.sqrt(sum(x*x for x in errors)/len(errors))
    # Full-trajectory error is recomputed in chronological order below.
    state, dynamic_errors = {}, []
    for r in rows:
        p = predict(model, state.get(r["group"], r["temperature_c"]), r["outdoor_c"], r["net_heat_kw"], r["dt_h"])
        state[r["group"]] = p
        dynamic_errors.append(p-r["next_temperature_c"])
    dynamic_max = max(abs(x) for x in dynamic_errors)
    heat_mae = sum(heat_errors)/len(heat_errors)
    thresholds = model["thresholds"]
    return {"one_step_rmse_c": rmse, "rollout_max_error_c": dynamic_max,
            "heat_equivalent_mae_kw": heat_mae,
            "accepted_for_control": rmse <= thresholds["one_step_rmse_c"] and dynamic_max <= thresholds["rollout_max_error_c"] and heat_mae <= thresholds["heat_equivalent_mae_kw"],
            "row_count": len(rows), "group_count": len(state)}
