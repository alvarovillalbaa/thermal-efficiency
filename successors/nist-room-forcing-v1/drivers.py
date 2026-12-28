"""Construct forecasts from rows completed before the forecast origin."""

from datetime import datetime, timedelta
from fractions import Fraction as Q
from typing import NamedTuple

from observations import HOUR, require

CHANNELS = ("outdoor_degC", "power_kW", "duct_difference_K")


class Drivers(NamedTuple):
    outdoor: Q
    power: Q
    duct: Q


class Profile(NamedTuple):
    values: Drivers
    completed_at: datetime
    count: int


def values(edge):
    return Drivers(edge.outdoor, edge.power, edge.duct)


def profiles(edges, stamps, days):
    offsets = [timedelta(days=i) for i in range(1, days + 1)]
    result = {}
    for stamp in stamps:
        history = [stamp - d for d in offsets if stamp - d in edges]
        if history:
            samples = [values(edges[t]) for t in history]
            result[stamp] = Profile(Drivers(*(sum(x) / len(x) for x in zip(*samples, strict=True))),
                                    max(history) + HOUR, len(history))
    return result


def history_forecast(origin, current, horizon, past):
    estimates = [current]
    available = []
    for step in range(1, horizon):
        profile = past.get(origin + HOUR * step)
        if profile is None:
            estimates.append(current)
        else:
            require(profile.completed_at <= origin, "each history row is complete by issue")
            estimates.append(profile.values)
        available.append(None if profile is None else profile.completed_at)
    return estimates, available


def blend(current, profile, weights):
    return Drivers(*(prior + a * (now - prior) for now, prior, a in zip(current, profile, weights, strict=True)))


def fit_decay(windows, past, grid, horizon):
    # One quadratic in the origin weight for each channel and lead.
    moments = [[[Q(0), Q(0), Q(0)] for _ in CHANNELS] for _ in range(1, horizon)]
    for window in windows:
        current = values(window.edges[0])
        reference, _ = history_forecast(window.origin, current, horizon, past)
        for lead, (edge, profile) in enumerate(zip(window.edges[1:], reference[1:], strict=True)):
            for k, (now, normal, measured) in enumerate(zip(current, profile, values(edge), strict=True)):
                variability, residual = now - normal, measured - normal
                row = moments[lead][k]
                row[0] += variability**2
                row[1] += variability * residual
                row[2] += residual**2
    return select(moments, grid, horizon)


def select(moments, grid, horizon):
    chosen = {}
    for k, channel in enumerate(CHANNELS):
        losses = {}
        for rho in grid:
            losses[str(rho)] = sum(
                a * rho**(2 * lead) - 2 * b * rho**lead + c
                for lead, (a, b, c) in enumerate((group[k] for group in moments), 1)
            )
        optimum = min(grid, key=lambda rho: (losses[str(rho)], -rho))
        chosen[channel] = {"rho": optimum, "training_SSE": losses,
                           "training_later_leads": horizon - 1}
    return chosen


def audit_decay(windows, past, grid, selected, horizon):
    # Recover the exact quadratic from losses at three weights.
    sampled = [[[Q(0), Q(0), Q(0)] for _ in CHANNELS] for _ in range(1, horizon)]
    half = Q(1, 2)
    for window in windows:
        current = values(window.edges[0])
        for step, edge in enumerate(window.edges[1:], 1):
            saved = past.get(window.origin + HOUR * step)
            shaped = current if saved is None else saved.values
            for k, (known, trend, truth) in enumerate(zip(current, shaped, values(edge), strict=True)):
                row = sampled[step - 1][k]
                row[0] += (trend - truth)**2
                row[1] += ((trend + known) * half - truth)**2
                row[2] += (known - truth)**2
    for k, channel in enumerate(CHANNELS):
        result = selected[channel]
        for rho in grid:
            check = Q(0)
            for step, (zero, middle, one) in enumerate((row[k] for row in sampled), 1):
                w = rho**step
                quadratic = 2 * (one + zero - 2 * middle)
                check += zero + (one - zero - quadratic) * w + quadratic * w * w
            require(check == result["training_SSE"][str(rho)], "independent exact training loss grid")
        winner = result["rho"]
        require(all((result["training_SSE"][str(winner)], -winner) <=
                    (result["training_SSE"][str(rho)], -rho) for rho in grid), "optimum on registered grid")
