"""Exact RC periodic cycles with rational exponential and service certificates."""
from fractions import Fraction as Q


def add(a, b):
    return [a[0]+b[0], a[1]+b[1]]


def sub(a, b):
    return [a[0]-b[1], a[1]-b[0]]


def mul(a, b):
    products = [x*y for x in a for y in b]
    return [min(products), max(products)]


def div(a, b):
    if b[0] <= 0:
        raise ValueError('positive denominator interval required')
    return mul(a, [1/b[1], 1/b[0]])


def outward(values):
    scale = 2**64
    return [Q(values[0].numerator*scale//values[0].denominator, scale),
            Q(-((-values[1].numerator*scale)//values[1].denominator), scale)]


def decay(x, protocol):
    if not 0 <= x <= Q(protocol['maximum_exp_argument_exact']):
        raise ValueError('unsupported exponential argument')
    degree = protocol['taylor_degree']
    term = total = Q(1)
    for n in range(1, degree+1):
        term *= x/n; total += term
    next_term = term*x/(degree+1)
    ratio = x/(degree+2)
    if ratio >= 1:
        raise ValueError('geometric tail admission')
    upper = total+next_term/(1-ratio)
    return [1/upper, 1/total]


def profile(air, inputs):
    c = {k: Q(inputs[k]) for k in ('C_kwh_K', 'H_kw_K', 'hp_on_heat_kw', 'target_c', 'internal_gain_kw', 'control_kw', 'active_aux_kw', 'startup_duration_h')}
    C, H, heat = c['C_kwh_K'], c['H_kw_K'], c['hp_on_heat_kw']
    low, high = map(Q, inputs['comfort_c']); air = Q(air)
    axis = list(map(Q, inputs['cop_source_c'])); cops = list(map(Q, inputs['cop_at_supply']))
    if not (C > 0 and H > 0 and heat > 0 and axis[0] <= air <= axis[-1]):
        raise ValueError('positive source/card domain')
    i = next(i for i in range(len(axis)-1) if axis[i] <= air <= axis[i+1])
    cop = cops[i]+(cops[i+1]-cops[i])*(air-axis[i])/(axis[i+1]-axis[i])
    B = air+c['internal_gain_kw']/H; A = B+heat/H
    duty = (H*(c['target_c']-air)-c['internal_gain_kw'])/heat
    if not (B < low < c['target_c'] < high < A and 0 < duty < 1 and cop > 1):
        raise ValueError('periodic theorem hypotheses')
    return dict(c, id='air_'+str(air), air_c=air, low=low, high=high, B=B, A=A, duty=duty, cop=cop)


def temperatures(period, p, protocol):
    if period == 0:
        return {'min_c': [p['target_c']]*2, 'max_c': [p['target_c']]*2}
    if period < 0:
        raise ValueError('positive period required')
    z = p['H_kw_K']/p['C_kwh_K']*period
    on = decay(z*p['duty'], protocol); off = decay(z*(1-p['duty']), protocol); whole = decay(z, protocol)
    denominator = sub([Q(1)]*2, whole)
    span = [p['A']-p['B']]*2; base = [p['B']]*2
    tmax = add(base, mul(span, div(sub([Q(1)]*2, on), denominator)))
    tmin = add(base, mul(span, div(sub(off, whole), denominator)))
    result = {'min_c': outward(tmin), 'max_c': outward(tmax)}
    if any(values[1]-values[0] > Q(protocol['maximum_temperature_interval_width_K_exact']) for values in result.values()):
        raise ValueError('temperature enclosure resolution refused')
    return result


def classify(states, p):
    if states['min_c'][0] >= p['low'] and states['max_c'][1] <= p['high']:
        return 'FEASIBLE'
    if states['min_c'][1] < p['low'] or states['max_c'][0] > p['high']:
        return 'INFEASIBLE'
    return 'UNRESOLVED'


def query(period, p, protocol):
    states = temperatures(period, p, protocol)
    return {'period_h': period, 'zero_period_is_limit_only': period == 0,
            'temperatures': states, 'status': classify(states, p)}


def period_limit(p, protocol):
    lo, hi = Q(0), Q(protocol['upper_period_h_exact'])
    queries = [query(lo, p, protocol), query(hi, p, protocol)]
    if [q['status'] for q in queries] != ['FEASIBLE', 'INFEASIBLE']:
        raise ValueError('global comfort-period bracket refused')
    count = 0
    while hi-lo > Q(protocol['period_bracket_width_h_exact']):
        if count >= protocol['maximum_bisections']:
            raise ValueError('period query cap')
        middle = (lo+hi)/2; q = query(middle, p, protocol); queries.append(q); count += 1
        if q['status'] == 'FEASIBLE':
            lo = middle
        elif q['status'] == 'INFEASIBLE':
            hi = middle
        else:
            raise ValueError('period-limit query unresolved')
    aux_saved = (1-p['duty'])*p['active_aux_kw']
    return {'profile': p, 'period_bracket_h': [lo, hi], 'queries': queries,
            'break_even_startup_kwh': [aux_saved*lo, aux_saved*hi],
            'global_scope': 'all positive periods in registered one-on/one-off family'}


def dwell_case(p, bound, on_min, off_min, protocol):
    if min(on_min, off_min) <= 0 or on_min < p['startup_duration_h']:
        raise ValueError('dwell/startup support')
    minimum = max(on_min/p['duty'], off_min/(1-p['duty']))
    q = query(minimum, p, protocol)
    witness = None
    if q['status'] == 'FEASIBLE':
        period = max(minimum, bound['period_bracket_h'][0])
        witness = query(period, p, protocol)
        if witness['status'] != 'FEASIBLE':
            raise ValueError('admitted rational cycle witness failed')
        if not (witness['temperatures']['min_c'][1] < p['target_c'] < witness['temperatures']['max_c'][0]):
            raise ValueError('upward target crossing not enclosed')
    return {'case_id': p['id']+'-on'+str(on_min)+'-off'+str(off_min), 'profile_id': p['id'],
            'minimum_on_h': on_min, 'minimum_off_h': off_min, 'minimum_period_h': minimum,
            'status': q['status'], 'minimum_period_query': q, 'feasible_witness': witness,
            'exclusion_scope': 'only registered periodic family', 'initial_and_terminal_c': p['target_c'],
            'inventory_matching': 'analytic upward-target phase rotation;no numerical state snapping or finite command emission'}


def startup(case, bound, p, energy):
    if energy < 0:
        raise ValueError('nonnegative startup energy')
    record = {'case_id': case['case_id'], 'startup_energy_kwh': energy}
    if case['status'] != 'FEASIBLE':
        return dict(record, status='UNAVAILABLE_'+case['status'], optimum=None, witness=None)
    lo, hi = bound['period_bracket_h']; L = case['feasible_witness']['period_h']
    q = p['hp_on_heat_kw']*p['duty']
    modulator = q/p['cop']+p['control_kw']+p['active_aux_kw']
    base = q/p['cop']+p['control_kw']+p['duty']*p['active_aux_kw']
    mean = [base+energy/hi, base+energy/lo]
    difference = [v-modulator for v in mean]
    relation = 'LOWER' if difference[1] < 0 else 'HIGHER' if difference[0] > 0 else 'UNRESOLVED'
    peak = p['hp_on_heat_kw']/p['cop']+p['control_kw']+p['active_aux_kw']+energy/p['startup_duration_h']
    components = {'compressor_kwh': q*L/p['cop'], 'control_kwh': p['control_kw']*L,
                  'active_aux_kwh': p['duty']*p['active_aux_kw']*L, 'startup_kwh': energy}
    electric = sum(components.values()); useful = q*L; internal = p['internal_gain_kw']*L
    environment = p['H_kw_K']*(p['air_c']-p['target_c'])*L
    witness_mean = electric/L
    return dict(record, status='AVAILABLE', optimum={
        'mean_input_kw': mean, 'minus_modulator_kw': difference, 'relative_input': relation,
        'period_choice': 'all_admitted_periods' if energy == 0 else 'largest_comfort_admissible_period',
        'modulator_input_and_cap_kw': modulator, 'cycle_peak_kw': peak,
        'break_even_startup_kwh': bound['break_even_startup_kwh']}, witness={
        'period_h': L, 'on_h': p['duty']*L, 'off_h': (1-p['duty'])*L,
        'electrical_components': components, 'electrical_total_kwh': electric, 'mean_input_kw': witness_mean,
        'useful_heat_kwh': useful, 'internal_heat_kwh': internal, 'environment_exchange_kwh': environment,
        'zone_inventory_change_kwh': Q(0), 'zone_balance_residual_kwh': useful+internal+environment,
        'mean_cap_pass': witness_mean <= modulator, 'instantaneous_cap_pass': peak <= modulator,
        'optimality_gap_mean_kw_upper': witness_mean-mean[0]})
