"""Verify exact exclusions, heating ledgers and defrost sensitivity bounds."""

from fractions import Fraction as Q
from itertools import product

from ledger import inequalities


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def audit_ledger(box, report):
    if report["status"] == "incompatible":
        rows = inequalities(box)
        combined = [Q(0)] * 4
        for index, value in report["exclusion_weights"]:
            weight = Q(value)
            need(0 <= index < len(rows) and weight >= 0, "valid relaxation multiplier")
            coefficients, bound = rows[index]
            for col, term in enumerate((*coefficients, bound)):
                combined[col] += weight * term
        need(combined[:3] == [0, 0, 0] and combined[3] < 0, "weighted contradiction")
        return
    need(report["status"] == "compatible", "admitted reconstruction status")
    c, a, heat, total_blower, aux_only_blower = map(Q, report["ledger_witness"])
    need(0 <= aux_only_blower <= total_blower <= box["blower_kWh"][1], "complete nonoverlapping blower ledger")
    useful, electricity = heat + a + total_blower, c + a + aux_only_blower
    for key, candidate in (
        ("compressor_kWh", c), ("auxiliary_kWh", a), ("compressor_COP", heat / c),
        ("system_COP", useful / electricity), ("compressor_heat_fraction", heat / useful),
    ):
        lo, hi = box[key]
        need(lo <= candidate <= hi, f"witness lies within {key} reading")


def check_band(values, stored):
    lo, hi = map(Q, stored)
    need(all(lo <= v <= hi for v in values) and lo in values and hi in values, "sharp box limits")


def label(band, target):
    lo, hi = map(Q, band)
    return "above_or_equal" if lo >= target else "overlaps" if hi >= target else "below"


def audit_boundary(box, plan, report):
    target = Q(plan["diagnostic_COP_floor"])
    check_band(box["system_COP"], report["published_system_COP_range"])
    need(report["without_defrost"] == label(report["published_system_COP_range"], target), "original COP decision")
    triples = [
        (c + a + b, d, p)
        for c, a, b, d, p in product(box["compressor_kWh"], box["auxiliary_kWh"], (0, box["blower_kWh"][1]),
                                    box["defrost_kWh"], box["system_COP"])
    ]
    need(set(report["credits"]) == set(plan["defrost_heat_credit_kWh_per_electrical_kWh"]), "complete credit roster")
    for token, decision in report["credits"].items():
        credit = Q(token)
        cop = [s - d * (s - credit) / (e + d) for e, d, s in triples]
        check_band(cop, decision["COP_range"])
        need(decision["classification"] == label(decision["COP_range"], target), "adjusted COP decision")
    heat = [target * d - (s - target) * e for e, d, s in triples]
    check_band(heat, report["signed_heat_needed_to_reach_floor_kWh"])
    check_band([q / d for q, (_, d, _) in zip(heat, triples, strict=True)],
               report["credit_per_defrost_electrical_kWh_to_reach_floor"])
    return len(triples)


def audit(plan, inputs, marker, report):
    need(all(report[k] == v for k, v in marker.items()), "original study metadata")
    corners = compatible = excluded = missing = 0
    for (row, box), site in zip(inputs, report["sites"], strict=True):
        need(site["site"] == int(row["site"]) and site["hours"] == int(row["hours"])
             and site["source_defrost_time_pct"] == row["defrost_time_pct"], "unaltered site metadata")
        if site["site"] in plan["missing_system_data_sites"]:
            need(site["status"] == "incomplete_fuel_measurement" and "defrost_boundary" not in site,
                 "gas site does not enter electricity-only calculations")
            missing += 1
        else:
            need(site["status"] == "all_electric", "reported all-electric site")
            audit_ledger(box, site["heating_ledger"])
            compatible += site["heating_ledger"]["status"] == "compatible"
            excluded += site["heating_ledger"]["status"] == "incompatible"
            corners += audit_boundary(box, plan, site["defrost_boundary"])
    return {
        "status": "PASS", "compatible_ledgers": compatible, "excluded_ledgers": excluded,
        "missing_fuel_records": missing, "independent_boundary_corners": corners,
    }
