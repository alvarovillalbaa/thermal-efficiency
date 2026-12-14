"""Strict, versioned trajectory evaluation; the frozen v1 evaluator is unchanged."""

from copy import deepcopy
import hashlib
import json
import math

from thermal_efficiency.model import finite, utc
from thermal_efficiency.surrogate import fit_surrogate as fit_v1, predict


VERSION = "chronological-surrogate-v2.1"
STATE_TOLERANCE_C = 1e-9
DURATION_TOLERANCE_H = 1e-9
METRICS = ("one_step_rmse_c", "rollout_max_error_c", "heat_equivalent_mae_kw")


def digest(value):
    """Bind JSON semantics, including list order, without serializing NaN."""
    try:
        encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("inputs must be finite JSON records") from exc
    return hashlib.sha256(encoded.encode()).hexdigest()


def groups(value, name):
    if (not isinstance(value, list) or not value
            or any(not isinstance(g, str) or not g.strip() for g in value)
            or len(set(value)) != len(value)):
        raise ValueError(f"{name} must contain distinct nonempty group IDs")
    return set(value)


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("timestamps must be UTC strings")
    try:
        return utc(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("timestamps must be valid UTC strings") from exc


def check_protocol(protocol):
    train = groups(protocol["calibration_groups"], "calibration_groups")
    held = groups(protocol["holdout_groups"], "holdout_groups")
    if train & held:
        raise ValueError("calibration/holdout group leakage")
    timestamp(protocol["calibration_end_utc"])
    domain = protocol["domain"]
    for prefix in ("outdoor", "heat"):
        suffix = "c" if prefix == "outdoor" else "kw"
        low, high = (finite(domain[f"{prefix}_{bound}_{suffix}"], "domain")
                     for bound in ("min", "max"))
        if low > high:
            raise ValueError("reversed validity domain")
    if finite(domain["max_dt_h"], "max_dt_h") <= 0:
        raise ValueError("max_dt_h must be positive")
    for name in METRICS:
        finite(protocol["thresholds"][name], name, 0)
    groups(protocol["source_ids"], "source_ids")
    digest(protocol)


def check_rows(rows, allowed_groups, cutoff, domain, *, calibration):
    """Reject rather than reorder, fill gaps, reset states, or drop unknown groups."""
    if not isinstance(rows, list) or not rows:
        raise ValueError("a nonempty trajectory list is required")
    previous = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("trajectory rows must be records")
        group = row.get("group")
        if not isinstance(group, str) or group not in allowed_groups:
            raise ValueError("unregistered trajectory group")
        start, end = timestamp(row["start_utc"]), timestamp(row["end_utc"])
        for name in ("temperature_c", "next_temperature_c", "outdoor_c", "net_heat_kw", "dt_h"):
            finite(row[name], name)
        dt = row["dt_h"]
        if not 0 < dt <= domain["max_dt_h"] or end <= start:
            raise ValueError("nonpositive or out-of-domain interval")
        duration = (end-start).total_seconds()/3600
        if not math.isclose(dt, duration, rel_tol=0, abs_tol=DURATION_TOLERANCE_H):
            raise ValueError("dt_h disagrees with UTC interval")
        if (calibration and end > cutoff) or (not calibration and start < cutoff):
            raise ValueError("trajectory crosses the calibration/holdout cutoff")
        if not (domain["outdoor_min_c"] <= row["outdoor_c"] <= domain["outdoor_max_c"]
                and domain["heat_min_kw"] <= row["net_heat_kw"] <= domain["heat_max_kw"]):
            raise ValueError("trajectory outside declared validity domain")
        if group in previous:
            previous_end, previous_temperature = previous[group]
            if start != previous_end:
                raise ValueError("group intervals must be ordered, unique and contiguous")
            if not math.isclose(row["temperature_c"], previous_temperature,
                                rel_tol=0, abs_tol=STATE_TOLERANCE_C):
                raise ValueError("group state discontinuity")
        previous[group] = end, row["next_temperature_c"]
    if set(previous) != allowed_groups:
        raise ValueError("all registered groups must be represented")
    digest(rows)


def fit_surrogate(calibration_data, protocol):
    """Fit the existing Euler RC model after validating complete training groups."""
    try:
        check_protocol(protocol)
        check_rows(calibration_data, set(protocol["calibration_groups"]),
                   timestamp(protocol["calibration_end_utc"]), protocol["domain"],
                   calibration=True)
        model = deepcopy(fit_v1(calibration_data, protocol))
    except (KeyError, TypeError) as exc:
        raise ValueError("incomplete calibration or protocol record") from exc
    for name in ("a_per_h", "b_k_kwh", "conductance_kw_k", "capacitance_kwh_k"):
        if finite(model[name], name) <= 0:
            raise ValueError("fitted RC parameters must be positive")
    model.update(schema_version="0.2.1", evaluator_version=VERSION,
                 holdout_groups=list(protocol["holdout_groups"]),
                 registered_protocol=deepcopy(protocol),
                 protocol_sha256=digest(protocol), calibration_data_sha256=digest(calibration_data))
    model["fitted_model_sha256"] = digest(model)
    return model


def evaluate_surrogate(model, rows):
    """Evaluate registered trajectories; a tolerance pass grants no control authority."""
    try:
        if model["schema_version"] != "0.2.1" or model["evaluator_version"] != VERSION:
            raise ValueError("refit with the v2 protocol before evaluation")
        if model["fitted_model_sha256"] != digest({k: v for k, v in model.items()
                                                   if k != "fitted_model_sha256"}):
            raise ValueError("fitted model changed; refit under an explicit successor protocol")
        registered = model["registered_protocol"]
        if model["protocol_sha256"] != digest(registered):
            raise ValueError("registered protocol hash mismatch")
        for field, expected in (
                ("training_groups", sorted(registered["calibration_groups"])),
                ("holdout_groups", registered["holdout_groups"]),
                ("training_end_utc", registered["calibration_end_utc"]),
                ("domain", registered["domain"]), ("thresholds", registered["thresholds"]),
                ("source_ids", registered["source_ids"])):
            if model[field] != expected:
                raise ValueError("model fields differ from registered protocol")
        protocol = {"calibration_groups": model["training_groups"],
                    "holdout_groups": model["holdout_groups"],
                    "calibration_end_utc": model["training_end_utc"],
                    "domain": model["domain"], "thresholds": model["thresholds"],
                    "source_ids": model["source_ids"]}
        check_protocol(protocol)
        for name in ("a_per_h", "b_k_kwh"):
            if finite(model[name], name) <= 0:
                raise ValueError("RC parameters must be positive")
        check_rows(rows, set(model["holdout_groups"]), timestamp(model["training_end_utc"]),
                   model["domain"], calibration=False)
    except (KeyError, TypeError) as exc:
        raise ValueError("incomplete model or trajectory record") from exc
    one_step, heat, dynamic, states = [], [], [], {}
    for row in rows:
        group = row["group"]
        estimate = predict(model, row["temperature_c"], row["outdoor_c"],
                           row["net_heat_kw"], row["dt_h"])
        error = finite(estimate-row["next_temperature_c"], "one-step error")
        one_step.append(error)
        sensitivity = model["b_k_kwh"]*row["dt_h"]
        if not math.isfinite(sensitivity) or sensitivity <= 0:
            raise ValueError("heat sensitivity is outside numeric range")
        heat.append(finite(abs(error)/sensitivity, "heat error"))
        states[group] = predict(model, states.get(group, row["temperature_c"]),
                                row["outdoor_c"], row["net_heat_kw"], row["dt_h"])
        dynamic.append(finite(abs(states[group]-row["next_temperature_c"]), "rollout error"))
    # hypot avoids overflow from squaring individually finite errors.
    values = {"one_step_rmse_c": math.hypot(*(x/math.sqrt(len(rows)) for x in one_step)),
              "rollout_max_error_c": max(dynamic),
              "heat_equivalent_mae_kw": math.fsum(x/len(rows) for x in heat)}
    return {**values, "evaluator_version": VERSION, "row_count": len(rows),
            "group_count": len(states), "holdout_data_sha256": digest(rows),
            "protocol_sha256": model["protocol_sha256"],
            "fitted_model_sha256": model["fitted_model_sha256"],
            "calibration_data_sha256": model["calibration_data_sha256"],
            "passes_registered_tolerances": all(values[k] <= model["thresholds"][k] for k in METRICS),
            "control_authority": "none", "evidence_class": "simulated"}
