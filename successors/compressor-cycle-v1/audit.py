"""Independent alternating-series certificates, energy identities and Decimal roots.

No primary physics module is imported; only strict serialization is shared.
"""
import argparse
from collections import Counter
from decimal import Decimal as D, localcontext
from fractions import Fraction as Q
import math
import time
import common


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def parameters(air, inputs):
    names = ('C_kwh_K', 'H_kw_K', 'hp_on_heat_kw', 'target_c', 'internal_gain_kw', 'control_kw', 'active_aux_kw', 'startup_duration_h')
    p = {key: Q(inputs[key]) for key in names}
    p['air_c'] = Q(air); p['id'] = 'air_'+str(Q(air))
    p['low'], p['high'] = map(Q, inputs['comfort_c'])
    pairs = list(zip(map(Q, inputs['cop_source_c']), map(Q, inputs['cop_at_supply']), strict=True))
    candidates = [(x, y, a, b) for (x, a), (y, b) in zip(pairs, pairs[1:]) if x <= air <= y]
    need(bool(candidates), 'independent map domain')
    x, y, a, b = candidates[0]
    p['cop'] = ((y-air)*a+(air-x)*b)/(y-x)
    p['B'] = p['air_c']+p['internal_gain_kw']/p['H_kw_K']
    p['A'] = p['B']+p['hp_on_heat_kw']/p['H_kw_K']
    p['duty'] = (p['target_c']-p['B'])/(p['A']-p['B'])
    need(p['C_kwh_K'] > 0 and p['H_kw_K'] > 0 and p['cop'] > 1 and p['active_aux_kw'] > 0,
         'independent positive plant domain')
    need(p['B'] < p['low'] < p['target_c'] < p['high'] < p['A'] and 0 < p['duty'] < 1,
         'independent monotonicity hypotheses')
    return p


def decaying_exponential(x):
    need(0 <= x <= 6, 'independent exponential domain')
    # At a negative argument,the even polynomial is above exp and odd below.
    def horner(degree):
        result = Q(0)
        for n in range(degree, -1, -1):
            result = result*(-x)+Q(1, math.factorial(n))
        return result
    lower, upper = horner(81), horner(80)
    need(0 < lower <= upper <= 1, 'independent Lagrange bounds')
    return lower, upper


def times_interval(a, b):
    values = (a[0]*b[0], a[0]*b[1], a[1]*b[0], a[1]*b[1])
    return min(values), max(values)


def independent_temperatures(L, p):
    if L == 0:
        return {'min_c': (p['target_c'], p['target_c']), 'max_c': (p['target_c'], p['target_c'])}
    need(L > 0, 'independent positive period')
    z = L*p['H_kw_K']/p['C_kwh_K']; d = p['duty']
    on, off, total = [decaying_exponential(x) for x in (z*d, z*(1-d), z)]
    denominator = (1-total[1], 1-total[0])
    need(denominator[0] > 0, 'independent periodic denominator')
    inverse = (1/denominator[1], 1/denominator[0])
    top = times_interval((1-on[1], 1-on[0]), inverse)
    bottom = times_interval((off[0]-total[1], off[1]-total[0]), inverse)
    span = p['hp_on_heat_kw']/p['H_kw_K']
    return {'min_c': (p['B']+span*bottom[0], p['B']+span*bottom[1]),
            'max_c': (p['B']+span*top[0], p['B']+span*top[1])}


def decimal_temperatures(L, p):
    with localcontext() as ctx:
        ctx.prec = 100
        def dec(q):
            return D(q.numerator)/D(q.denominator)
        if L == 0:
            return [Q(p['target_c'])]*2
        z = dec(L)*dec(p['H_kw_K'])/dec(p['C_kwh_K']); duty = dec(p['duty'])
        total = (-z).exp(); on = (-z*duty).exp(); off = (-z*(1-duty)).exp()
        B = dec(p['B']); span = dec(p['A']-p['B'])
        return [Q(B+span*(off-total)/(1-total)), Q(B+span*(1-on)/(1-total))]


def verdict(t, p):
    if t['min_c'][0] >= p['low'] and t['max_c'][1] <= p['high']:
        return 'FEASIBLE'
    if t['min_c'][1] < p['low'] or t['max_c'][0] > p['high']:
        return 'INFEASIBLE'
    return 'UNRESOLVED'


def check_query(query, L, p, protocol):
    need(set(query) == {'period_h', 'zero_period_is_limit_only', 'temperatures', 'status'}, 'query fields')
    need(query['period_h'] == L and query['zero_period_is_limit_only'] is (L == 0), 'query period/limit')
    t = independent_temperatures(L, p); decimal = decimal_temperatures(L, p)
    need(set(query['temperatures']) == {'min_c', 'max_c'}, 'temperature fields')
    for key, reference in zip(('min_c', 'max_c'), decimal, strict=True):
        observed = query['temperatures'][key]
        need(len(observed) == 2 and all(type(v) is Q for v in observed), 'rational temperature enclosure')
        need(0 <= observed[1]-observed[0] <= Q(protocol['maximum_temperature_interval_width_K_exact']), 'temperature width')
        need(all((v*2**64).denominator == 1 for v in observed), 'outward temperature grid')
        need(observed[0] <= t[key][0] <= t[key][1] <= observed[1], 'independent exponential enclosure not contained')
        need(observed[0] <= reference <= observed[1], 'Decimal100 temperature outside enclosure')
    need(query['status'] == verdict(t, p), 'independent query verdict')


def decimal_period_limit(p):
    lo, hi = Q(0), Q(128)
    while hi-lo > Q(1, 10**60):
        middle = (lo+hi)/2; low, high = decimal_temperatures(middle, p)
        if low >= p['low'] and high <= p['high']:
            lo = middle
        else:
            hi = middle
    return lo, hi


def expected_energy(case, bound, p, E):
    identity = {'case_id': case['case_id'], 'startup_energy_kwh': E}
    if case['status'] != 'FEASIBLE':
        return dict(identity, status='UNAVAILABLE_'+case['status'], optimum=None, witness=None)
    low, high = bound['period_bracket_h']; L = case['feasible_witness']['period_h']
    d = p['duty']; heat = p['hp_on_heat_kw']; aux = p['active_aux_kw']; ctl = p['control_kw']; cop = p['cop']
    baseline = heat*d/cop+ctl+aux
    mean_interval = [heat*d/cop+ctl+d*aux+E/high, heat*d/cop+ctl+d*aux+E/low]
    difference = [E/high-(1-d)*aux, E/low-(1-d)*aux]
    relation = 'HIGHER' if difference[0] > 0 else 'LOWER' if difference[1] < 0 else 'UNRESOLVED'
    peak = heat/cop+ctl+aux+E/p['startup_duration_h']
    components = {'compressor_kwh': heat*d*L/cop, 'control_kwh': ctl*L, 'active_aux_kwh': aux*d*L, 'startup_kwh': E}
    electricity = components['compressor_kwh']+components['control_kwh']+components['active_aux_kwh']+E
    delivered = heat*d*L; internal = p['internal_gain_kw']*L; exchange = (p['air_c']-p['target_c'])*p['H_kw_K']*L
    need(delivered+internal+exchange == 0, 'periodic zone conservation')
    need(d*L >= case['minimum_on_h'] and (1-d)*L >= case['minimum_off_h'] and d*L >= p['startup_duration_h'], 'witness duration/startup fit')
    need(peak > baseline, 'fixed-output peak exceeds matched modulator')
    return dict(identity, status='AVAILABLE', optimum={
        'mean_input_kw': mean_interval, 'minus_modulator_kw': difference, 'relative_input': relation,
        'period_choice': 'all_admitted_periods' if E == 0 else 'largest_comfort_admissible_period',
        'modulator_input_and_cap_kw': baseline, 'cycle_peak_kw': peak,
        'break_even_startup_kwh': [(1-d)*aux*low, (1-d)*aux*high]}, witness={
        'period_h': L, 'on_h': d*L, 'off_h': (1-d)*L, 'electrical_components': components,
        'electrical_total_kwh': electricity, 'mean_input_kw': electricity/L, 'useful_heat_kwh': delivered,
        'internal_heat_kwh': internal, 'environment_exchange_kwh': exchange, 'zone_inventory_change_kwh': Q(0),
        'zone_balance_residual_kwh': Q(0), 'mean_cap_pass': electricity <= baseline*L,
        'instantaneous_cap_pass': peak <= baseline, 'optimality_gap_mean_kw_upper': electricity/L-mean_interval[0]})


def verify(report, protocol, inputs, freeze, study_sha):
    began = time.monotonic()
    fixed = {'version': common.VERSION, 'freeze_sha256': freeze, 'source_binding_sha256': common.sha(common.HERE/'source-binding.json'),
             'status': 'PASS', 'new_measurements': 0, 'equipment_calibration': False, 'physical_validation': False,
             'annual_efficiency': False, 'new_downstream_offer_admission': False, 'operating_authority': 'none',
             'finite_hardware_commands_emitted': False, 'source_trajectories_replayed': False, 'conditional_periodic_model': True}
    need(set(report) == set(fixed)|{'profiles', 'dwell_cases', 'startup_rows', 'counts'}, 'report fields')
    for key, value in fixed.items():
        need(type(report[key]) is type(value) and report[key] == value, 'report metadata: '+key)
    need(len(report['profiles']) == len(inputs['air_c']) == protocol['forcing_profiles'], 'profile completeness')
    bounds = {}; contexts = {}; query_count = 0; checks = 0
    for bound, air in zip(report['profiles'], inputs['air_c'], strict=True):
        p = parameters(air, inputs); contexts[p['id']] = p; bounds[p['id']] = bound
        need(set(bound) == {'profile', 'period_bracket_h', 'queries', 'break_even_startup_kwh', 'global_scope', 'status'}, 'profile fields')
        need(bound['profile'] == p and bound['status'] == 'PASS', 'source/profile parameters')
        need(bound['global_scope'] == 'all positive periods in registered one-on/one-off family', 'global period scope')
        low, high = Q(0), Q(protocol['upper_period_h_exact']); queries = bound['queries']
        need(len(queries) >= 2, 'initial period bracket retained')
        for item, L in zip(queries[:2], (low, high), strict=True):
            check_query(item, L, p, protocol); query_count += 1
        need([r['status'] for r in queries[:2]] == ['FEASIBLE', 'INFEASIBLE'], 'initial global bracket signs')
        for item in queries[2:]:
            need(high-low > Q(protocol['period_bracket_width_h_exact']), 'no unregistered extra query')
            L = (low+high)/2; check_query(item, L, p, protocol); query_count += 1
            if item['status'] == 'FEASIBLE':
                low = L
            elif item['status'] == 'INFEASIBLE':
                high = L
            else:
                raise ValueError('unresolved period certificate')
        need(bound['period_bracket_h'] == [low, high] and 0 < low < high and high-low <= Q(protocol['period_bracket_width_h_exact']), 'final period bracket')
        need(len(queries)-2 <= protocol['maximum_bisections'], 'query budget')
        need(bound['break_even_startup_kwh'] == [(1-p['duty'])*p['active_aux_kw']*low, (1-p['duty'])*p['active_aux_kw']*high], 'startup threshold')
        dl, dh = decimal_period_limit(p)
        need(low < dl < dh < high, 'Decimal100 independent period boundary')
    expected_ids = []
    for air in inputs['air_c']:
        for on in map(Q, inputs['minimum_on_h']):
            for off in map(Q, inputs['minimum_off_h']):
                expected_ids.append(('air_'+str(air), on, off))
    need(len(report['dwell_cases']) == len(expected_ids) == protocol['dwell_cases'], 'all dwell cases retained')
    for case, (identity, on, off) in zip(report['dwell_cases'], expected_ids, strict=True):
        p = contexts[identity]; bound = bounds[identity]
        minimum = max(on/p['duty'], off/(1-p['duty']))
        need(set(case) == {'case_id', 'profile_id', 'minimum_on_h', 'minimum_off_h', 'minimum_period_h', 'status', 'minimum_period_query',
                           'feasible_witness', 'exclusion_scope', 'initial_and_terminal_c', 'inventory_matching'}, 'dwell fields')
        need(case['case_id'] == identity+'-on'+str(on)+'-off'+str(off) and case['profile_id'] == identity, 'dwell identity')
        need([case['minimum_on_h'], case['minimum_off_h'], case['minimum_period_h']] == [on, off, minimum] and on >= p['startup_duration_h'] > 0 and off > 0, 'dwell domain')
        check_query(case['minimum_period_query'], minimum, p, protocol); checks += 1
        need(case['status'] == case['minimum_period_query']['status'], 'minimum dwell verdict')
        need(case['exclusion_scope'] == 'only registered periodic family' and case['initial_and_terminal_c'] == p['target_c'], 'service/inventory scope')
        need(case['inventory_matching'] == 'analytic upward-target phase rotation;no numerical state snapping or finite command emission', 'phase construction')
        if case['status'] == 'FEASIBLE':
            witness = case['feasible_witness']; L = max(minimum, bound['period_bracket_h'][0])
            check_query(witness, L, p, protocol); checks += 1
            need(witness['status'] == 'FEASIBLE' and witness['temperatures']['min_c'][1] < p['target_c'] < witness['temperatures']['max_c'][0], 'feasible phase-rotated cycle')
        else:
            need(case['feasible_witness'] is None, 'no witness for failed dwell')
    expected = []
    for case in report['dwell_cases']:
        for E in map(Q, inputs['startup_energy_kwh']):
            expected.append(expected_energy(case, bounds[case['profile_id']], contexts[case['profile_id']], E))
    need(len(expected) == len(report['startup_rows']) == protocol['startup_comparisons'], 'all energy slots retained')
    need(report['startup_rows'] == expected, 'startup energies,optima,peaks or ledgers changed')
    counts = {'profiles': len(bounds), 'dwell_cases': len(expected_ids), 'startup_rows': len(expected),
              'dwell_statuses': dict(Counter(c['status'] for c in report['dwell_cases'])), 'startup_statuses': dict(Counter(c['status'] for c in expected))}
    need(report['counts'] == counts, 'summary counts changed')
    need(time.monotonic()-began <= protocol['phase_wall_seconds'], 'independent180s phase cap')
    available = [r for r in expected if r['status'] == 'AVAILABLE']
    return {'version': common.VERSION, 'status': 'PASS', 'freeze_sha256': freeze, 'study_sha256': study_sha,
            'counts': {'continuous_period_certificates': len(bounds), 'all_period_queries': query_count,
                       'dwell_cases_checked': len(expected_ids), 'additional_dwell_witness_queries': checks,
                       'rational_and_Decimal100_temperature_pairs': query_count+checks,
                       'Decimal100_period_roots_inside_brackets': len(bounds), 'startup_slots_checked': len(expected),
                       'available_energy_ledgers': len(available), 'retained_unavailable_slots': len(expected)-len(available),
                       'mean_pass_peak_fail_witnesses': sum(r['witness']['mean_cap_pass'] and not r['witness']['instantaneous_cap_pass'] for r in available)},
            'relative_input_counts': dict(Counter(r['optimum']['relative_input'] for r in available)),
            'primary_physics_modules_imported': False, 'shared_written_model': True, 'phase_matching_is_analytic_not_emitted_commands': True,
            'formal_proof_assistant': False, 'physical_validation': False, 'operating_authority': 'none'}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('capture', 'replay'))
    parser.add_argument('--freeze-sha256', required=True); parser.add_argument('--study-sha256', required=True)
    parser.add_argument('--audit-sha256'); args = parser.parse_args()
    protocol = common.checked(args.freeze_sha256); study = common.HERE/'results/study.json'; path = common.HERE/'results/audit.json'
    need(common.sha(study) == args.study_sha256, 'external study mismatch')
    need(args.mode != 'capture' or not path.exists(), 'preserve first audit')
    if args.mode == 'replay':
        need(common.sha(path) == args.audit_sha256, 'external audit mismatch')
    result = verify(common.load(study), protocol, common.load(common.HERE/'inputs.json'), args.freeze_sha256, args.study_sha256)
    if args.mode == 'capture':
        common.write(path, result)
    else:
        need(common.encoded(result) == path.read_bytes(), 'audit exact replay mismatch')
    print({'mode': args.mode, 'status': result['status'], 'counts': result['counts'], 'sha256': common.sha(path)})


if __name__ == '__main__':
    main()
