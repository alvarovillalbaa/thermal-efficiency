"""Complete first-period covers and periodic-limit proofs at critical plants."""
from fractions import Fraction as Q
from functools import lru_cache
import record

lib = record.module('_corner_comfort_positive_arithmetic', record.OWNER/'successors/finite-start-v1/kernel.py')


@lru_cache(maxsize=65536)
def decay(x):
    if not 0 <= x <= 4:
        raise ValueError('registered extended exponential domain')
    power = 0
    while x > 2:
        x /= 2
        power += 1
    pair = lib.decay(x)
    for _ in range(power):
        pair = lib.out([pair[0]**2, pair[1]**2])
    return pair


def step(start, eq, elapsed, tau):
    value = lib.mul([x-eq for x in start], decay(elapsed/tau))
    return lib.out([eq+value[0], eq+value[1]])


def weather(left, right, tau, period, A):
    if A == 0 or right == 0:
        return [Q(0), Q(0)]
    e = [decay(right/tau)[0], decay(left/tau)[1]]
    c = lib.cosine_range(left, right, period)
    extra = lib.mul([2*x for x in e], [1-c[1], 1-c[0]])
    norm = lib.root([(1-e[1])**2+extra[0], (1-e[0])**2+extra[1]])
    return lib.out([A*x for x in lib.mul(lib.gain(tau, period), norm)])


@lru_cache(maxsize=128)
def nominal(C, H, air, period, duty, horizon, target, g, heat):
    tau, B, span = C/H, air+g/H, heat/H
    holds = tuple((h['left_h'], h['right_h'], h['on']) for h in lib.schedule(period, duty, horizon))
    starts, nodes = [], [(Q(0), (target, target))]
    start = [target, target]
    for left, right, on in holds:
        starts.append(tuple(start))
        start = step(start, B+span*on, right-left, tau)
        nodes.append((right, tuple(start)))
    return holds, tuple(starts), tuple(nodes)


def parameters(plan):
    C, H, air, period, duty, horizon, target, g, heat, A, rho, weather_period = [Q(plan[k]) for k in [
        'C_kwh_K', 'H_kw_K', 'air_c', 'heat_period_h', 'duty', 'horizon_h', 'target_c', 'internal_gain_kw',
        'hp_on_heat_kw', 'amplitude_K', 'initial_half_width_K', 'weather_period_h']]
    low, high = map(Q, plan['comfort_c'])
    if min(C, H, horizon, weather_period) <= 0 or horizon != 2*weather_period or A < 0 or rho < 0:
        raise ValueError('critical plant domain')
    if not low <= target-rho <= target+rho <= high or air+A > low or horizon*H/C > 4:
        raise ValueError('cold-outdoor/initial-band/exponential domain')
    return C, H, air, period, duty, horizon, target, g, heat, A, rho, weather_period, low, high


def finite(plan, p):
    C, H, air, period, duty, F, target, g, heat, A, rho, P, low, high = parameters(plan)
    tau, B, span = C/H, air+g/H, heat/H
    holds, starts, nodes = nominal(C, H, air, period, duty, F, target, g, heat)
    if len(holds) != plan['scheduled_holds']:
        raise ValueError('unchanged literal tape length')
    trees, leaves = [], 0
    global_range = [target-rho, target+rho]
    def point(t, index):
        left, right, on = holds[index]
        n = step(starts[index], B+span*on, t-left, tau)
        e, R = decay(t/tau), weather(t, t, tau, P, A)
        lower = lib.out([n[0]-rho*e[1]-R[1], n[1]-rho*e[0]-R[0]], 40)
        upper = lib.out([n[0]+rho*e[0]+R[0], n[1]+rho*e[1]+R[1]], 40)
        return {'time_h': t, 'lower_phase_envelope_c': lower, 'upper_phase_envelope_c': upper}
    def cover(left, right, index, depth):
        nonlocal leaves, global_range
        for t in [left, right, (left+right)/2]:
            value = point(t, index)
            if value['lower_phase_envelope_c'][1] < low or value['upper_phase_envelope_c'][0] > high:
                return '', {'status': 'VIOLATION_WITNESS', 'hold_index': index, 'witness': value,
                    'phase_recipe': 'one fixed phase aligning the zero-initial weather response at the selected point',
                    'cover_leaves': 0}
        start_time, end_time, on = holds[index]
        a = step(starts[index], B+span*on, left-start_time, tau)
        b = step(starts[index], B+span*on, right-start_time, tau)
        R = weather(left, right, tau, P, A)
        initial = rho*decay(left/tau)[1]
        bounds = lib.out([min(a[0], b[0])-initial-R[1], max(a[1], b[1])+initial+R[1]], 40)
        if bounds[0] >= low and bounds[1] <= high:
            leaves += 1
            global_range = [min(global_range[0], bounds[0]), max(global_range[1], bounds[1])]
            return '0', None
        if depth >= p['maximum_cover_depth'] or leaves >= p['maximum_cover_leaves_per_job']:
            return '', {'status': 'UNRESOLVED', 'hold_index': index, 'unresolved_interval_h': [left, right],
                'interval_bound_c': bounds, 'depth': depth, 'cover_leaves': 0}
        mid = (left+right)/2
        first, stop = cover(left, mid, index, depth+1)
        if stop:
            return '', stop
        second, stop = cover(mid, right, index, depth+1)
        return ('1'+first+second, None) if stop is None else ('', stop)
    for index, (left, right, on) in enumerate(holds):
        tree, stop = cover(left, right, index, 0)
        if stop:
            return stop
        trees.append(tree)
    return {'status': 'CERTIFIED_ALL_PHASES', 'cover_trees': trees, 'cover_leaves': leaves,
        'temperature_range_c': global_range}


def periodic(plan, p):
    C, H, air, period, duty, F, target, g, heat, A, rho, P, low, high = parameters(plan)
    tau = C/H
    holds, starts, nodes = nominal(C, H, air, period, duty, F, target, g, heat)
    contraction = decay(F/tau)
    den = [1-contraction[1], 1-contraction[0]]
    offset = lib.mul([nodes[-1][1][0]-target, nodes[-1][1][1]-target], [1/den[1], 1/den[0]])
    values = []
    for t, value in nodes:
        shift = lib.mul(decay(t/tau), offset)
        values.append(lib.out([value[0]+shift[0], value[1]+shift[1]]))
    if heat == 0:
        B = air+g/H
        offset = [B-target, B-target]
        values = [[B, B] for _ in nodes]
    R = [A*x for x in lib.gain(tau, P)]
    lower = lib.out([min(v[0] for v in values)-R[1], min(v[1] for v in values)-R[0]], 40)
    upper = lib.out([max(v[0] for v in values)+R[0], max(v[1] for v in values)+R[1]], 40)
    status = 'CERTIFIED_ALL_PHASES' if lower[0] >= low and upper[1] <= high else 'VIOLATION_WITNESS' if lower[1] < low or upper[0] > high else 'UNRESOLVED'
    witness = None
    if status == 'VIOLATION_WITNESS':
        side = 'LOWER' if lower[1] < low else 'UPPER'
        index = min(range(len(values)), key=lambda i: values[i][1]) if side == 'LOWER' else max(range(len(values)), key=lambda i: values[i][0])
        margin = low-(values[index][1]-R[0]) if side == 'LOWER' else values[index][0]+R[0]-high
        margin = lib.out([margin, margin], 40)[0]
        M = lib.out([max(abs(x) for x in offset)+R[1]]*2, 40)[1]
        n = 1
        while lib.out([contraction[1]**n*M]*2, 40)[1] >= margin:
            n *= 2
            if n > p['maximum_witness_cycles']:
                raise ValueError('finite periodic-witness cycle cap')
        witness = {'side': side, 'endpoint_index': index, 'offset_time_h': nodes[index][0], 'cycle_count': n,
            'time_h': n*F+nodes[index][0], 'periodic_margin_lower_K': margin,
            'initial_difference_upper_K': M,
            'transient_error_upper_K': lib.out([contraction[1]**n*M, contraction[1]**n*M], 40)[1],
            'initial_offset_K': Q(0), 'phase_recipe': 'one fixed phase aligning the periodic weather at the selected endpoint'}
        if witness['transient_error_upper_K'] >= witness['periodic_margin_lower_K']:
            raise ValueError('rounded strict periodic-witness margin')
    return {'status': status, 'contraction_interval': contraction, 'periodic_temperature_min_c': lower,
        'periodic_temperature_max_c': upper, 'endpoint_count': len(nodes), 'finite_witness': witness}


def execute(plan, p):
    first, limit = finite(plan, p), periodic(plan, p)
    status = 'CRITICAL_PLANT_REFUTED' if 'VIOLATION_WITNESS' in [first['status'], limit['status']] else 'CRITICAL_PLANT_CERTIFIED_ALL_FUTURE' if first['status'] == limit['status'] == 'CERTIFIED_ALL_PHASES' else 'CRITICAL_PLANT_UNRESOLVED'
    return {**plan, 'status': status, 'first_horizon': first, 'periodic': limit}
