"""Cyclic dwell, periodic RC endpoints and constructive contraction bounds."""
from fractions import Fraction as Q
import record


def interval_add(a, b):
    return (a[0]+b[0], a[1]+b[1])


def interval_mul(a, b):
    v = [x*y for x in a for y in b]
    return (min(v), max(v))


def cyclic_dwell(holds, min_on, min_off):
    if min(min_on, min_off) <= 0 or not holds or holds[0][0] != 0 or holds[0][2] is not True:
        raise ValueError('positive dwell and on-start complete tape')
    for i, (left, right, on) in enumerate(holds):
        if type(on) is not bool or right <= left or i and (left != holds[i-1][1] or on == holds[i-1][2]):
            raise ValueError('positive alternating complete tape')
    runs = [(right-left, on) for left, right, on in holds]
    constant = len(runs) == 1
    first = None if constant else runs[0][0]
    seam = 'CONSTANT_ON' if constant else 'ON_AFTER_OFF'
    if not constant and runs[-1][1] == runs[0][1]:
        runs = [(runs[-1][0]+runs[0][0], True)]+runs[1:-1]
        seam = 'MERGED_ON_RUN'
    on_min = None if constant else min(t for t, on in runs if on)
    off_min = None if constant else min(t for t, on in runs if not on)
    initial_ok = first is None or first >= min_on
    on_ok = on_min is None or on_min >= min_on
    off_ok = off_min is None or off_min >= min_off
    return {'seam_kind': seam, 'initial_on_duration_h': first, 'cyclic_min_on_h': on_min,
        'cyclic_min_off_h': off_min, 'cyclic_run_count': 0 if constant else len(runs),
        'initial_on_dwell_ok': initial_ok, 'cyclic_on_dwell_ok': on_ok, 'cyclic_off_dwell_ok': off_ok,
        'repeat_dwell_status': 'CERTIFIED_REPEAT_DWELL' if initial_ok and on_ok and off_ok else 'REFUTED_REPEAT_DWELL'}


def path(holds, tau, target, base, span):
    lib = record.arithmetic()
    horizon = holds[-1][1]
    if not 0 < horizon/tau <= 2:
        raise ValueError('inherited exponential domain')
    nominal, nodes = [target, target], [(Q(0), (target, target))]
    for left, right, on in holds:
        nominal = lib.step(nominal, base+span*on, right-left, tau)
        nodes.append((right, tuple(nominal)))
    alpha = tuple(lib.decay(horizon/tau))
    denominator = (1-alpha[1], 1-alpha[0])
    if denominator[0] <= 0:
        raise ValueError('strict contraction')
    center = interval_mul((nominal[0]-target, nominal[1]-target), (1/denominator[1], 1/denominator[0]))
    closed = [(t, tuple(lib.out(interval_add(value, interval_mul(tuple(lib.decay(t/tau)), center))))) for t, value in nodes]
    return {'contraction': alpha, 'closing_center_offset_K': center, 'closed_base_nodes': closed,
        'closed_base_min_c': (min(v[0] for t, v in closed), min(v[1] for t, v in closed)),
        'closed_base_max_c': (max(v[0] for t, v in closed), max(v[1] for t, v in closed))}


def limit_status(path, radius, comfort):
    low = (path['closed_base_min_c'][0]-radius[1], path['closed_base_min_c'][1]-radius[0])
    high = (path['closed_base_max_c'][0]+radius[0], path['closed_base_max_c'][1]+radius[1])
    if low[0] >= comfort[0] and high[1] <= comfort[1]:
        status = 'CERTIFIED_ALL_PHASES'
    elif low[1] < comfort[0] or high[0] > comfort[1]:
        status = 'VIOLATION_WITNESS'
    else:
        status = 'BOUNDARY_UNRESOLVED'
    return {'periodic_temperature_min_c': low, 'periodic_temperature_max_c': high, 'periodic_comfort_status': status}


def future_status(first, periodic):
    if first == 'VIOLATION_WITNESS':
        return 'REFUTED_IN_FIRST_48H'
    if first == 'CERTIFIED_ALL_PHASES' and periodic == 'CERTIFIED_ALL_PHASES':
        return 'CERTIFIED_ALL_FUTURE_TIMES'
    if periodic == 'VIOLATION_WITNESS':
        return 'REFUTED_AFTER_FINITE_REPETITIONS'
    return 'UNRESOLVED'


def future_witness(path, radius, comfort, horizon, maximum_cycles):
    candidates = []
    for i, (t, value) in enumerate(path['closed_base_nodes']):
        for side in ['LOWER', 'UPPER']:
            margin = comfort[0]-(value[1]-radius[0]) if side == 'LOWER' else value[0]+radius[0]-comfort[1]
            if margin > 0:
                candidates.append((i, t, side, margin))
    if not candidates:
        raise ValueError('strict periodic point required')
    i, t, side, margin = candidates[0]
    center = path['closing_center_offset_K']
    M = max(abs(v) for v in center)+radius[1]
    n = 1
    while path['contraction'][1]**n*M >= margin:
        n *= 2
        if n > maximum_cycles:
            raise ValueError('registered constructive witness cap exhausted')
    return {'endpoint_index': i, 'offset_time_h': t, 'side': side, 'initial_offset_K': Q(0),
        'phase': 'fixed_phase_aligning_periodic_weather_at_this_endpoint', 'periodic_margin_lower_K': margin,
        'cycle_count': n, 'time_h': n*horizon+t, 'initial_difference_upper_K': M,
        'transient_error_upper_K': path['contraction'][1]**n*M, 'minimum_violation_time_claimed': False}
