"""Inward/outward robust viability for the declared held-forcing RC model.

Current forcing is revealed before each held command. Future deviations form a
rectangular adversarial set. This is not an identified building or plant model.
"""

from decimal import (Context, Decimal, DivisionByZero, InvalidOperation, Overflow,
                     ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_EVEN)
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re


VERSION = "1.0.0"
PRECISION = 80
EXECUTION_TOLERANCE = Fraction(1, 10 ** 40)
CAP_TOLERANCE = Fraction(1, 10000)
FULL_CAP = Fraction(13)
EVENT_INDICES = frozenset(range(72, 80))
MAX_STEPS = 192
_SOURCE_PATH = Path(__file__).resolve()
SOURCE_SHA256 = hashlib.sha256(_SOURCE_PATH.read_bytes()).hexdigest()
_TOKEN = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z")
_CONTEXTS = {rounding: Context(prec=PRECISION, rounding=rounding, Emin=-999999,
    Emax=999999, capitals=1, clamp=0, flags=[], traps=[InvalidOperation, DivisionByZero, Overflow])
    for rounding in (ROUND_FLOOR, ROUND_CEILING, ROUND_HALF_EVEN)}
DEFAULT_CARD = {
    "C_kwh_K": "5", "H_kw_K": "0.2", "dt_h": "0.25",
    "temperature_min_c": "19.5", "temperature_max_c": "20.5",
    "initial_temperature_c": "20", "checkpoint_temperature_c": "20",
    "checkpoint_indices": [176, 192], "hp_max_kw": "16", "backup_max_kw": "6",
    "control_kw": "0.02", "active_aux_kw": "0.20", "flow_max_kg_s": "2",
    "supply_c": "35", "return_c": "30", "water_cp_kj_kg_K": "4.18",
    "store_capacity_kwh": "0", "cop_source_c": ["-10", "10", "30", "65"],
    "cop_at_supply": ["2.4", "3.4", "4.2", "4.5"]}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def _source_guard():
    require(hashlib.sha256(_SOURCE_PATH.read_bytes()).hexdigest() == SOURCE_SHA256,
            "loaded causal-zone implementation source drift")


def number(value):
    require(isinstance(value, str) and len(value) <= 128 and _TOKEN.fullmatch(value),
            "bounded finite decimal-string number required")
    d = Decimal(value)
    require(d.is_finite() and (d == 0 or abs(d.adjusted()) <= 200), "unsupported numerical range")
    return Fraction(d)


def decimal_text(value, rounding=ROUND_HALF_EVEN):
    value = Fraction(value)
    d = _CONTEXTS[rounding].divide(Decimal(value.numerator), Decimal(value.denominator))
    require(d.is_finite(), "nonfinite arithmetic result")
    return "0" if d == 0 else str(d)


def _rounded(value, rounding):
    return number(decimal_text(value, rounding))


def _physical(card):
    require(isinstance(card, dict) and set(card) == set(DEFAULT_CARD), "unsupported card fields")
    p = {}
    for key, expected in DEFAULT_CARD.items():
        if key == "checkpoint_indices":
            continue
        if isinstance(expected, list):
            require(isinstance(card[key], list) and len(card[key]) == len(expected), "unsupported COP table")
            p[key] = [number(v) for v in card[key]]
            require(p[key] == [number(v) for v in expected], "unsupported COP map")
        else:
            p[key] = number(card[key])
            require(p[key] == number(expected), "unsupported fixed physical coefficient: " + key)
    checkpoints = card["checkpoint_indices"]
    require(isinstance(checkpoints, list) and checkpoints and all(type(k) is int for k in checkpoints) and
            checkpoints == sorted(set(checkpoints)) and 1 <= checkpoints[0] <= checkpoints[-1] <= MAX_STEPS,
            "bounded sorted unique checkpoint indices required")
    p["checkpoint_indices"] = checkpoints
    require(p["water_cp_kj_kg_K"] * (p["supply_c"] - p["return_c"]) * p["flow_max_kg_s"] >=
            p["hp_max_kw"] + p["backup_max_kw"], "flow cap invalidates nameplate projection")
    require(FULL_CAP >= p["control_kw"] + p["active_aux_kw"] +
            p["hp_max_kw"] / min(p["cop_at_supply"]) + p["backup_max_kw"],
            "full cap does not saturate nameplate across supported COP map")
    return p


def _inputs(card, forcing):
    p = _physical(card)
    require(isinstance(forcing, dict) and isinstance(forcing.get("case_id"), str) and forcing["case_id"],
            "forcing case identity required")
    rows = forcing.get("rows")
    require(isinstance(rows, list) and 1 <= len(rows) <= MAX_STEPS and p["checkpoint_indices"][-1] == len(rows),
            "complete bounded forcing through final checkpoint required")
    parsed = []
    for index, row in enumerate(rows):
        require(isinstance(row, dict) and set(row) == {"index", "outdoor_c", "internal_kw", "outdoor_halfwidth_K", "internal_halfwidth_kw"}
                and type(row["index"]) is int and row["index"] == index, "ordered complete forcing rows required")
        o, g, wo, wg = (number(row[key]) for key in ("outdoor_c", "internal_kw", "outdoor_halfwidth_K", "internal_halfwidth_kw"))
        require(wo >= 0 and wg >= 0 and g - wg >= 0, "nonnegative gain/uncertainty bounds required")
        require(p["cop_source_c"][0] <= o - wo <= o + wo <= p["cop_source_c"][-1], "forcing box leaves COP domain")
        parsed.append((o - wo, o + wo, g - wg, g + wg))
    return p, parsed


def _cop(p, outdoor):
    axes, values = p["cop_source_c"], p["cop_at_supply"]
    require(axes[0] <= outdoor <= axes[-1], "COP extrapolation refused")
    i = next((i for i in range(len(axes) - 1) if outdoor <= axes[i + 1]), len(axes) - 2)
    return values[i] + (values[i + 1] - values[i]) * (outdoor - axes[i]) / (axes[i + 1] - axes[i])


def _qmax(p, outdoor, cap):
    if cap < p["control_kw"]:
        return None
    available = cap - p["control_kw"] - p["active_aux_kw"]
    if available <= 0:
        return Fraction(0)
    cop = _cop(p, outdoor)
    return min(p["hp_max_kw"], cop * available) + min(p["backup_max_kw"], max(Fraction(0), available - p["hp_max_kw"] / cop))


def exp_multiplier_bounds(card):
    """Forty positive Taylor terms n=0..39 plus a geometric upper tail."""
    p = _physical(card)
    x = p["H_kw_K"] * p["dt_h"] / p["C_kwh_K"]
    require(x == Fraction(1, 100), "unsupported exponential argument")
    term = total = Fraction(1)
    for n in range(1, 40):
        term *= x / n
        total += term
    first_omitted = term * x / 40
    upper = total + first_omitted / (1 - x / 41)
    return [_rounded(total, ROUND_FLOOR), _rounded(upper, ROUND_CEILING)]


def _affine_exp_bounds(z, equilibrium, exp_bounds):
    values = [equilibrium + e * (z - equilibrium) for e in exp_bounds]
    return min(values), max(values)


def _clip_interval(lower, upper, p, checkpoint=False):
    lower, upper = max(lower, p["temperature_min_c"]), min(upper, p["temperature_max_c"])
    if checkpoint:
        lower, upper = max(lower, p["checkpoint_temperature_c"]), min(upper, p["checkpoint_temperature_c"])
    return None if lower > upper else (lower, upper)


def _predecessor(next_interval, bounds, cap, p, exp_bounds, inward):
    if next_interval is None:
        return None
    olo, ohi, glo, ghi = bounds
    maximum = _qmax(p, olo, cap)
    if maximum is None:
        return None
    m = _rounded(maximum, ROUND_FLOOR if inward else ROUND_CEILING)
    cold_equilibrium = olo + (glo + m) / p["H_kw_K"]
    warm_equilibrium = ohi + ghi / p["H_kw_K"]
    low = _affine_exp_bounds(next_interval[0], cold_equilibrium, exp_bounds)
    high = _affine_exp_bounds(next_interval[1], warm_equilibrium, exp_bounds)
    lower = _rounded(low[1] if inward else low[0], ROUND_CEILING if inward else ROUND_FLOOR)
    upper = _rounded(high[0] if inward else high[1], ROUND_FLOOR if inward else ROUND_CEILING)
    return _clip_interval(lower, upper, p)


def _serialize_interval(interval):
    return None if interval is None else [decimal_text(v) for v in interval]


def _contains(interval, value):
    return interval is not None and interval[0] <= value <= interval[1]


def kernel(card, forcing, event_cap_kw):
    _source_guard()
    p, rows = _inputs(card, forcing)
    cap = number(event_cap_kw)
    require(0 <= cap <= FULL_CAP, "event cap outside [0,13] kW")
    e = exp_multiplier_bounds(card)
    n = len(rows)
    inner, outer = [None] * (n + 1), [None] * (n + 1)
    inner[n] = outer[n] = (p["checkpoint_temperature_c"], p["checkpoint_temperature_c"])
    empty_inner = empty_outer = None
    for k in range(n - 1, -1, -1):
        current_cap = cap if k in EVENT_INDICES else FULL_CAP
        for layers, inward in ((inner, True), (outer, False)):
            value = _predecessor(layers[k + 1], rows[k], current_cap, p, e, inward)
            if value is not None and k in p["checkpoint_indices"]:
                value = _clip_interval(*value, p, checkpoint=True)
            layers[k] = value
        if inner[k] is None and empty_inner is None:
            empty_inner = k
        if outer[k] is None and empty_outer is None:
            empty_outer = k
    initial = p["initial_temperature_c"]
    inside_inner, inside_outer = _contains(inner[0], initial), _contains(outer[0], initial)
    status = "certified_feasible" if inside_inner else "certified_infeasible" if not inside_outer else "numerically_unresolved"
    return {"schema": "en04-causal-zone-kernel/" + VERSION, "case_id": forcing["case_id"], "status": status,
            "event_cap_kw": event_cap_kw, "exp_definition": "exp(+H*dt/C)",
            "exp_multiplier_interval": [decimal_text(v) for v in e], "exp_taylor_terms": 40,
            "inner": [_serialize_interval(v) for v in inner], "outer": [_serialize_interval(v) for v in outer],
            "initial": {"inner": _serialize_interval(inner[0]), "outer": _serialize_interval(outer[0]),
                        "inside_inner": inside_inner, "inside_outer": inside_outer},
            "empty_witness": {"inner_first_empty_index": empty_inner, "outer_first_empty_index": empty_outer},
            "input_sha256": {"card": digest(card), "forcing": digest(forcing)}, "source_sha256": SOURCE_SHA256,
            "interpretation": "Real-valued causal policy existence under the fixed RC model and rectangular held-forcing boxes; no metrology or operating authority."}


def _compact(result):
    return {key: result[key] for key in ("event_cap_kw", "status", "initial", "empty_witness")}


def minimum_cap(card, forcing):
    _source_guard()
    _inputs(card, forcing)
    baseline = kernel(card, forcing, "13")
    tests = [_compact(baseline)]
    result = {"schema": "en04-causal-zone-analysis/" + VERSION, "case_id": forcing["case_id"],
              "cap_tolerance_kw": decimal_text(CAP_TOLERANCE), "cap_lower_kw": None, "cap_upper_kw": None,
              "baseline_kernel": baseline, "lower_kernel": None, "capped_kernel": None, "cap_tests": tests,
              "input_sha256": {"card": digest(card), "forcing": digest(forcing)}, "source_sha256": SOURCE_SHA256}
    if baseline["status"] != "certified_feasible":
        result["status"] = "full_cap_infeasible" if baseline["status"] == "certified_infeasible" else "numerically_unresolved"
        return result
    standby = kernel(card, forcing, "0.02")
    tests.append(_compact(standby))
    lower, upper = Fraction(1, 50), FULL_CAP
    low_kernel, high_kernel = standby, baseline
    if standby["status"] == "certified_feasible":
        result.update(status="standby_feasible", cap_lower_kw="0.02", cap_upper_kw="0.02", capped_kernel=standby)
        return result
    if standby["status"] == "numerically_unresolved":
        result.update(status="numerically_unresolved", cap_lower_kw="0.02", cap_upper_kw="13", capped_kernel=baseline)
        return result
    status = "certified_bracket"
    for _ in range(64):
        if upper - lower <= CAP_TOLERANCE:
            break
        midpoint = (lower + upper) / 2
        attempt = kernel(card, forcing, decimal_text(midpoint))
        tests.append(_compact(attempt))
        if attempt["status"] == "certified_feasible":
            upper, high_kernel = midpoint, attempt
        elif attempt["status"] == "certified_infeasible":
            lower, low_kernel = midpoint, attempt
        else:
            status = "numerically_unresolved"
            break
    else:
        status = "search_budget_exhausted"
    result.update(status=status, cap_lower_kw=decimal_text(lower), cap_upper_kw=decimal_text(upper),
                  lower_kernel=low_kernel, capped_kernel=high_kernel)
    return result


def _heat_for_target_bounds(t, target, outdoor, gains, p, exp_bounds):
    # This algebra preserves exact zero when t=target and passive equilibrium
    # equals target; subtracting two separately approximated temperatures does not.
    values = [p["H_kw_K"] * (target + (target - t) / (e - 1) - outdoor) - gains for e in exp_bounds]
    return min(values), max(values)


def _next_bounds(t, equilibrium, exp_bounds):
    values = [equilibrium + (t - equilibrium) / e for e in exp_bounds]
    return _rounded(min(values), ROUND_FLOOR), _rounded(max(values), ROUND_CEILING)


def _distance(interval, value):
    return max(Fraction(0), interval[0] - value, value - interval[1])


def _command(p, bounds, index, t, outdoor, gains, next_inner, cap, e, current_interval=None):
    current_interval = current_interval or (t, t)
    require(current_interval[0] <= t <= current_interval[1], "displayed state outside its carried numerical enclosure")
    result = {"index": index, "temperature_before_c": decimal_text(t), "outdoor_c": decimal_text(outdoor),
              "internal_kw": decimal_text(gains), "cap_kw": decimal_text(cap),
              "temperature_before_interval_c": [decimal_text(v) for v in current_interval],
              "execution_tolerance_c": decimal_text(EXECUTION_TOLERANCE),
              "mathematical_target_temperature_c": decimal_text(p["checkpoint_temperature_c"])}
    def unresolved(reason):
        return dict(result, status="finite_unresolved", reason=reason)
    olo, ohi, glo, ghi = bounds
    require(olo <= outdoor <= ohi and glo <= gains <= ghi, "observed current forcing outside declared box")
    if not p["temperature_min_c"] <= t <= p["temperature_max_c"]:
        return unresolved("finite current state outside comfort; no state snapping")
    if next_inner is None:
        return unresolved("next inward kernel empty")
    maximum = _qmax(p, outdoor, cap)
    if maximum is None:
        return unresolved("cap cannot supply mandatory controls")
    lower_target = _heat_for_target_bounds(current_interval[0], next_inner[0], outdoor, gains, p, e)
    upper_target = _heat_for_target_bounds(current_interval[1], next_inner[1], outdoor, gains, p, e)
    outer_lower_target = _heat_for_target_bounds(current_interval[1], next_inner[0], outdoor, gains, p, e)
    outer_upper_target = _heat_for_target_bounds(current_interval[0], next_inner[1], outdoor, gains, p, e)
    inner_lo = max(Fraction(0), _rounded(lower_target[1], ROUND_CEILING))
    inner_hi = min(_rounded(maximum, ROUND_FLOOR), _rounded(upper_target[0], ROUND_FLOOR))
    outer_lo = max(Fraction(0), _rounded(outer_lower_target[0], ROUND_FLOOR))
    outer_hi = min(_rounded(maximum, ROUND_CEILING), _rounded(outer_upper_target[1], ROUND_CEILING))
    desired = _heat_for_target_bounds(t, p["checkpoint_temperature_c"], outdoor, gains, p, e)
    result.update(desired_heat_interval_kw=[decimal_text(desired[0], ROUND_FLOOR), decimal_text(desired[1], ROUND_CEILING)],
                  inner_admissible_heat_kw=_serialize_interval((inner_lo, inner_hi)) if inner_lo <= inner_hi else None,
                  outer_admissible_heat_kw=_serialize_interval((outer_lo, outer_hi)) if outer_lo <= outer_hi else None)
    if inner_lo <= inner_hi:
        lo, hi, selection = inner_lo, inner_hi, "inward_admissible_projection"
    elif outer_lo <= outer_hi:
        lo, hi, selection = outer_lo, min(outer_hi, _rounded(maximum, ROUND_FLOOR)), "finite_target_evaluation_only"
        if lo > hi:
            return unresolved("no representable command inside exact physical heat cap")
    else:
        return unresolved("no numerically supported finite command interval")
    if lo < hi and lo == 0 and desired[0] < 0 < desired[1]:
        return unresolved("heat sign ambiguous; auxiliary branch not invented")
    desired_point = (desired[0] + desired[1]) / 2
    q = max(lo, min(hi, _rounded(desired_point, ROUND_HALF_EVEN)))
    require(0 <= q <= maximum, "finite heat command violates exact cap projection")
    hp = min(q, p["hp_max_kw"])
    backup = q - hp
    cop = _cop(p, outdoor)
    auxiliary = p["control_kw"] + (p["active_aux_kw"] if q > 0 else 0)
    compressor = hp / cop
    electrical = compressor + backup + auxiliary
    flow = q / (p["water_cp_kj_kg_K"] * (p["supply_c"] - p["return_c"]))
    require(electrical <= cap and backup <= p["backup_max_kw"] and flow <= p["flow_max_kg_s"],
            "finite physical command outside exact plant limits")
    equilibrium = outdoor + (gains + q) / p["H_kw_K"]
    after_bounds = (_next_bounds(current_interval[0], equilibrium, e)[0],
                    _next_bounds(current_interval[1], equilibrium, e)[1])
    after_exact_mid = equilibrium + (t - equilibrium) / ((e[0] + e[1]) / 2)
    after = _rounded(after_exact_mid, ROUND_HALF_EVEN)
    target_residual = max(_distance(next_inner, endpoint) for endpoint in after_bounds)
    strict_comfort = (p["temperature_min_c"] <= current_interval[0] <= current_interval[1] <= p["temperature_max_c"] and
                      p["temperature_min_c"] <= after_bounds[0] <= after_bounds[1] <= p["temperature_max_c"])
    emid = (e[0] + e[1]) / 2
    integral_t = equilibrium * p["dt_h"] + (t - equilibrium) * (1 - 1 / emid) * p["C_kwh_K"] / p["H_kw_K"]
    envelope = p["H_kw_K"] * (outdoor * p["dt_h"] - integral_t)
    zone = p["C_kwh_K"] * (after - t)
    heat_energy, internal_energy = q * p["dt_h"], gains * p["dt_h"]
    balance = zone - heat_energy - internal_energy - envelope
    supported = strict_comfort and target_residual <= EXECUTION_TOLERANCE and abs(balance) <= EXECUTION_TOLERANCE
    result.update(status="finite_supported" if supported else "finite_unresolved", decision=selection,
                  heat_kw=decimal_text(q), hp_heat_kw=decimal_text(hp), backup_heat_kw=decimal_text(backup),
                  compressor_electrical_kw=decimal_text(compressor), auxiliary_kw=decimal_text(auxiliary),
                  electrical_kw=decimal_text(electrical), flow_kg_s=decimal_text(flow),
                  ambient_heat_absorbed_kw=decimal_text(hp - compressor),
                  temperature_after_c=decimal_text(after), next_temperature_interval_c=[decimal_text(v) for v in after_bounds],
                  exact_next_inner_membership=after_bounds[0] >= next_inner[0] and after_bounds[1] <= next_inner[1],
                  temperature_residual_c=decimal_text(target_residual, ROUND_CEILING),
                  continuous_comfort_supported=strict_comfort,
                  useful_heat_kwh=decimal_text(heat_energy), electrical_kwh=decimal_text(electrical * p["dt_h"]),
                  internal_gain_kwh=decimal_text(internal_energy), zone_delta_kwh=decimal_text(zone),
                  envelope_exchange_kwh=decimal_text(envelope), balance_residual_kwh=decimal_text(balance),
                  qualification="Finite Decimal execution support only; mathematical singleton checkpoints belong to the real-valued kernel certificate.")
    if not supported:
        result["reason"] = "finite state/energy enclosure does not satisfy execution support"
    return result


def policy_command(card, forcing, index, temperature_c, observed_outdoor_c, observed_internal_kw, next_inner):
    _source_guard()
    p, rows = _inputs(card, forcing)
    require(type(index) is int and 0 <= index < len(rows), "current quarter index required")
    require(isinstance(next_inner, dict) and set(next_inner) == {"interval", "event_cap_kw"},
            "next inner interval and selected event cap required")
    interval = next_inner["interval"]
    if interval is not None:
        require(isinstance(interval, list) and len(interval) == 2, "next kernel interval shape")
        interval = tuple(number(v) for v in interval)
        require(interval[0] <= interval[1], "inverted next kernel interval")
    event_cap = number(next_inner["event_cap_kw"])
    require(0 <= event_cap <= FULL_CAP, "event cap outside [0,13]")
    cap = event_cap if index in EVENT_INDICES else FULL_CAP
    return _command(p, rows[index], index, number(temperature_c), number(observed_outdoor_c),
                    number(observed_internal_kw), interval, cap, exp_multiplier_bounds(card))


def rollout(card, forcing, solution, path_name, arm):
    _source_guard()
    p, rows = _inputs(card, forcing)
    require(path_name in ("center", "cold_low", "warm_high", "alternating") and arm in ("capped", "uncapped"),
            "registered rollout path and arm required")
    require(solution["input_sha256"] == {"card": digest(card), "forcing": digest(forcing)} and
            solution["source_sha256"] == SOURCE_SHA256, "solution source/input binding differs")
    selected = solution["capped_kernel"] if arm == "capped" else solution["baseline_kernel"]
    result = {"schema": "en04-causal-zone-rollout/" + VERSION, "case_id": forcing["case_id"],
              "path_name": path_name, "arm": arm, "analysis_status": solution["status"], "trace": [],
              "execution_tolerance_c": decimal_text(EXECUTION_TOLERANCE), "summary": None,
              "input_sha256": solution["input_sha256"], "source_sha256": SOURCE_SHA256}
    if selected is None or selected["status"] != "certified_feasible":
        return dict(result, status="unavailable", reason="no selected certified feasible inward kernel")
    require(selected["source_sha256"] == SOURCE_SHA256 and selected["input_sha256"] == solution["input_sha256"],
            "selected kernel source/input differs")
    cap = number(selected["event_cap_kw"])
    result.update(event_cap_kw=selected["event_cap_kw"], selected_kernel_sha256=digest(selected))
    e = exp_multiplier_bounds(card)
    t = p["initial_temperature_c"]
    t_bounds = (t, t)
    checkpoints = []
    for index, bounds in enumerate(rows):
        olo, ohi, glo, ghi = bounds
        if path_name == "center":
            outdoor, gains = (olo + ohi) / 2, (glo + ghi) / 2
        elif path_name == "cold_low" or path_name == "alternating" and index % 2 == 0:
            outdoor, gains = olo, glo
        else:
            outdoor, gains = ohi, ghi
        interval = selected["inner"][index + 1]
        next_interval = None if interval is None else tuple(number(v) for v in interval)
        command = _command(p, bounds, index, t, outdoor, gains, next_interval,
                           cap if index in EVENT_INDICES else FULL_CAP, e, t_bounds)
        result["trace"].append(command)
        if command["status"] != "finite_supported":
            return dict(result, status="finite_unresolved", reason=command.get("reason", "finite command unresolved"))
        t = number(command["temperature_after_c"])
        t_bounds = tuple(number(v) for v in command["next_temperature_interval_c"])
        if index + 1 in p["checkpoint_indices"]:
            error = max(abs(endpoint - p["checkpoint_temperature_c"]) for endpoint in t_bounds)
            checkpoints.append({"index": index + 1, "temperature_c": decimal_text(t),
                                "temperature_interval_c": [decimal_text(v) for v in t_bounds],
                                "point_error_c": decimal_text(abs(t - p["checkpoint_temperature_c"])),
                                "error_c": decimal_text(error), "within_execution_support": error <= EXECUTION_TOLERANCE})
    fields = ("electrical_kwh", "useful_heat_kwh", "internal_gain_kwh", "zone_delta_kwh", "envelope_exchange_kwh")
    summary = {field: decimal_text(sum((number(row[field]) for row in result["trace"]), Fraction(0))) for field in fields}
    summary.update(final_temperature_c=decimal_text(t),
                   max_temperature_residual_c=decimal_text(max(number(row["temperature_residual_c"]) for row in result["trace"])),
                   max_energy_balance_residual_kwh=decimal_text(max(abs(number(row["balance_residual_kwh"])) for row in result["trace"])),
                   max_checkpoint_error_c=decimal_text(max(number(row["error_c"]) for row in checkpoints)),
                   continuous_comfort_supported=all(row["continuous_comfort_supported"] for row in result["trace"]),
                   checkpoint_evaluations=checkpoints,
                   exact_mathematical_terminal_claim=False)
    _source_guard()
    return dict(result, status="finite_supported", summary=summary)
