"""Separate point planning, alternating arithmetic and carried-cover verification."""
from fractions import Fraction as Q
from functools import lru_cache
import record

lib = record.module('_corner_comfort_alternating_arithmetic', record.OWNER/'successors/finite-start-v1/audit.py')


def need(condition, message):
    if not condition:
        raise ValueError(message)


def plans(prior, repeat, card, inputs):
    need(all(Q(c['air_c'])+Q(c['amplitude_K']) <= Q(card['comfort_c'][0]) for c in prior['cases']), 'secondary cold-outdoor hypothesis')
    jobs, links, identifiers = [], [], {}
    for i, r in enumerate(prior['roles']):
        need(type(r['role_id']) is int and r['role_id'] == i, 'complete ordered old roles')
        if r['status'] != 'PARAMETER_BOX_UNRESOLVED':
            continue
        c = prior['cases'][r['case_index']]
        tape = repeat['schedules'][c['source_case_id']]
        C = Q(card['C_kwh_K'])*(1-Q(r['capacitance_relative_half_width']))
        Hs = [Q(card['H_kw_K'])*(1+sign*Q(r['conductance_relative_half_width'])) for sign in [-1, 1]]
        need(C == Q(r['capacitance_interval_kwh_K'][0]) and Hs == list(map(Q, r['conductance_interval_kw_K'])), 'legal critical box members')
        ids = []
        for H in Hs:
            key = r['case_index'], C, H
            if key not in identifiers:
                identifiers[key] = len(jobs)
                jobs.append({'job_id': len(jobs), 'source_case_index': r['case_index'], 'case_id': c['case_id'],
                    'source_case_sha256': record.digest(c), 'source_tape_sha256': record.digest(tape),
                    'source_case_id': c['source_case_id'], 'C_kwh_K': str(C), 'H_kw_K': str(H),
                    'air_c': c['air_c'], 'amplitude_K': c['amplitude_K'], 'initial_half_width_K': c['initial_half_width_K'],
                    'heat_period_h': tape['period_h'], 'duty': tape['duty'], 'scheduled_holds': tape['scheduled_holds'],
                    'target_c': card['target_c'], 'comfort_c': card['comfort_c'], 'internal_gain_kw': card['internal_gain_kw'],
                    'hp_on_heat_kw': card['hp_on_heat_kw'], 'horizon_h': inputs['horizon_h'], 'weather_period_h': inputs['weather_period_h']})
            ids.append(identifiers[key])
        links.append({'role_id': i, 'source_role_sha256': record.digest(r), 'critical_job_ids': ids})
    need((len(jobs), len(links)) == (114, 90), 'complete independent critical plans')
    return jobs, links


@lru_cache(maxsize=65536)
def decay(x):
    need(0 <= x <= 4, 'secondary exponential domain')
    squarings = 0
    while x > 2:
        x /= 2
        squarings += 1
    value = lib.exp_negative(x)
    for _ in range(squarings):
        value = lib.round_pair([value[0]**2, value[1]**2])
    return value


def step(start, eq, elapsed, tau):
    v = lib.product([x-eq for x in start], decay(elapsed/tau))
    return lib.round_pair([eq+v[0], eq+v[1]])


def gain(tau, period):
    b = [2*pi*tau/period for pi in lib.independent_pi()]
    return lib.square_root([1/(1+b[1]**2), 1/(1+b[0]**2)])


def weather(left, right, tau, period, A):
    if not A or not right:
        return [Q(0), Q(0)]
    e = [decay(right/tau)[0], decay(left/tau)[1]]
    sine = lib.sine_square_range(left, right, period)
    product = lib.product([4*x for x in e], sine)
    norm = lib.square_root([(1-e[1])**2+product[0], (1-e[0])**2+product[1]])
    return [A*x for x in lib.product(gain(tau, period), norm)]


@lru_cache(maxsize=128)
def paths(C, H, air, period, duty, F, target, g, heat):
    tau, B, span = C/H, air+g/H, heat/H
    holds = tuple((h['left'], h['right'], h['on']) for h in lib.holds(period, duty, F))
    starts = []
    first, zero = [target, target], [Q(0), Q(0)]
    for left, right, on in holds:
        starts.append(tuple(first))
        first = step(first, B+span*on, right-left, tau)
        zero = step(zero, B+span*on, right-left, tau)
    e = decay(F/tau)
    fixed = lib.product(zero, [1/(1-e[0]), 1/(1-e[1])]) if heat else [B, B]
    periodic_nodes = [(Q(0), tuple(fixed))]
    for left, right, on in holds:
        fixed = step(fixed, B+span*on, right-left, tau)
        periodic_nodes.append((right, tuple(fixed)))
    return holds, tuple(starts), tuple(periodic_nodes)


def parameters(plan):
    C, H, air, period, duty, F, target, g, heat, A, rho, P = [Q(plan[k]) for k in ['C_kwh_K', 'H_kw_K', 'air_c',
        'heat_period_h', 'duty', 'horizon_h', 'target_c', 'internal_gain_kw', 'hp_on_heat_kw', 'amplitude_K', 'initial_half_width_K', 'weather_period_h']]
    low, high = map(Q, plan['comfort_c'])
    need(min(C, H, F, P) > 0 and F == 2*P and 0 <= A and 0 <= rho and F*H/C <= 4, 'secondary plant domain')
    need(low <= target-rho <= target+rho <= high and air+A <= low, 'secondary initial/comparison domain')
    return C, H, air, period, duty, F, target, g, heat, A, rho, P, low, high


def inside(carried, computed, name):
    need(not any(isinstance(x, bool) for x in carried), 'rational interval endpoints,not booleans')
    a, b = map(Q, carried)
    need(a <= computed[0] <= computed[1] <= b, name)


def leaves(tree, left, right, maximum_depth):
    need(isinstance(tree, str) and tree and not set(tree)-{'0', '1'}, 'literal dyadic tree')
    pointer, cells = 0, []
    def visit(a, b, depth):
        nonlocal pointer
        need(pointer < len(tree) and depth <= maximum_depth, 'complete bounded cover')
        node = tree[pointer]
        pointer += 1
        if node == '0':
            cells.append((a, b))
        else:
            m = (a+b)/2
            visit(a, m, depth+1)
            visit(m, b, depth+1)
    visit(left, right, 0)
    need(pointer == len(tree), 'no trailing tree nodes')
    return cells


def check_job(job, plan, p):
    need(set(job) == set(plan)|{'status', 'first_horizon', 'periodic'}, 'strict point-job fields')
    need(all(record.encoded(job[k]) == record.encoded(v) for k, v in plan.items()), 'exact point plan and unchanged tape')
    C, H, air, period, duty, F, target, g, heat, A, rho, P, low, high = parameters(plan)
    tau, B, span = C/H, air+g/H, heat/H
    holds, starts, nodes = paths(C, H, air, period, duty, F, target, g, heat)
    need(len(holds) == plan['scheduled_holds'], 'literal source hold count')
    first = job['first_horizon']
    need(type(first['cover_leaves']) is int and first['cover_leaves'] >= 0, 'integer retained leaf count')
    count = 0
    def bound(left, right, index):
        t0, t1, on = holds[index]
        a, b = step(starts[index], B+span*on, left-t0, tau), step(starts[index], B+span*on, right-t0, tau)
        R, initial = weather(left, right, tau, P, A), rho*decay(left/tau)[1]
        return [min(a[0], b[0])-initial-R[1], max(a[1], b[1])+initial+R[1]]
    if first['status'] == 'CERTIFIED_ALL_PHASES':
        need(set(first) == {'status', 'cover_trees', 'cover_leaves', 'temperature_range_c'}, 'finite certificate fields')
        need(len(first['cover_trees']) == len(holds), 'complete hold cover')
        lower, upper = map(Q, first['temperature_range_c'])
        need(low <= lower <= target-rho <= target+rho <= upper <= high, 'closed comfort certificate')
        for index, (left, right, on) in enumerate(holds):
            for a, b in leaves(first['cover_trees'][index], left, right, p['maximum_cover_depth']):
                inside(first['temperature_range_c'], bound(a, b, index), 'whole-leaf phase/initial envelope')
                count += 1
        need(count == first['cover_leaves'], 'complete finite leaf count')
    elif first['status'] == 'VIOLATION_WITNESS':
        need(set(first) == {'status', 'hold_index', 'witness', 'phase_recipe', 'cover_leaves'}, 'finite witness fields')
        index = first['hold_index']
        need(type(index) is int and 0 <= index < len(holds), 'finite witness hold')
        w, (left, right, on) = first['witness'], holds[index]
        t = Q(w['time_h'])
        need(left <= t <= right and set(w) == {'time_h', 'lower_phase_envelope_c', 'upper_phase_envelope_c'}, 'finite witness time/fields')
        n, e, R = step(starts[index], B+span*on, t-left, tau), decay(t/tau), weather(t, t, tau, P, A)
        inside(w['lower_phase_envelope_c'], [n[0]-rho*e[1]-R[1], n[1]-rho*e[0]-R[0]], 'finite lower envelope')
        inside(w['upper_phase_envelope_c'], [n[0]+rho*e[0]+R[0], n[1]+rho*e[1]+R[1]], 'finite upper envelope')
        need(Q(w['lower_phase_envelope_c'][1]) < low or Q(w['upper_phase_envelope_c'][0]) > high, 'strict finite violation')
        need(first['phase_recipe'] == 'one fixed phase aligning the zero-initial weather response at the selected point' and first['cover_leaves'] == 0, 'finite single-phase meaning')
    else:
        need(first['status'] == 'UNRESOLVED' and set(first) == {'status', 'hold_index', 'unresolved_interval_h', 'interval_bound_c', 'depth', 'cover_leaves'}, 'explicit unresolved fields')
        index, depth = first['hold_index'], first['depth']
        need(type(index) is int and 0 <= index < len(holds) and type(depth) is int and 0 <= depth <= p['maximum_cover_depth'], 'unresolved source cell')
        left, right, on = holds[index]
        a, b = map(Q, first['unresolved_interval_h'])
        need(left <= a < b <= right and b-a == (right-left)/2**depth and ((a-left)/(b-a)).denominator == 1, 'unresolved dyadic cell')
        inside(first['interval_bound_c'], bound(a, b, index), 'unresolved numerical enclosure')
        need(first['cover_leaves'] == 0, 'unresolved is not a certificate')
    per = job['periodic']
    need(set(per) == {'status', 'contraction_interval', 'periodic_temperature_min_c', 'periodic_temperature_max_c', 'endpoint_count', 'finite_witness'}, 'periodic fields')
    inside(per['contraction_interval'], decay(F/tau), 'period contraction')
    R = [A*x for x in gain(tau, P)]
    minimum = [min(v[0] for t, v in nodes)-R[1], min(v[1] for t, v in nodes)-R[0]]
    maximum = [max(v[0] for t, v in nodes)+R[0], max(v[1] for t, v in nodes)+R[1]]
    inside(per['periodic_temperature_min_c'], minimum, 'full periodic minimum')
    inside(per['periodic_temperature_max_c'], maximum, 'full periodic maximum')
    need(per['endpoint_count'] == len(nodes), 'every periodic endpoint')
    lo, hi = list(map(Q, per['periodic_temperature_min_c'])), list(map(Q, per['periodic_temperature_max_c']))
    expected = 'CERTIFIED_ALL_PHASES' if lo[0] >= low and hi[1] <= high else 'VIOLATION_WITNESS' if lo[1] < low or hi[0] > high else 'UNRESOLVED'
    need(per['status'] == expected, 'periodic decision')
    if expected == 'VIOLATION_WITNESS':
        w = per['finite_witness']
        need(set(w) == {'side', 'endpoint_index', 'offset_time_h', 'cycle_count', 'time_h', 'periodic_margin_lower_K', 'initial_difference_upper_K', 'transient_error_upper_K', 'initial_offset_K', 'phase_recipe'}, 'periodic witness fields')
        index, n = w['endpoint_index'], w['cycle_count']
        need(type(index) is int and 0 <= index < len(nodes) and type(n) is int and 0 < n <= p['maximum_witness_cycles'] and n & (n-1) == 0, 'periodic witness endpoint/cycle')
        value = nodes[index][1]
        margin = low-(value[1]-R[0]) if w['side'] == 'LOWER' else value[0]+R[0]-high
        M = max(abs(v-target) for v in nodes[0][1])+R[1]
        need(w['side'] in ['LOWER', 'UPPER'] and 0 < Q(w['periodic_margin_lower_K']) <= margin, 'periodic strict margin')
        need(not isinstance(w['initial_offset_K'], bool) and Q(w['initial_difference_upper_K']) >= M and Q(w['initial_offset_K']) == 0, 'legal fixed initial state')
        error = Q(per['contraction_interval'][1])**n*Q(w['initial_difference_upper_K'])
        need(error <= Q(w['transient_error_upper_K']) < Q(w['periodic_margin_lower_K']), 'finite witness after contraction')
        need(Q(w['offset_time_h']) == nodes[index][0] and Q(w['time_h']) == n*F+nodes[index][0], 'finite repeated time')
        need(w['phase_recipe'] == 'one fixed phase aligning the periodic weather at the selected endpoint', 'one fixed periodic phase')
    else:
        need(per['finite_witness'] is None, 'no invented finite witness')
    status = 'CRITICAL_PLANT_REFUTED' if 'VIOLATION_WITNESS' in [first['status'], per['status']] else 'CRITICAL_PLANT_CERTIFIED_ALL_FUTURE' if first['status'] == per['status'] == 'CERTIFIED_ALL_PHASES' else 'CRITICAL_PLANT_UNRESOLVED'
    need(job['status'] == status, 'point first/limit decision')
    return {'cover_leaves': count, 'periodic_endpoints': len(nodes), 'finite_witnesses': int(first['status'] == 'VIOLATION_WITNESS')+int(per['status'] == 'VIOLATION_WITNESS')}
