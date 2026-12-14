"""Feasibility of the rounded three-variable heating ledger."""

from fractions import Fraction as Q
from itertools import product


def inequalities(box):
    (cl, cu), (al, au), (_, bu), (pl, pu), (fl, fu), (sl, su) = (
        box[key] for key in ("compressor_kWh", "auxiliary_kWh", "blower_kWh",
                             "compressor_COP", "compressor_heat_fraction", "system_COP")
    )
    rows = [
        ((-1, 0, 0), -cl), ((1, 0, 0), cu),
        ((0, -1, 0), -al), ((0, 1, 0), au),
        ((pl, 0, -1), 0), ((-pu, 0, 1), 0),
    ]
    factor = su / (su - 1)
    lower_heat = ((0, 1, 1), (0, 0, 1 / fu), (sl, sl, 0), (-factor, 0, factor))
    upper_heat = (((0, 1, 1), bu), ((0, 0, 1 / fl), 0))
    rows.extend(
        (tuple(a - b for a, b in zip(lower, upper, strict=True)), constant)
        for lower in lower_heat for upper, constant in upper_heat
    )
    return rows


def solve(rows):
    n = len(rows)
    system = [
        (tuple(map(Q, line)), Q(rhs), {i: Q(1)}) for i, (line, rhs) in enumerate(rows)
    ]
    stages = []
    for k in (2, 1, 0):
        stages.append(system)
        positive = [entry for entry in system if entry[0][k] > 0]
        negative = [entry for entry in system if entry[0][k] < 0]
        unique = {}
        for line, rhs, proof in system:
            if line[k] == 0 and (line[:k] not in unique or rhs < unique[line[:k]][0]):
                unique[line[:k]] = rhs, proof
        for (c, a, positive_proof), (d, b, negative_proof) in product(positive, negative):
            u, v = -d[k], c[k]
            coeff = tuple(u * ci + v * di for ci, di in zip(c[:k], d[:k], strict=True))
            scale = next((abs(x) for x in coeff if x), Q(1))
            coeff = tuple(x / scale for x in coeff)
            rhs = (u * a + v * b) / scale
            known = unique.get(coeff)
            if known is None or known[0] > rhs:
                weights = {
                    idx: (u * positive_proof.get(idx, 0) + v * negative_proof.get(idx, 0)) / scale
                    for idx in positive_proof.keys() | negative_proof.keys()
                }
                unique[coeff] = rhs, weights
        system = [(line, rhs, proof) for line, (rhs, proof) in unique.items()]
        for line, rhs, proof in system:
            if not any(line) and rhs < 0:
                return {"exclusion_weights": [[i, str(proof[i])] for i in sorted(proof)]}

    point = []
    for k, stage in enumerate(reversed(stages)):
        upper, lower = [], []
        for line, rhs, _ in stage:
            if line[k]:
                residual = rhs - sum(a * x for a, x in zip(line[:k], point, strict=True))
                (upper if line[k] > 0 else lower).append(residual / line[k])
        a, b = max(lower), min(upper)
        if a > b:
            raise ValueError(f"{n} input inequalities yielded no attaining witness")
        point.append((a + b) / 2)
    return {"projected_witness": point}


def reconstruction(box):
    out = solve(inequalities(box))
    if "exclusion_weights" in out:
        return out | {"status": "incompatible"}
    c, a, heat = out["projected_witness"]
    _, fu = box["compressor_heat_fraction"]
    sl, su = box["system_COP"]
    total = max(heat + a, heat / fu, sl * (c + a), su * (heat - c) / (su - 1))
    blower = total - heat - a
    aux_only_blower = max(Q(0), total / su - c - a)
    return {
        "status": "compatible",
        "ledger_witness": list(map(str, (c, a, heat, blower, aux_only_blower))),
    }


def limits(values):
    return [str(min(values)), str(max(values))]


def classify(values, threshold):
    a, b = map(Q, values)
    return "above_or_equal" if a >= threshold else "below" if b < threshold else "overlaps"


def defrost_boundary(box, plan):
    cl, cu = box["compressor_kWh"]
    al, au = box["auxiliary_kWh"]
    _, bu = box["blower_kWh"]
    dl, du = box["defrost_kWh"]
    sl, su = box["system_COP"]
    endpoints = list(product((cl + al, cu + au + bu), (dl, du), (sl, su)))
    target = Q(plan["diagnostic_COP_floor"])
    declared = limits([sl, su])
    credits = {}
    for token in plan["defrost_heat_credit_kWh_per_electrical_kWh"]:
        credit = Q(token)
        band = limits([(s * e + credit * d) / (e + d) for e, d, s in endpoints])
        credits[token] = {"COP_range": band, "classification": classify(band, target)}
    return {
        "published_system_COP_range": declared,
        "without_defrost": classify(declared, target),
        "credits": credits,
        "signed_heat_needed_to_reach_floor_kWh": limits([target * (e + d) - s * e for e, d, s in endpoints]),
        "credit_per_defrost_electrical_kWh_to_reach_floor": limits(
            [target + (target - s) * e / d for e, d, s in endpoints]
        ),
    }
