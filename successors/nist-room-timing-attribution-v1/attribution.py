"""Exact timing-factor and sample-composition decompositions."""

from collections import defaultdict
from fractions import Fraction as Q
from typing import NamedTuple


FACTORS = ("weather", "hvac", "coefficients")
FEATURES = ("external_gradient_K", "power_kW", "supply_minus_return_K")


class Endpoint(NamedTuple):
    month: int
    regime: str
    errors: tuple


def errors(residual, delayed, latest, cards):
    values = []
    for card in cards:
        base = residual + card["intercept_K"]
        coeff = card["coefficients"]
        base += sum(coeff[key] * delayed[key] for key in FEATURES)
        outdoor, power, duct = (coeff[key] * (latest[key] - delayed[key]) for key in FEATURES)
        equipment = power + duct
        values.extend((base, base + outdoor, base + equipment, base + outdoor + equipment))
    return tuple(values)


def power_regime(delayed, latest, threshold):
    return "_to_".join("low" if state["power_kW"] <= threshold else "high" for state in (delayed, latest))


def contributions(losses):
    weights = (Q(1, 3), Q(1, 6), Q(1, 3))
    values = {
        factor: sum(weights[i.bit_count()] * (losses[i | bit] - v)
                    for i, v in enumerate(losses) if not i & bit)
        for bit, factor in zip((1, 2, 4), FACTORS, strict=True)
    }
    if sum(values.values()) != losses[-1] - losses[0]:
        raise ValueError("exact factorial attribution closure")
    return values


def summarize(rows):
    absolute = [sum(map(abs, values)) / len(rows) for values in zip(*(r.errors for r in rows), strict=True)]
    return {"issues": len(rows), "factorial_MAE_K": absolute, "total_K": absolute[7] - absolute[0],
            "contributions_K": contributions(absolute)}


def stratum_totals(rows, by_month):
    strata = defaultdict(list)
    for month, regime, scores in rows:
        key = f"{month:02d}/{regime}" if by_month else regime
        strata[key].append(abs(scores[7]) - abs(scores[0]))
    return {key: (len(values), sum(values)) for key, values in strata.items()}


def composition(older, newer, minimum, by_month):
    a, b = (stratum_totals(rows, by_month) for rows in (older, newer))
    totals = len(older), len(newer)
    fields = ("frequency_shift_K", "within_stratum_shift_K", "lower_support_shift_K")
    groups = {}
    for key in sorted(a.keys() | b.keys()):
        (n, v), (m, w) = a.get(key, (0, Q(0))), b.get(key, (0, Q(0)))
        p0, p1 = Q(n, totals[0]), Q(m, totals[1])
        d0, d1 = (v / n if n else None), (w / m if m else None)
        left = right = other = Q(0)
        covered = min(n, m) >= minimum
        if covered:
            left = (p1 - p0) * (d0 + d1) / 2
            right = (p0 + p1) * (d1 - d0) / 2
        else:
            other = w / totals[1] - v / totals[0]
        groups[key] = {"issues": (n, m), "total_paired_error_difference_K": (v, w), "supported": covered,
                       **dict(zip(fields, (left, right, other), strict=True))}
    summary = {k: sum(r[k] for r in groups.values()) for k in fields}
    difference = sum(w for _, w in b.values()) / totals[1] - sum(v for _, v in a.values()) / totals[0]
    if sum(summary.values()) != difference:
        raise ValueError("exact composition closure")
    supported = [sum(group["issues"][i] for group in groups.values() if group["supported"]) for i in (0, 1)]
    return {"cells": groups, "total_issues": totals, "supported_issues": supported, "total_shift_K": difference,
            **summary}
