"""Independent numerical certificate checker; never imports the primary solver.

The decay enclosure uses correctly rounded Decimal.exp(+x), adjacent ULPs,
and a reciprocal.  The primary implementation instead bounds a rational Taylor
series.  All remaining certificate operations are directed at precision 110.
Authored self-checks do not load the registered six-case study.
"""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
from decimal import Context, Decimal, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_EVEN
from fractions import Fraction
import gzip
import hashlib
import io
from itertools import product
import json
from pathlib import Path
import sys


PRECISION = 110
DOWN = Context(prec=PRECISION, rounding=ROUND_FLOOR)
UP = Context(prec=PRECISION, rounding=ROUND_CEILING)
NEAR = Context(prec=PRECISION, rounding=ROUND_HALF_EVEN)
ZERO = Decimal(0)
ONE = Decimal(1)
TWENTY = Decimal(20)
COMMAND_TOLERANCE = Decimal("1e-40")
MAX_DOCUMENT_BYTES = 50_000_000
LOADED_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def number(value):
    """Exact decimal tokens only; JSON binary floats cannot silently enter."""
    if isinstance(value, Decimal):
        answer = value
    elif isinstance(value, str):
        answer = Decimal(value)
    elif type(value) is int:
        answer = Decimal(value)
    else:
        raise ValueError("expected an exact decimal token")
    if not answer.is_finite():
        raise ValueError("nonfinite numeric token")
    return answer


@dataclass(frozen=True)
class Bounds:
    lo: Decimal
    hi: Decimal

    def __post_init__(self):
        if not self.lo.is_finite() or not self.hi.is_finite() or self.lo > self.hi:
            raise ValueError("invalid independent arithmetic enclosure")

    @classmethod
    def point(cls, value):
        value = number(value)
        return cls(value, value)

    @classmethod
    def rational(cls, value):
        value = Fraction(value)
        n, d = Decimal(value.numerator), Decimal(value.denominator)
        return cls(DOWN.divide(n, d), UP.divide(n, d))

    def __add__(self, other):
        other = enclosure(other)
        return Bounds(DOWN.add(self.lo, other.lo), UP.add(self.hi, other.hi))

    __radd__ = __add__

    def __neg__(self):
        return Bounds(self.hi.copy_negate(), self.lo.copy_negate())

    def __sub__(self, other):
        return self + (-enclosure(other))

    def __rsub__(self, other):
        return enclosure(other) - self

    def __mul__(self, other):
        other = enclosure(other)
        low = [DOWN.multiply(a, b) for a in (self.lo, self.hi)
               for b in (other.lo, other.hi)]
        high = [UP.multiply(a, b) for a in (self.lo, self.hi)
                for b in (other.lo, other.hi)]
        return Bounds(min(low), max(high))

    __rmul__ = __mul__

    def reciprocal(self):
        if self.lo <= 0 <= self.hi:
            raise ValueError("division enclosure contains zero")
        return Bounds(DOWN.divide(ONE, self.hi), UP.divide(ONE, self.lo))

    def __truediv__(self, other):
        return self * enclosure(other).reciprocal()

    def __rtruediv__(self, other):
        return enclosure(other) / self

    def contains(self, value):
        return self.lo <= value <= self.hi


def enclosure(value):
    if isinstance(value, Bounds):
        return value
    if isinstance(value, Fraction):
        return Bounds.rational(value)
    return Bounds.point(value)


def positive_exp_enclosure(conductance, capacitance, duration):
    h, c, dt = map(number, (conductance, capacitance, duration))
    if min(h, c, dt) <= 0:
        raise ValueError("positive RC parameters and duration required")
    exponent = Bounds.point(h) * dt / c
    # Decimal.exp is correctly rounded with ROUND_HALF_EVEN.  Adjacent ULPs
    # enclose its real value at both directed argument endpoints.
    elo = NEAR.next_minus(NEAR.exp(exponent.lo))
    ehi = NEAR.next_plus(NEAR.exp(exponent.hi))
    return Bounds(elo, ehi)


def decay_enclosure(conductance, capacitance, duration):
    return positive_exp_enclosure(conductance, capacitance, duration).reciprocal()


def exact_cop(ambient, source_knots, cop_knots):
    """Independent one-dimensional interpolation at fixed 35 C supply."""
    x = ambient if isinstance(ambient, Fraction) else Fraction(number(ambient))
    xs = [Fraction(number(v)) for v in source_knots]
    cs = [Fraction(number(v)) for v in cop_knots]
    if len(xs) != len(cs) or len(xs) < 2 or any(a >= b for a, b in zip(xs, xs[1:])):
        raise ValueError("invalid pinned COP knots")
    if (not xs[0] <= x <= xs[-1] or any(c <= 1 for c in cs)
            or any(a > b for a, b in zip(cs, cs[1:]))):
        raise ValueError("unsupported ambient or COP")
    i = next(i for i in range(len(xs)-1) if x <= xs[i+1])
    return cs[i] + (cs[i+1]-cs[i]) * (x-xs[i]) / (xs[i+1]-xs[i])


def maximum_heat(cap, cop):
    """Exact rational projection of this heating-only plant's controls."""
    p, c = Fraction(number(cap)), Fraction(cop)
    if c <= 1:
        raise ValueError("HP-first projection requires COP greater than one")
    if p < Fraction(2, 100):
        return None
    if p <= Fraction(22, 100):
        return Fraction(0)
    budget = p - Fraction(22, 100)
    return min(Fraction(16), c*budget) + min(Fraction(6), max(Fraction(0), budget-16/c))


def predecessor(next_interval, decay, cold_equilibrium, warm_equilibrium,
                comfort=(Decimal("19.5"), Decimal("20.5")), kind="inner"):
    """One independent robust step; equilibrium at max heat / at no heat.

    The interval nature is derived analytically, not inferred from sampling:
    max-heat cold/low gain sets the lower initial-temperature restriction;
    no-heat warm/high gain sets the upper restriction.  The numeric uncertainty
    here is only in arithmetic, not an additional physical disturbance.
    """
    if next_interval is None:
        return None
    l, u = next_interval
    left = cold_equilibrium + (enclosure(l)-cold_equilibrium)/decay
    right = warm_equilibrium + (enclosure(u)-warm_equilibrium)/decay
    if kind == "inner":
        result = max(comfort[0], left.hi), min(comfort[1], right.lo)
    elif kind == "outer":
        result = max(comfort[0], left.lo), min(comfort[1], right.hi)
    else:
        raise ValueError("unknown enclosure kind")
    return None if result[0] > result[1] else result


def point_transition(temperature, ambient, gain, heat, h, c, dt):
    """Enclosed RC endpoint and independently integrated envelope exchange."""
    t, o, g, q = map(enclosure, (temperature, ambient, gain, heat))
    h, c, dt = map(number, (h, c, dt))
    exp = positive_exp_enclosure(h, c, dt)
    h, c, dt = map(Fraction, (h, c, dt))
    endpoints, exchanges = [], []
    # Retain the correlation in eq+(T-eq)/E until the final directed conversion.
    # Repeated decimal interval operations can add artificial width at an exact
    # target boundary, even when their precision exceeds the primary solver.
    corners = [set(map(Fraction, (v.lo, v.hi))) for v in (t, o, g, q, exp)]
    for tv, ov, gv, qv, ev in product(*corners):
        equilibrium = ov+(gv+qv)/h
        endpoints.append(equilibrium+(tv-equilibrium)/ev)
        integral = equilibrium*dt+(tv-equilibrium)*(1-1/ev)*c/h
        exchanges.append(h*(ov*dt-integral))
    return (Bounds(Bounds.rational(min(endpoints)).lo, Bounds.rational(max(endpoints)).hi),
            Bounds(Bounds.rational(min(exchanges)).lo, Bounds.rational(max(exchanges)).hi))


def required_heat_bounds(temperature, target, outdoor, gain, conductance, exp):
    """Exact-rational inversion at independent exponential interval endpoints."""
    temperature = enclosure(temperature)
    target, outdoor, gain, h = (Fraction(number(v)) if not isinstance(v, Fraction) else v
                                for v in (target, outdoor, gain, conductance))
    values = [h*(target-outdoor+(target-t)/(e-1))-gain
              for t in set(map(Fraction, (temperature.lo, temperature.hi)))
              for e in set(map(Fraction, (exp.lo, exp.hi)))]
    return Bounds(Bounds.rational(min(values)).lo, Bounds.rational(max(values)).hi)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def strict_json(raw):
    def reject_constant(value):
        raise ValueError(f"nonfinite JSON constant: {value}")
    return json.loads(raw, object_pairs_hook=unique_object,
                      parse_constant=reject_constant)


def checked_document(path, expected_sha256):
    """Bind the raw bytes before bounded decompression or any calculation."""
    if (not isinstance(expected_sha256, str) or len(expected_sha256) != 64
            or any(c not in "0123456789abcdef" for c in expected_sha256)):
        raise ValueError("an externally reviewed raw SHA-256 is required")
    path = Path(path)
    if path.stat().st_size > MAX_DOCUMENT_BYTES:
        raise ValueError("raw document exceeds bounded input budget")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError(f"reviewed raw source bytes changed: {path}")
    if raw.startswith(b"\x1f\x8b"):
        with gzip.GzipFile(fileobj=io.BytesIO(raw), mode="rb") as stream:
            decoded = stream.read(MAX_DOCUMENT_BYTES + 1)
        if len(decoded) > MAX_DOCUMENT_BYTES:
            raise ValueError("decoded document exceeds bounded input budget")
    else:
        decoded = raw
    return strict_json(decoded)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


EXPECTED_CARD = {
    "C_kwh_K": "5", "H_kw_K": "0.2", "dt_h": "0.25",
    "temperature_min_c": "19.5", "temperature_max_c": "20.5",
    "initial_temperature_c": "20", "checkpoint_temperature_c": "20",
    "hp_max_kw": "16", "backup_max_kw": "6", "control_kw": "0.02",
    "active_aux_kw": "0.20", "flow_max_kg_s": "2", "supply_c": "35",
    "return_c": "30", "water_cp_kj_kg_K": "4.18", "store_capacity_kwh": "0",
    "cop_source_c": ["-10", "10", "30", "65"],
    "cop_at_supply": ["2.4", "3.4", "4.2", "4.5"],
}


def validate_inputs(card, forcing, main=False):
    if set(card) != set(EXPECTED_CARD) | {"checkpoint_indices"}:
        raise ValueError("unsupported independent physical card fields")
    if any(card[k] != v for k, v in EXPECTED_CARD.items()):
        raise ValueError("unsupported independent physical card")
    rows = forcing["rows"]
    checkpoints = card["checkpoint_indices"]
    if (not rows or not isinstance(checkpoints, list) or not checkpoints
            or any(type(i) is not int for i in checkpoints)
            or checkpoints != sorted(set(checkpoints))
            or checkpoints[-1] != len(rows) or checkpoints[0] <= 0):
        raise ValueError("invalid horizon or terminal checkpoints")
    if main and (len(rows) != 192 or checkpoints != [176, 192]):
        raise ValueError("main horizon/checkpoints changed")
    if set(forcing) != {"case_id", "rows"} or not isinstance(forcing["case_id"], str):
        raise ValueError("unsupported forcing shape")
    for i, row in enumerate(rows):
        if (set(row) != {"index", "outdoor_c", "internal_kw", "outdoor_halfwidth_K",
                        "internal_halfwidth_kw"} or type(row["index"]) is not int
                or row["index"] != i):
            raise ValueError("forcing order/fields changed")
        o, g, ow, gw = (Fraction(number(row[k])) for k in
                        ("outdoor_c", "internal_kw", "outdoor_halfwidth_K", "internal_halfwidth_kw"))
        if min(ow, gw) < 0:
            raise ValueError("negative uncertainty halfwidth")
        for endpoint in (o-ow, o+ow):
            exact_cop(endpoint, card["cop_source_c"], card["cop_at_supply"])


def cap_at(index, duration, event_cap):
    elapsed = index * Fraction(number(duration))
    return number(event_cap) if 18 <= elapsed < 20 else Decimal(13)


def own_kernel(card, forcing, event_cap):
    """Independent interval induction for the whole declared horizon.

    Inner sets use the worst arithmetic endpoints and outer sets the best;
    the physical continuum of disturbances was removed by the separate corner
    proof.  No numerical feasibility tolerance enters this calculation.
    """
    validate_inputs(card, forcing)
    rows = forcing["rows"]
    h = Fraction(number(card["H_kw_K"]))
    a = decay_enclosure(card["H_kw_K"], card["C_kwh_K"], card["dt_h"])
    terminal = number(card["checkpoint_temperature_c"])
    comfort = number(card["temperature_min_c"]), number(card["temperature_max_c"])
    checkpoints = set(card["checkpoint_indices"])
    result = {kind: [None]*(len(rows)+1) for kind in ("inner", "outer")}
    for kind in result:
        result[kind][-1] = terminal, terminal
    for i in range(len(rows)-1, -1, -1):
        row = rows[i]
        o, g, ow, gw = (Fraction(number(row[key])) for key in
                        ("outdoor_c", "internal_kw", "outdoor_halfwidth_K", "internal_halfwidth_kw"))
        cold_cop = exact_cop(o-ow, card["cop_source_c"], card["cop_at_supply"])
        qmax = maximum_heat(cap_at(i, card["dt_h"], event_cap), cold_cop)
        cold = None if qmax is None else Bounds.rational(o-ow+(g-gw+qmax)/h)
        warm = Bounds.rational(o+ow+(g+gw)/h)
        for kind in result:
            current = None if cold is None else predecessor(result[kind][i+1], a, cold, warm, comfort, kind)
            if current is not None and i in checkpoints:
                current = (terminal, terminal) if current[0] <= terminal <= current[1] else None
            result[kind][i] = current
    result["exp_multiplier_interval"] = positive_exp_enclosure(card["H_kw_K"], card["C_kwh_K"], card["dt_h"])
    return result


def decoded_interval(value):
    if value is None:
        return None
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError("malformed primary temperature interval")
    pair = tuple(number(v) for v in value)
    if pair[0] > pair[1]:
        raise ValueError("reversed primary interval")
    return pair


def inside(interval, value=TWENTY):
    return interval is not None and interval[0] <= value <= interval[1]


def subset(left, right):
    return left is None or (right is not None and right[0] <= left[0] <= left[1] <= right[1])


class Audit:
    def __init__(self):
        self.comparisons = 0
        self.maximum_absolute_difference = ZERO

    def require(self, condition, label):
        self.comparisons += 1
        if not condition:
            raise AssertionError(label)

    def near(self, actual, expected, label, tolerance=COMMAND_TOLERANCE):
        actual = number(actual)
        expected = enclosure(expected)
        difference = max(UP.subtract(actual, expected.lo).copy_abs(),
                         UP.subtract(expected.hi, actual).copy_abs())
        self.maximum_absolute_difference = max(self.maximum_absolute_difference, difference)
        self.require(difference <= tolerance, f"{label}: absolute difference {difference}")


def check_kernel(card, forcing, primary, audit, source_sha256):
    independent = own_kernel(card, forcing, primary["event_cap_kw"])
    audit.require(primary["schema"] == "en04-causal-zone-kernel/1.0.0", "kernel schema")
    audit.require(primary["exp_definition"] == "exp(+H*dt/C)", "exponential coordinate")
    audit.require(primary["source_sha256"] == source_sha256, "kernel implementation pin")
    audit.require(primary["input_sha256"] == {"card": digest(card), "forcing": digest(forcing)}, "kernel semantic input pins")
    actual_exp = decoded_interval(primary["exp_multiplier_interval"])
    expected_exp = independent["exp_multiplier_interval"]
    audit.require(actual_exp is not None and actual_exp[0] <= expected_exp.lo
                  and expected_exp.hi <= actual_exp[1], "primary positive-exp enclosure")
    for kind in ("inner", "outer"):
        primary_layers = primary[kind]
        audit.require(len(primary_layers) == len(forcing["rows"])+1, f"{kind} full layer denominator")
        for index, (actual, own) in enumerate(zip(primary_layers, independent[kind])):
            actual = decoded_interval(actual)
            correct = subset(actual, own) if kind == "inner" else subset(own, actual)
            audit.require(correct, f"{kind} layer {index} independent containment")
            if actual is not None:
                audit.require(number(card["temperature_min_c"]) <= actual[0] <= actual[1]
                              <= number(card["temperature_max_c"]), f"{kind} layer {index} comfort")
                if index in card["checkpoint_indices"]:
                    audit.require(actual == (TWENTY, TWENTY), f"{kind} checkpoint {index}")
        empty = [i for i, value in enumerate(primary_layers) if value is None]
        audit.require(primary["empty_witness"][f"{kind}_first_empty_index"]
                      == (max(empty) if empty else None), f"{kind} empty witness")
        audit.require(primary["initial"][kind] == primary_layers[0], f"{kind} initial mirror")
        audit.require(primary["initial"][f"inside_{kind}"] is inside(decoded_interval(primary_layers[0])),
                      f"{kind} exact initial membership")
    for i, (inner, outer) in enumerate(zip(primary["inner"], primary["outer"])):
        audit.require(subset(decoded_interval(inner), decoded_interval(outer)), f"primary nested bounds {i}")
    feasible = primary["initial"]["inside_inner"]
    excluded = not primary["initial"]["inside_outer"]
    status = "certified_feasible" if feasible else "certified_infeasible" if excluded else "numerically_unresolved"
    audit.require(primary["status"] == status, "exact certificate classification")
    return {"status": status, "layers_per_enclosure": len(primary["inner"]),
            "initial_inside_independent_inner": inside(independent["inner"][0]),
            "initial_inside_independent_outer": inside(independent["outer"][0])}


def check_query(card, forcing, query, audit):
    own = own_kernel(card, forcing, query["event_cap_kw"])
    for kind in ("inner", "outer"):
        actual = decoded_interval(query["initial"][kind])
        audit.require(subset(actual, own[kind][0]) if kind == "inner" else subset(own[kind][0], actual),
                      f"cap query {query['event_cap_kw']} {kind} initial containment")
        audit.require(query["initial"][f"inside_{kind}"] is inside(actual), "query membership mirror")
        witness = query["empty_witness"][f"{kind}_first_empty_index"]
        audit.require((witness is None) == (actual is not None), "query empty witness presence")
        if witness is not None:
            audit.require(type(witness) is int and 0 <= witness < len(forcing["rows"]), "query empty witness index")
    status = ("certified_feasible" if query["initial"]["inside_inner"] else
              "certified_infeasible" if not query["initial"]["inside_outer"] else "numerically_unresolved")
    audit.require(query["status"] == status, "query exact classification")


def check_analysis(card, forcing, analysis, audit, source_sha256):
    audit.require(analysis["schema"] == "en04-causal-zone-analysis/1.0.0", "analysis schema")
    audit.require(analysis["case_id"] == forcing["case_id"], "analysis case identity")
    audit.require(analysis["source_sha256"] == source_sha256, "analysis implementation binding")
    audit.require(analysis["input_sha256"] == {"card": digest(card), "forcing": digest(forcing)}, "analysis input binding")
    audit.require(number(analysis["cap_tolerance_kw"]) == Decimal(".0001"), "registered bracket width")
    reports = {"baseline": check_kernel(card, forcing, analysis["baseline_kernel"], audit, source_sha256)}
    audit.require(number(analysis["baseline_kernel"]["event_cap_kw"]) == 13, "uncapped same-service baseline")
    for name in ("lower_kernel", "capped_kernel"):
        if analysis[name] is not None:
            reports[name] = check_kernel(card, forcing, analysis[name], audit, source_sha256)
    tests = analysis["cap_tests"]
    audit.require(isinstance(tests, list) and 1 <= len(tests) <= 66, "bounded complete query ledger")
    for query in tests:
        check_query(card, forcing, query, audit)
    audit.require(number(tests[0]["event_cap_kw"]) == 13, "first saturation query")
    baseline_status = tests[0]["status"]
    audit.require(tests[0]["initial"] == analysis["baseline_kernel"]["initial"], "baseline query identity")
    if baseline_status != "certified_feasible":
        expected = "full_cap_infeasible" if baseline_status == "certified_infeasible" else "numerically_unresolved"
        audit.require(len(tests) == 1 and analysis["status"] == expected, "retain full-cap negative/unresolved result")
        audit.require(analysis["cap_lower_kw"] is None and analysis["cap_upper_kw"] is None,
                      "no manufactured cap bracket")
        audit.require(analysis["lower_kernel"] is None and analysis["capped_kernel"] is None,
                      "no manufactured feasible kernel")
        return {"status": expected, "kernels": reports, "query_count": len(tests)}

    audit.require(len(tests) >= 2 and number(tests[1]["event_cap_kw"]) == Decimal(".02"), "standby query")
    lower, upper = Fraction(1, 50), Fraction(13)
    lower_query, upper_query = tests[1], tests[0]
    if tests[1]["status"] == "certified_feasible":
        audit.require(analysis["status"] == "standby_feasible" and len(tests) == 2, "standby boundary classification")
        audit.require(number(analysis["cap_lower_kw"]) == number(analysis["cap_upper_kw"]) == Decimal(".02"), "exact standby minimum")
        audit.require(analysis["lower_kernel"] is None, "standby has no artificial infeasible lower kernel")
        upper_query = tests[1]
    else:
        unresolved = tests[1]["status"] == "numerically_unresolved"
        for position, query in enumerate(tests[2:], start=2):
            audit.require(not unresolved, "no queries after numerical stopping")
            midpoint = (lower+upper)/2
            audit.require(Fraction(number(query["event_cap_kw"])) == midpoint, "exact deterministic bisection midpoint")
            if query["status"] == "certified_feasible":
                upper, upper_query = midpoint, query
            elif query["status"] == "certified_infeasible":
                lower, lower_query = midpoint, query
            else:
                unresolved = True
                audit.require(position == len(tests)-1, "retain final unresolved query")
        audit.require(Fraction(number(analysis["cap_lower_kw"])) == lower
                      and Fraction(number(analysis["cap_upper_kw"])) == upper, "final bracket endpoint carries")
        expected = ("numerically_unresolved" if unresolved else
                    "certified_bracket" if upper-lower <= Fraction(1, 10000) else "search_budget_exhausted")
        audit.require(analysis["status"] == expected, "search stopping status")
        if expected == "certified_bracket":
            audit.require(lower_query["status"] == "certified_infeasible"
                          and upper_query["status"] == "certified_feasible", "opposite exact bracket certificates")
            audit.require(analysis["lower_kernel"] is not None, "retain complete final lower kernel")
        if expected == "search_budget_exhausted":
            audit.require(len(tests) == 66, "actual search budget exhausted")
        if analysis["lower_kernel"] is not None:
            audit.require(analysis["lower_kernel"]["initial"] == lower_query["initial"]
                          and Fraction(number(analysis["lower_kernel"]["event_cap_kw"])) == lower,
                          "lower full kernel is final lower query")
    audit.require(analysis["capped_kernel"] is not None
                  and analysis["capped_kernel"]["initial"] == upper_query["initial"]
                  and number(analysis["capped_kernel"]["event_cap_kw"]) == number(upper_query["event_cap_kw"]),
                  "capped full kernel is retained feasible query")
    return {"status": analysis["status"], "kernels": reports, "query_count": len(tests)}


def check_freeze(stage, freeze, audit):
    """A supplied reviewed raw freeze binds source bytes, not their authenticity."""
    files = freeze["files"]
    audit.require(isinstance(files, dict) and 1 <= len(files) <= 30, "bounded frozen inventory")
    for name in ("card.json", "matrix.json", "protocol.json", "causal_zone.py",
                 "study.py", "independent_check.py"):
        audit.require(name in files, f"mandatory frozen source {name}")
    audit.require(files["independent_check.py"] == LOADED_SHA256, "loaded independent checker source")
    stage = Path(stage).resolve()
    for name, expected in files.items():
        path = (stage/name).resolve()
        audit.require(path.is_relative_to(stage) and path.is_file(), "local frozen file inventory path")
        audit.require(path.stat().st_size <= MAX_DOCUMENT_BYTES, "bounded frozen source file")
        audit.require(hashlib.sha256(path.read_bytes()).hexdigest() == expected, f"frozen source bytes {name}")
    return files["causal_zone.py"]


ENERGY_FIELDS = ("electrical_kwh", "useful_heat_kwh", "internal_gain_kwh",
                 "zone_delta_kwh", "envelope_exchange_kwh")
COMPONENT_FIELDS = ("compressor_electrical_kwh", "backup_electrical_kwh", "control_kwh",
                    "active_auxiliary_kwh", "ambient_heat_absorbed_kwh")
PATHS = ("center", "cold_low", "warm_high", "alternating")
ARMS = ("capped", "uncapped")


def realized_forcing(row, path_name):
    o, g, ow, gw = (Fraction(number(row[key])) for key in
                    ("outdoor_c", "internal_kw", "outdoor_halfwidth_K", "internal_halfwidth_kw"))
    if path_name == "center":
        return o, g
    cold = path_name == "cold_low" or path_name == "alternating" and row["index"] % 2 == 0
    return (o-ow, g-gw) if cold else (o+ow, g+gw)


def clamp_bounds(value, low, high):
    value, low, high = map(enclosure, (value, low, high))
    return Bounds(min(max(value.lo, low.lo), high.lo),
                  min(max(value.hi, low.hi), high.hi))


def structural_off(before, passive_equilibrium, next_interval):
    if before[0] != before[1]:
        return False
    t = before[0]
    l, u = next_interval
    return Fraction(t) == passive_equilibrium and l <= t <= u and (t >= TWENTY or t == u)


def check_command(card, forcing_row, command, next_inner, event_cap, path_name, audit):
    index = forcing_row["index"]
    audit.require(type(command["index"]) is int and command["index"] == index, "ordered quarter command")
    o, g = realized_forcing(forcing_row, path_name)
    audit.require(Fraction(number(command["outdoor_c"])) == o
                  and Fraction(number(command["internal_kw"])) == g, "registered current forcing realization")
    cap = cap_at(index, card["dt_h"], event_cap)
    audit.require(number(command["cap_kw"]) == cap, "first-day-only event cap")
    audit.require(number(command["execution_tolerance_c"]) == COMMAND_TOLERANCE, "finite command support gate")
    audit.require(number(command["mathematical_target_temperature_c"]) == TWENTY, "projection preference20")
    t = number(command["temperature_before_c"])
    before = decoded_interval(command["temperature_before_interval_c"])
    audit.require(before is not None and before[0] <= t <= before[1], "raw state in cumulative before enclosure")
    audit.require(Decimal("19.5") <= t <= Decimal("20.5"), "finite carried current comfort")
    if "heat_kw" not in command:
        audit.require(command["status"] == "finite_unresolved" and isinstance(command.get("reason"), str)
                      and bool(command["reason"]), "retained unresolved command cause")
        return False
    q, hp, backup = (Fraction(number(command[key])) for key in ("heat_kw", "hp_heat_kw", "backup_heat_kw"))
    cop = exact_cop(o, card["cop_source_c"], card["cop_at_supply"])
    qmax = maximum_heat(cap, cop)
    audit.require(qmax is not None and 0 <= q <= qmax, "exact finite heat feasibility")
    audit.require(hp == min(q, Fraction(16)) and backup == q-hp and backup <= 6, "HP-first physical split")
    auxiliary = Fraction(1, 50) + (Fraction(1, 5) if q > 0 else 0)
    # This comparison is exact.  A tiny positive heat command pays active
    # auxiliaries; no temperature/energy tolerance changes that branch.
    audit.require(Fraction(number(command["auxiliary_kw"])) == auxiliary, "exact zero-versus-positive auxiliary branch")
    electrical = hp/cop + backup + auxiliary
    flow = q/Fraction("20.9")
    audit.require(electrical <= Fraction(cap) and flow <= 2, "exact finite electrical/flow cap")
    for key, expected in (("compressor_electrical_kw", hp/cop), ("electrical_kw", electrical),
                          ("flow_kg_s", flow), ("ambient_heat_absorbed_kw", hp-hp/cop)):
        audit.near(command[key], Bounds.rational(expected), key)

    a = decay_enclosure(card["H_kw_K"], card["C_kwh_K"], card["dt_h"])
    h, c, dt = (Fraction(number(card[key])) for key in ("H_kw_K", "C_kwh_K", "dt_h"))
    passive_equilibrium = o+g/h
    free = Bounds.rational(passive_equilibrium) + (enclosure(t)-Bounds.rational(passive_equilibrium))*a
    gain = (ONE-a)/Bounds.rational(h)
    # Holding an unchanged temperature has no exponential dependence.  Keep
    # that independent algebraic identity exact instead of introducing interval
    # dependency width around a rigorously known zero (or other constant heat).
    exponential = positive_exp_enclosure(card["H_kw_K"], card["C_kwh_K"], card["dt_h"])
    desired = required_heat_bounds(t, TWENTY, o, g, h, exponential)
    audit.require(next_inner is not None, "executed command has a next viable interval")
    l, u = next_inner
    low = clamp_bounds((enclosure(l)-free)/gain, ZERO, Bounds.rational(qmax))
    high = clamp_bounds((enclosure(u)-free)/gain, ZERO, Bounds.rational(qmax))
    projected = clamp_bounds(desired, low, high)
    audit.near(command["heat_kw"], projected, "causal target20 projection into current reachable/next viable intersection")
    declared_desired = decoded_interval(command["desired_heat_interval_kw"])
    audit.require(declared_desired is not None and declared_desired[0] <= desired.lo
                  and desired.hi <= declared_desired[1], "independent desired-heat enclosure")
    declared_inner = decoded_interval(command["inner_admissible_heat_kw"])
    declared_outer = decoded_interval(command["outer_admissible_heat_kw"])
    inward_lo = max(ZERO, required_heat_bounds(before[0], l, o, g, h, exponential).hi)
    inward_hi = min(Bounds.rational(qmax).lo, required_heat_bounds(before[1], u, o, g, h, exponential).lo)
    outward_lo = max(ZERO, required_heat_bounds(before[1], l, o, g, h, exponential).lo)
    outward_hi = min(Bounds.rational(qmax).hi, required_heat_bounds(before[0], u, o, g, h, exponential).hi)
    own_inner = None if inward_lo > inward_hi else (inward_lo, inward_hi)
    own_outer = None if outward_lo > outward_hi else (outward_lo, outward_hi)
    audit.require(subset(declared_inner, own_inner), "independent inward admissible heat containment")
    audit.require(subset(own_outer, declared_outer), "independent outward admissible heat containment")
    audit.require(subset(declared_inner, declared_outer), "nested finite admissible heat metadata")
    chosen = declared_inner if command["decision"] == "inward_admissible_projection" else declared_outer
    audit.require(command["decision"] in ("inward_admissible_projection", "finite_target_evaluation_only")
                  and chosen is not None and chosen[0] <= number(command["heat_kw"]) <= chosen[1],
                  "finite command chosen from retained interval")
    # A structurally zero passive hold, or a rigorously established no-heat
    # projection, must remain exactly off.  Finite arithmetic cannot manufacture
    # a tiny positive command and an additional .20 kW auxiliary charge here.
    cumulative_free = Bounds.rational(passive_equilibrium) + (Bounds(*before)-Bounds.rational(passive_equilibrium))*a
    exact_passive_hold = structural_off(before, passive_equilibrium, next_inner)
    certain_off_projection = cumulative_free.lo >= max(TWENTY, l) and cumulative_free.hi <= u
    if exact_passive_hold or certain_off_projection:
        audit.require(q == 0, "no phantom positive heat on an exactly off policy branch")

    after_point, envelope_heat = point_transition(t, Bounds.rational(o), Bounds.rational(g),
                                                Bounds.rational(q), card["H_kw_K"], card["C_kwh_K"], card["dt_h"])
    after, _ = point_transition(Bounds(*before), Bounds.rational(o), Bounds.rational(g),
                                Bounds.rational(q), card["H_kw_K"], card["C_kwh_K"], card["dt_h"])
    audit.near(command["temperature_after_c"], after_point, "independent carried RC display endpoint")
    declared_after = decoded_interval(command["next_temperature_interval_c"])
    audit.require(declared_after is not None and declared_after[0] <= after.lo
                  and after.hi <= declared_after[1], "independent endpoint enclosure")
    t_after = number(command["temperature_after_c"])
    audit.require(declared_after[0] <= t_after <= declared_after[1], "raw finite state lies in recorded enclosure")
    exact_membership = l <= declared_after[0] <= declared_after[1] <= u
    audit.require(command["exact_next_inner_membership"] is exact_membership, "exact versus finite-support membership distinction")
    residual = max(ZERO, UP.subtract(l, after.lo), UP.subtract(after.hi, u))
    audit.require(number(command["temperature_residual_c"]) >= residual, "reported target residual encloses independent residual")
    comfort = (Decimal("19.5") <= before[0] <= before[1] <= Decimal("20.5")
               and Decimal("19.5") <= declared_after[0] <= declared_after[1] <= Decimal("20.5"))
    audit.require(command["continuous_comfort_supported"] is comfort, "monotone-quarter continuous comfort")
    zone = c*(Fraction(t_after)-Fraction(t))
    expected_energy = {"electrical_kwh": Bounds.rational(electrical*dt),
                       "useful_heat_kwh": Bounds.rational(q*dt),
                       "internal_gain_kwh": Bounds.rational(g*dt),
                       "zone_delta_kwh": Bounds.rational(zone),
                       "envelope_exchange_kwh": envelope_heat}
    for key, expected in expected_energy.items():
        audit.near(command[key], expected, key)
    balance = (Fraction(number(command["zone_delta_kwh"]))
               - Fraction(number(command["useful_heat_kwh"]))
               - Fraction(number(command["internal_gain_kwh"]))
               - Fraction(number(command["envelope_exchange_kwh"])))
    audit.near(command["balance_residual_kwh"], Bounds.rational(balance), "retained energy balance")
    supported = (comfort and number(command["temperature_residual_c"]) <= COMMAND_TOLERANCE
                 and number(command["balance_residual_kwh"]).copy_abs() <= COMMAND_TOLERANCE)
    audit.require(command["status"] == ("finite_supported" if supported else "finite_unresolved"), "finite command status")
    return supported


def phase_name(index):
    return "pre_event" if index < 72 else "event" if index < 80 else "recovery" if index < 176 else "tail"


def check_rollout(card, forcing, analysis, rollout, audit, source_sha256):
    path_name, arm = rollout["path_name"], rollout["arm"]
    audit.require(path_name in PATHS and arm in ARMS, "registered illustrative path/arm")
    audit.require(rollout["schema"] == "en04-causal-zone-rollout/1.0.0", "rollout schema")
    audit.require(rollout["case_id"] == forcing["case_id"] and rollout["analysis_status"] == analysis["status"], "rollout identity")
    audit.require(rollout["source_sha256"] == source_sha256 and rollout["input_sha256"] == analysis["input_sha256"], "rollout input/source binding")
    audit.require(number(rollout["execution_tolerance_c"]) == COMMAND_TOLERANCE, "rollout numerical support")
    selected = analysis["capped_kernel"] if arm == "capped" else analysis["baseline_kernel"]
    available = selected is not None and selected["status"] == "certified_feasible"
    if not available:
        audit.require(rollout["status"] == "unavailable" and rollout["trace"] == []
                      and rollout["summary"] is None and isinstance(rollout.get("reason"), str)
                      and bool(rollout["reason"]), "retained unavailable policy slot")
        return {"status": "unavailable", "executed_quarters": 0}
    audit.require(rollout["selected_kernel_sha256"] == digest(selected)
                  and number(rollout["event_cap_kw"]) == number(selected["event_cap_kw"]), "selected feasible kernel")
    trace = rollout["trace"]
    audit.require(isinstance(trace, list) and 1 <= len(trace) <= len(forcing["rows"]), "bounded nonempty causal prefix")
    previous = number(card["initial_temperature_c"])
    previous_interval = (previous, previous)
    checkpoints = []
    phases = {name: {field: Fraction(0) for field in ENERGY_FIELDS+COMPONENT_FIELDS}
              for name in ("pre_event", "event", "recovery", "tail")}
    tiny_positive = zero_preference_positive = 0
    tiny_auxiliary = zero_preference_auxiliary = Fraction(0)
    for i, command in enumerate(trace):
        audit.require(number(command["temperature_before_c"]) == previous, "raw state carry, no checkpoint reset")
        audit.require(decoded_interval(command["temperature_before_interval_c"]) == previous_interval,
                      "cumulative enclosure carry, no checkpoint reset")
        supported = check_command(card, forcing["rows"][i], command,
                                  decoded_interval(selected["inner"][i+1]), selected["event_cap_kw"], path_name, audit)
        if not supported:
            audit.require(i == len(trace)-1 and rollout["status"] == "finite_unresolved"
                          and rollout["summary"] is None and isinstance(rollout.get("reason"), str),
                          "retain final unsupported command and partial ledger")
            return {"status": "finite_unresolved", "executed_quarters": len(trace)}
        previous = number(command["temperature_after_c"])
        previous_interval = decoded_interval(command["next_temperature_interval_c"])
        for field in ENERGY_FIELDS:
            phases[phase_name(i)][field] += Fraction(number(command[field]))
        dt = Fraction(number(card["dt_h"]))
        component_values = {"compressor_electrical_kwh": Fraction(number(command["compressor_electrical_kw"]))*dt,
                            "backup_electrical_kwh": Fraction(number(command["backup_heat_kw"]))*dt,
                            "control_kwh": Fraction(".02")*dt,
                            "active_auxiliary_kwh": (Fraction(number(command["auxiliary_kw"]))-Fraction(".02"))*dt,
                            "ambient_heat_absorbed_kwh": Fraction(number(command["ambient_heat_absorbed_kw"]))*dt}
        for field, value in component_values.items():
            phases[phase_name(i)][field] += value
        q = Fraction(number(command["heat_kw"]))
        if 0 < q < Fraction(COMMAND_TOLERANCE):
            tiny_positive += 1
            tiny_auxiliary += component_values["active_auxiliary_kwh"]
        if q > 0 and decoded_interval(command["desired_heat_interval_kw"]) == (ZERO, ZERO):
            zero_preference_positive += 1
            zero_preference_auxiliary += component_values["active_auxiliary_kwh"]
        if i+1 in card["checkpoint_indices"]:
            error = max(abs(Fraction(endpoint)-20) for endpoint in previous_interval)
            checkpoints.append((i+1, previous, previous_interval, error))
    audit.require(len(trace) == len(forcing["rows"]) and rollout["status"] == "finite_supported", "complete supported rollout denominator")
    summary = rollout["summary"]
    audit.near(summary["final_temperature_c"], previous, "raw final state")
    for field in ENERGY_FIELDS:
        total = sum((phases[phase][field] for phase in phases), Fraction(0))
        audit.near(summary[field], Bounds.rational(total), f"summary {field}")
    maximum_temperature = max(number(row["temperature_residual_c"]) for row in trace)
    maximum_balance = max(number(row["balance_residual_kwh"]).copy_abs() for row in trace)
    audit.near(summary["max_temperature_residual_c"], maximum_temperature, "maximum finite temperature residual")
    audit.near(summary["max_energy_balance_residual_kwh"], maximum_balance, "maximum finite energy residual")
    audit.require(summary["continuous_comfort_supported"] is True and summary["exact_mathematical_terminal_claim"] is False,
                  "finite execution does not claim exact mathematical checkpoints")
    audit.require(len(summary["checkpoint_evaluations"]) == len(card["checkpoint_indices"]), "all checkpoint diagnostics")
    for actual, (index, temperature, interval, error) in zip(summary["checkpoint_evaluations"], checkpoints):
        audit.require(actual["index"] == index and type(actual["index"]) is int, "checkpoint index")
        audit.require(number(actual["temperature_c"]) == temperature, "checkpoint raw state")
        audit.require(decoded_interval(actual["temperature_interval_c"]) == interval, "whole checkpoint enclosure")
        audit.near(actual["point_error_c"], Bounds.rational(abs(Fraction(temperature)-20)), "separate checkpoint point error")
        audit.near(actual["error_c"], Bounds.rational(error), "checkpoint error")
        audit.require(actual["within_execution_support"] is (error <= Fraction(COMMAND_TOLERANCE)), "checkpoint finite-support status")
    audit.near(summary["max_checkpoint_error_c"], Bounds.rational(max(e for _, _, _, e in checkpoints)), "maximum checkpoint enclosure error")
    return {"status": "finite_supported", "executed_quarters": len(trace),
            "tiny_positive_heat_commands": tiny_positive,
            "tiny_positive_active_auxiliary_kwh": str(NEAR.divide(Decimal(tiny_auxiliary.numerator), Decimal(tiny_auxiliary.denominator))),
            "zero_point_preference_positive_commands": zero_preference_positive,
            "zero_point_preference_positive_active_auxiliary_kwh": str(NEAR.divide(Decimal(zero_preference_auxiliary.numerator), Decimal(zero_preference_auxiliary.denominator))),
            "phases_kwh": {phase: {field: str(NEAR.divide(Decimal(value.numerator), Decimal(value.denominator)))
                                   for field, value in values.items()} for phase, values in phases.items()}}


def numeric_summary_leaves(value, prefix=()):
    result = {}
    for key, item in value.items():
        if isinstance(item, dict):
            result.update(numeric_summary_leaves(item, prefix+(key,)))
        elif isinstance(item, str):
            try:
                result[".".join(prefix+(key,))] = Fraction(number(item))
            except (ValueError, ArithmeticError):
                pass
    return result


def error_record(exc):
    return {"class": type(exc).__name__, "reason": str(exc)}


def typed_error(error):
    return (isinstance(error, dict) and set(error) == {"class", "reason"}
            and isinstance(error["class"], str) and bool(error["class"])
            and isinstance(error["reason"], str))


def global_failure_report(study, freeze_sha256, study_sha256, exc):
    """A malformed global field cannot erase the scheduled denominators."""
    ids = ["heating-"+regime+"-"+uncertainty for regime in ("mild", "cold", "warm")
           for uncertainty in ("nominal", "box")]
    analyses = study.get("case_analyses", []) if isinstance(study, dict) else []
    slots = study.get("rollouts", []) if isinstance(study, dict) else []
    cases = {row.get("case_id"): row for row in analyses if isinstance(row, dict)}
    lookup = {(row.get("case_id"), row.get("path_name"), row.get("arm")): row
              for row in slots if isinstance(row, dict)}
    return {"schema": "en04-causal-zone-independent-check/1.0.0",
            "status": "retained_verification_errors", "arithmetic_reconstruction_pass": False,
            "all_primary_decisions_and_executions_resolved": False,
            "raw_input_sha256": {"freeze": freeze_sha256, "study": study_sha256},
            "retained_case_count": 6, "retained_slot_count": 48, "retained_pair_count": 24,
            "case_reports": [{"case_id": case_id, "status": "not_verified_after_global_failure",
                              "primary_status": cases.get(case_id, {}).get("status", "missing")}
                             for case_id in ids],
            "slot_reports": [{"slot_id": ":".join((case_id, path, arm)), "status": "not_verified_after_global_failure",
                              "primary_status": lookup.get((case_id, path, arm), {}).get("status", "missing")}
                             for case_id in ids for path in PATHS for arm in ARMS],
            "pair_reports": [{"case_id": case_id, "path_name": path, "status": "not_verified_after_global_failure"}
                             for case_id in ids for path in PATHS],
            "errors": [dict(stage="global_metadata_or_shape", **error_record(exc))],
            "limits": ["All original scientific records remain in the externally pinned first study; no omitted verification is claimed as passed."]}


def check_study(card, matrix, protocol, study, freeze, freeze_sha256, study_sha256, stage):
    """All six cases, 48 slots and 24 pairs survive a local verification failure."""
    audit = Audit()
    source = check_freeze(stage, freeze, audit)
    files = freeze["files"]
    audit.require(study["schema"] == "en04-causal-zone-study/1.0.0"
                  and study["study_id"] == matrix["study_id"] == protocol["study_id"] == "EN04-causal-zone-envelope-v1", "study identities")
    audit.require(study["source_freeze_sha256"] == freeze_sha256
                  and study["source_files_sha256"] == files, "study complete source seal")
    audit.require(study["input_raw_sha256"] == {name: files[name] for name in ("card.json", "matrix.json", "protocol.json")}, "study raw input bindings")
    audit.require(matrix["card_sha256"] == files["card.json"], "matrix/card raw binding")
    audit.require(study["parent_source_refs"] == matrix["parent_source_refs"], "retained parent source references")
    audit.require(study["evidence_class"] == "authored_software_sensitivity"
                  and study["empirical_validation"] is False and study["independent_measured_units"] == 0
                  and study["control_authority"] == "none" and study["energy_optimization_claim"] is False,
                  "scientific qualification boundary")
    audit.require(protocol["event_start_index"] == 72 and protocol["event_end_index_exclusive"] == 80
                  and protocol["event_only_first_day"] is True and protocol["recovery_checkpoint_indices"] == [176, 192]
                  and protocol["outside_event_cap_kw"] == "13", "registered cap/recovery timing")
    cases = matrix["cases"]
    case_ids = ["heating-"+regime+"-"+uncertainty for regime in ("mild", "cold", "warm")
                for uncertainty in ("nominal", "box")]
    audit.require([case["case_id"] for case in cases] == case_ids, "complete ordered six-case matrix")
    for case in cases:
        validate_inputs(card, case["forcing"], main=True)
        audit.require(case["forcing"]["case_id"] == case["case_id"] == case["source_scenario_id"]+"-"+case["uncertainty_id"], "forcing case identity")
        expected_widths = (ZERO, ZERO) if case["uncertainty_id"] == "nominal" else (ONE, Decimal(".2"))
        audit.require(all((number(row["outdoor_halfwidth_K"]), number(row["internal_halfwidth_kw"])) == expected_widths
                          for row in case["forcing"]["rows"]), "registered uncertainty rectangle")
    analyses = study["case_analyses"]
    audit.require(study["scheduled_case_attempts"] == study["attempted_cases"] == len(analyses) == 6
                  and [a["case_id"] for a in analyses] == case_ids, "all six retained case attempts")
    audit.require(study["case_status_counts"] == dict(Counter(a["status"] for a in analyses)), "case status denominator")
    errors, case_reports, raw_analyses = [], [], {}
    for case, wrapper in zip(cases, analyses):
        case_id = case["case_id"]
        try:
            audit.require(wrapper["source_scenario_id"] == case["source_scenario_id"]
                          and wrapper["uncertainty_id"] == case["uncertainty_id"]
                          and wrapper["forcing_sha256"] == digest(case["forcing"]), "case wrapper input identity")
            if wrapper["status"] == "error":
                audit.require(typed_error(wrapper["error"]), "typed retained case error")
                case_reports.append({"case_id": case_id, "status": "retained_primary_error", "error": wrapper["error"]})
            else:
                raw_analyses[case_id] = wrapper["result"]
                audit.require(wrapper["status"] == wrapper["result"]["status"], "analysis status mirror")
                result = check_analysis(card, case["forcing"], wrapper["result"], audit, source)
                case_reports.append(dict(case_id=case_id, **result))
        except Exception as exc:
            failure = dict(case_id=case_id, stage="analysis", **error_record(exc))
            errors.append(failure)
            case_reports.append({"case_id": case_id, "status": "verification_error", "error": failure})

    slots = study["rollouts"]
    identities = [(case_id, path, arm) for case_id in case_ids for path in PATHS for arm in ARMS]
    audit.require(study["scheduled_rollout_slots"] == study["retained_rollout_slots"] == len(slots) == 48, "all 48 retained rollout slots")
    audit.require([(s["case_id"], s["path_name"], s["arm"]) for s in slots] == identities, "complete ordered slot identities")
    audit.require(study["rollout_status_counts"] == dict(Counter(s["status"] for s in slots)), "rollout status denominator")
    audit.require(study["core_rollout_calls"] == 8*sum(a["status"] != "error" for a in analyses), "all scheduled core calls")
    forcing_by_case = {case["case_id"]: case["forcing"] for case in cases}
    slot_reports, raw_slots = [], {}
    for slot, identity in zip(slots, identities):
        case_id, path, arm = identity
        raw_slots[identity] = slot
        try:
            audit.require(slot["slot_id"] == ":".join(identity), "stable slot ID")
            if slot["status"] == "error":
                audit.require(typed_error(slot["error"]), "typed retained rollout error")
                checked = {"status": "retained_primary_error", "error": slot["error"]}
            elif slot["result"] is None:
                audit.require(slot["status"] == "unavailable" and slot.get("reason") == "case_analysis_failed"
                              and case_id not in raw_analyses, "retained unavailable failed-analysis slot")
                checked = {"status": "unavailable", "executed_quarters": 0}
            else:
                audit.require(slot["status"] == slot["result"]["status"], "finite/unavailable status mirror")
                checked = check_rollout(card, forcing_by_case[case_id], raw_analyses[case_id], slot["result"], audit, source)
            slot_reports.append(dict(slot_id=slot["slot_id"], **checked))
        except Exception as exc:
            failure = dict(slot_id=slot["slot_id"], stage="rollout", **error_record(exc))
            errors.append(failure)
            slot_reports.append({"slot_id": slot["slot_id"], "status": "verification_error", "error": failure})

    paired = study["paired_analysis"]
    audit.require(paired["scheduled_pairs"] == len(paired["rows"]) == 24, "all 24 retained pairs")
    pair_reports = []
    for pair, identity in zip(paired["rows"], [(case_id, path) for case_id in case_ids for path in PATHS]):
        case_id, path = identity
        try:
            audit.require((pair["case_id"], pair["path_name"]) == identity, "pair identity")
            left, right = (raw_slots[(case_id, path, arm)] for arm in ARMS)
            audit.require(pair["capped_status"] == left["status"] and pair["uncapped_status"] == right["status"], "pair arm statuses")
            available = left["status"] == right["status"] == "finite_supported"
            audit.require(pair["status"] == ("available" if available else "unavailable"), "pair availability")
            if available:
                x, y = (numeric_summary_leaves(s["result"]["summary"]) for s in (left, right))
                expected = {key: x[key]-y[key] for key in x.keys() & y.keys()}
                differences = pair["capped_minus_uncapped_summary"]
                audit.require(set(differences) == set(expected), "complete paired numeric leaves")
                for key, value in expected.items():
                    audit.near(differences[key], Bounds.rational(value), f"paired capped-minus-uncapped {key}")
            else:
                audit.require(pair["capped_minus_uncapped_summary"] is None, "no manufactured paired result")
            pair_reports.append({"case_id": case_id, "path_name": path, "status": "verified_"+pair["status"]})
        except Exception as exc:
            failure = dict(case_id=case_id, path_name=path, stage="pair", **error_record(exc))
            errors.append(failure)
            pair_reports.append({"case_id": case_id, "path_name": path, "status": "verification_error", "error": failure})

    unresolved = (any(a["status"] in ("error", "numerically_unresolved", "search_budget_exhausted") for a in analyses)
                  or any(s["status"] in ("error", "finite_unresolved") for s in slots))
    expected_unavailable = {a["case_id"] for a in analyses if a["status"] == "full_cap_infeasible"}
    unresolved |= any(s["status"] == "unavailable" and s["case_id"] not in expected_unavailable for s in slots)
    primary_status = ("retained_errors_or_numerically_unresolved" if unresolved else
                      "complete_with_certified_infeasible_cases" if expected_unavailable else "complete_supported")
    audit.require(study["status"] == primary_status, "primary overall negative/unresolved interpretation")
    return {"schema": "en04-causal-zone-independent-check/1.0.0", "study_id": study["study_id"],
            "status": "passed" if not errors and not unresolved else "retained_verification_errors" if errors else "retained_primary_limits",
            "arithmetic_reconstruction_pass": not errors, "all_primary_decisions_and_executions_resolved": not unresolved,
            "raw_input_sha256": {"freeze": freeze_sha256, "study": study_sha256,
                                  "card": files["card.json"], "matrix": files["matrix.json"]},
            "checker_sha256": files["independent_check.py"], "precision": PRECISION,
            "method": "independent directed Decimal110 exp(+x) adjacent-ULP reciprocal and interval induction; no primary imports",
            "comparison_count": audit.comparisons, "maximum_absolute_numeric_difference": str(audit.maximum_absolute_difference),
            "finite_numeric_support": str(COMMAND_TOLERANCE), "certificate_membership_tolerance": "0",
            "retained_case_count": len(case_reports), "retained_slot_count": len(slot_reports), "retained_pair_count": len(pair_reports),
            "case_reports": case_reports, "slot_reports": slot_reports, "pair_reports": pair_reports, "errors": errors,
            "limits": ["Certificates concern only the specified scalar held-input RC model and rectangular disturbances.",
                       "Illustrative path executions are not the robust proof, independent physical units, or an energy optimum.",
                       "Finite commands include conservative cumulative-enclosure buffering; every positive command pays active auxiliaries.",
                       "Displayed heat below1e-40 is never filtered or changed into off; its auxiliary energy is retained.",
                       "Trusted raw seals bind bytes and source declarations, not physical authenticity or operating authority."]}


def self_test():
    checks = 0

    def require(condition):
        nonlocal checks
        if not condition:
            raise AssertionError(f"independent authored fixture {checks+1} failed")
        checks += 1

    # All fixtures below are authored algebra / analytic RC cases, not the
    # registered three weather schedules, cap searches, or captured results.
    a = decay_enclosure(".2", "5", ".25")
    high_precision = Context(prec=160)
    reference = high_precision.exp(Decimal("-.01"))
    require(a.contains(reference))
    require(a.lo < a.hi)
    require(Bounds.rational(Fraction(1, 3)).contains(high_precision.divide(ONE, Decimal(3))))
    require((Bounds.point("-2")*Bounds(Decimal("-3"), Decimal("4"))) == Bounds(Decimal("-8"), Decimal("6")))
    require((Bounds.point("2")-Bounds(Decimal("-3"), Decimal("4"))) == Bounds(Decimal("-2"), Decimal("5")))

    knots = ["-10", "10", "30", "65"]
    cops = ["2.4", "3.4", "4.2", "4.5"]
    require(exact_cop("0", knots, cops) == Fraction(29, 10))
    require(exact_cop("65", knots, cops) == Fraction(9, 2))
    require(maximum_heat(".019", Fraction(12, 5)) is None)
    require(maximum_heat(".02", Fraction(12, 5)) == 0)
    require(maximum_heat(".22", Fraction(12, 5)) == 0)
    require(maximum_heat(".220001", Fraction(12, 5)) == Fraction(24, 10_000_000))
    require(maximum_heat("13", Fraction(12, 5)) == 22)
    require(Fraction(22)/Fraction("20.9") < 2)
    for x in ("-11", "66"):
        try:
            exact_cop(x, knots, cops)
        except ValueError:
            require(True)
        else:
            require(False)
    try:
        exact_cop("0", knots, ["3", "2", "4", "5"])
    except ValueError:
        require(True)
    else:
        require(False)

    half = Bounds.point(".5")
    target = (TWENTY, TWENTY)
    # forall observed disturbance exists heat: f0=.5*T+b, b in[9,10],
    # q in[0,2], gain .5.  Initial20 works with q in[0,2], whereas no
    # single pre-observation q can make both endpoint disturbances reach20.
    require(predecessor(target, half, Bounds.point("20"), Bounds.point("20")) == target)
    q_cold = (Fraction(20)-Fraction(1, 2)*20-9)/Fraction(1, 2)
    q_warm = (Fraction(20)-Fraction(1, 2)*20-10)/Fraction(1, 2)
    require(q_cold == 2 and q_warm == 0)
    require(max(q_cold, q_warm) > min(q_cold, q_warm))
    # No heating cap can undo an already too-warm no-heat endpoint.
    impossible = predecessor(target, half, Bounds.point("30"), Bounds.point("20.2"))
    require(impossible is not None and not impossible[0] <= TWENTY <= impossible[1])
    require(predecessor(None, half, Bounds.point(20), Bounds.point(20)) is None)
    # Same equations at zero heat: exact constant equilibrium has zero net
    # temperature/storage change and nonzero, cancelling energy channels.
    endpoint, envelope = point_transition("20", "0", "1", "3", ".2", "5", ".25")
    require(endpoint.contains(TWENTY))
    require(envelope.contains(Decimal("-1")))
    # Near an exact admissible boundary, preserve exponential correlation until
    # Fraction extrema are converted once.  Earlier generic interval arithmetic
    # added spurious width at about1e-108 and could reject a sound endpoint.
    upper = Context(prec=160).add(Decimal("19.8"), Decimal("1e-60"))
    exp = positive_exp_enclosure(".2", "5", ".25")
    heat = required_heat_bounds("19.8", upper, Fraction("14.8"), Fraction(1), Fraction(".2"), exp)
    finite_heat = Context(prec=80, rounding=ROUND_FLOOR).plus(heat.lo)
    boundary, _ = point_transition("19.8", "14.8", "1", finite_heat, ".2", "5", ".25")
    require(boundary.hi <= upper)
    require(structural_off((Decimal("19.8"), Decimal("19.8")), Fraction("19.8"),
                           (Decimal("19.5"), Decimal("19.8"))))
    require(not structural_off((Decimal("19.8"), upper), Fraction("19.8"),
                               (Decimal("19.5"), Decimal("19.8"))))
    authored_card = dict(EXPECTED_CARD, checkpoint_indices=[2])
    authored_forcing = {"case_id": "authored-two-quarter-constant",
                        "rows": [{"index": i, "outdoor_c": "0", "internal_kw": "1",
                                  "outdoor_halfwidth_K": "0", "internal_halfwidth_kw": "0"}
                                 for i in range(2)]}
    fixture_kernel = own_kernel(authored_card, authored_forcing, "13")
    require(inside(fixture_kernel["inner"][0]))
    require(inside(fixture_kernel["outer"][0]))
    require(fixture_kernel["inner"][-1] == (TWENTY, TWENTY))
    retained = global_failure_report({}, "0"*64, "1"*64, AssertionError("authored malformed metadata"))
    require(len(retained["case_reports"]) == 6 and len(retained["slot_reports"]) == 48
            and len(retained["pair_reports"]) == 24 and not retained["arithmetic_reconstruction_pass"])
    require(strict_json(b'{"authored":true}') == {"authored": True})
    for raw in (b'{"x":1,"x":2}', b'{"x":NaN}'):
        try:
            strict_json(raw)
        except ValueError:
            require(True)
        else:
            require(False)
    # Precision and rounding of the caller cannot alter any private operation.
    import decimal
    previous = decimal.getcontext().copy()
    try:
        decimal.getcontext().prec = 6
        decimal.getcontext().rounding = ROUND_CEILING
        require(decay_enclosure(".2", "5", ".25") == a)
    finally:
        decimal.setcontext(previous)
    return {"status": "passed", "authored_checks": checks,
            "registered_matrix_loaded": False, "precision": PRECISION,
            "method": "directed Decimal exp(+x) adjacent-ULP reciprocal; independent recurrence"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--self-test", action="store_true")
    mode.add_argument("--capture", action="store_true")
    mode.add_argument("--check", action="store_true")
    here = Path(__file__).resolve().parent
    parser.add_argument("--freeze", type=Path, default=here/"freeze.json")
    parser.add_argument("--study", type=Path, default=here/"results/study.json.gz")
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    parser.add_argument("--out", type=Path, default=here/"results/independent.json")
    args = parser.parse_args(argv)
    try:
        if args.self_test:
            if args.freeze_sha256 is not None or args.study_sha256 is not None:
                raise ValueError("authored self-test does not use a study seal")
            print(json.dumps(self_test(), sort_keys=True, allow_nan=False))
            return 0
        if args.capture and args.out.exists():
            raise ValueError("first independent result already exists")
        if args.check and not args.out.is_file():
            raise ValueError("first independent result missing")
        stage = args.freeze.resolve().parent
        freeze = checked_document(args.freeze, args.freeze_sha256)
        card, matrix, protocol = (checked_document(stage/name, freeze["files"][name])
                                  for name in ("card.json", "matrix.json", "protocol.json"))
        study = checked_document(args.study, args.study_sha256)
        try:
            report = check_study(card, matrix, protocol, study, freeze,
                                 args.freeze_sha256, args.study_sha256, stage)
        except Exception as exc:
            report = global_failure_report(study, args.freeze_sha256, args.study_sha256, exc)
        encoded = (json.dumps(report, sort_keys=True, indent=2, allow_nan=False)+"\n").encode()
        if args.capture:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("xb") as stream:
                stream.write(encoded)
        elif args.out.read_bytes() != encoded:
            raise AssertionError("read-only independent reconstruction differs from retained first report")
        sys.stdout.buffer.write(encoded)
        return 0 if report["status"] == "passed" else 1
    except Exception as exc:
        print(json.dumps({"status": "independent_input_or_verification_error", "error": error_record(exc)},
                         sort_keys=True, allow_nan=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
