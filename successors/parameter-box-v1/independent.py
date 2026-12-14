"""Separate tape summation and four-corner convex residual reconstruction."""
from fractions import Fraction as Q


def tape(period, duty, horizon):
    period, duty, horizon = map(Q, [period, duty, horizon])
    if min(period, horizon) <= 0 or not 0 < duty < 1:
        raise ValueError('secondary source tape domain')
    time, on, total, holds = Q(0), True, Q(0), 0
    while time < horizon:
        end = min(horizon, time+period*(duty if on else 1-duty))
        if on:
            total += end-time
        time, on, holds = end, not on, holds+1
        if holds > 4096:
            raise ValueError('secondary source tape cap')
    return total, holds


def frontier(H, low, high, air, amplitude, forcing_max, D):
    H, low, high, air, amplitude, forcing_max, D = map(Q, [H, low, high, air, amplitude, forcing_max, D])
    M = max(abs(T-weather) for T in [low, high] for weather in [air-amplitude, air+amplitude])
    W = H*M
    return {'weather_comfort_separation_upper_K': M, 'conductive_heat_bound_kw': W,
        'capacitance_frontier_coefficient_kw': D+forcing_max+W, 'conductance_frontier_coefficient_kw': W,
        'closed_capacitance_only_radius': D/(D+forcing_max+W), 'closed_conductance_only_radius': D/W,
        'closed_common_relative_radius': D/(D+forcing_max+2*W)}


def classify(H, C, low, high, air, mean_forcing, forcing_max, D, bounds, c, h, failed):
    H, C, low, high, air, mean_forcing, forcing_max, c, h = map(Q, [H, C, low, high, air, mean_forcing, forcing_max, c, h])
    if not 0 <= c < 1 or not 0 <= h < 1 or min(H, C) <= 0:
        raise ValueError('secondary positive parameter box')
    if failed:
        return {'status': 'REFUTED_BY_NOMINAL_MEMBER', 'residual_upper_kw': None, 'frontier_slack_kw': None, 'mean_witness': None}
    D = Q(D)
    M = Q(bounds['weather_comfort_separation_upper_K'])
    residual = max(H*abs(rH/rC-1)*M+abs(1/rC-1)*forcing_max for rC in [1-c, 1+c] for rH in [1-h, 1+h])
    slack = (D-residual)*(1-c)
    witnesses = []
    for ratio in [1-h, 1+h]:
        mean = (air*H*ratio+mean_forcing)/(H*ratio)
        if mean < low or mean > high:
            witnesses.append({'capacitance_kwh_K': C, 'conductance_kw_K': H*ratio, 'conductance_ratio': ratio,
                'periodic_mean_temperature_c': mean, 'side': 'LOWER' if mean < low else 'UPPER',
                'strict_mean_margin_K': max(low-mean, mean-high), 'finite_violation_time_identified': False})
    if residual <= D:
        if witnesses:
            raise ValueError('contradictory comfort and periodic-mean proofs')
        status, witness = 'CERTIFIED_ALL_CONSTANT_PARAMETER_MEMBERS', None
    elif witnesses:
        status, witness = 'REFUTED_BY_PERIODIC_MEAN', witnesses[0]
    else:
        status, witness = 'PARAMETER_BOX_UNRESOLVED', None
    return {'status': status, 'residual_upper_kw': residual, 'frontier_slack_kw': slack, 'mean_witness': witness}
