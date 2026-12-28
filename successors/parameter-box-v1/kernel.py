"""Exact closed residual frontier and periodic-mean exclusions."""
from fractions import Fraction as Q


def on_time(period, duty, horizon):
    period, duty, horizon = map(Q, [period, duty, horizon])
    if period <= 0 or horizon <= 0 or not 0 < duty < 1:
        raise ValueError('positive tape/interior duty')
    full = horizon//period
    remainder = horizon-full*period
    return full*period*duty+min(remainder, period*duty)


def frontier(H, low, high, air, amplitude, forcing_max, D):
    H, low, high, air, amplitude, forcing_max, D = map(Q, [H, low, high, air, amplitude, forcing_max, D])
    if H <= 0 or low >= high or min(amplitude, forcing_max, D) < 0:
        raise ValueError('positive plant/comfort/source budget')
    M = max(abs(air-amplitude-high), abs(air+amplitude-low))
    W = H*M
    aC, aH = forcing_max+W+D, W
    if aC <= 0 or aH <= 0:
        raise ValueError('nondegenerate frontier')
    return {'weather_comfort_separation_upper_K': M, 'conductive_heat_bound_kw': W,
        'capacitance_frontier_coefficient_kw': aC, 'conductance_frontier_coefficient_kw': aH,
        'closed_capacitance_only_radius': D/aC, 'closed_conductance_only_radius': D/aH,
        'closed_common_relative_radius': D/(aC+aH)}


def classify(H, C, low, high, air, mean_forcing, D, bounds, c, h, nominal_failure):
    H, C, low, high, air, mean_forcing, c, h = map(Q, [H, C, low, high, air, mean_forcing, c, h])
    if min(H, C) <= 0 or low >= high or not 0 <= c < 1 or not 0 <= h < 1:
        raise ValueError('positive constant-parameter box')
    if nominal_failure:
        return {'status': 'REFUTED_BY_NOMINAL_MEMBER', 'residual_upper_kw': None, 'frontier_slack_kw': None, 'mean_witness': None}
    D = Q(D)
    W = Q(bounds['conductive_heat_bound_kw'])
    aC, aH = Q(bounds['capacitance_frontier_coefficient_kw']), Q(bounds['conductance_frontier_coefficient_kw'])
    slack = D-aC*c-aH*h
    residual = (c*(aC-D)+h*aH)/(1-c)
    if slack >= 0:
        return {'status': 'CERTIFIED_ALL_CONSTANT_PARAMETER_MEMBERS', 'residual_upper_kw': residual,
            'frontier_slack_kw': slack, 'mean_witness': None}
    for ratio in [1-h, 1+h]:
        U = H*ratio
        mean = air+mean_forcing/U
        if mean < low or mean > high:
            return {'status': 'REFUTED_BY_PERIODIC_MEAN', 'residual_upper_kw': residual, 'frontier_slack_kw': slack,
                'mean_witness': {'capacitance_kwh_K': C, 'conductance_kw_K': U, 'conductance_ratio': ratio,
                    'periodic_mean_temperature_c': mean, 'side': 'LOWER' if mean < low else 'UPPER',
                    'strict_mean_margin_K': low-mean if mean < low else mean-high,
                    'finite_violation_time_identified': False}}
    return {'status': 'PARAMETER_BOX_UNRESOLVED', 'residual_upper_kw': residual, 'frontier_slack_kw': slack, 'mean_witness': None}
