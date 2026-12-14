"""Independent triple-tape dwell and96bit direct periodic RC readback."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import json
import sys
import record
import source


def need(value, message):
    if not value:
        raise ValueError(message)


def product(a, b):
    values = [x*y for x in a for y in b]
    return min(values), max(values)


def compare(outer, inner, where='study'):
    interval = False
    if isinstance(inner, (tuple, list)) and len(inner) == 2:
        try:
            interval = all(isinstance(v, (str, Q)) and Q(v).denominator > 0 for v in inner)
        except ValueError:
            pass
    if interval:
        need(isinstance(outer, (tuple, list)) and len(outer) == 2, 'interval shape:'+where)
        a, b = map(Q, outer)
        c, d = map(Q, inner)
        need(a <= c <= d <= b, 'independent interval containment:'+where)
        return 1
    if isinstance(inner, dict):
        need(isinstance(outer, dict) and set(outer) == set(inner), 'complete record keys:'+where)
        return sum(compare(outer[k], v, where+'/'+k) for k, v in inner.items())
    if isinstance(inner, (list, tuple)):
        need(isinstance(outer, (list, tuple)) and len(outer) == len(inner), 'complete record length:'+where)
        return sum(compare(a, b, where+'/'+str(i)) for i, (a, b) in enumerate(zip(outer, inner)))
    expected = record.pack(inner)
    need(outer == expected and type(outer) is type(expected), 'record scalar:'+where)
    return 0


def dwell(holds, minimum_on, minimum_off):
    need(bool(holds) and holds[0][0] == 0 and holds[0][2] is True and min(minimum_on, minimum_off) > 0, 'dwell domain')
    for i, (a, b, on) in enumerate(holds):
        need(type(on) is bool and a < b and (not i or a == holds[i-1][1] and on != holds[i-1][2]), 'whole alternating tape')
    F = holds[-1][1]
    runs = []
    for k in range(3):
        for a, b, on in holds:
            a, b = a+k*F, b+k*F
            if runs and runs[-1][2] == on:
                runs[-1] = (runs[-1][0], b, on)
            else:
                runs.append((a, b, on))
    constant = len(runs) == 1
    complete = [r for r in runs if r[0] > 0 and r[1] < 3*F and r[0] < 2*F and r[1] > F]
    on_min = None if constant else min(b-a for a, b, on in complete if on)
    off_min = None if constant else min(b-a for a, b, on in complete if not on)
    first = None if constant else runs[0][1]
    initial_ok, on_ok, off_ok = first is None or first >= minimum_on, on_min is None or on_min >= minimum_on, off_min is None or off_min >= minimum_off
    transitions = sum(F <= a < 2*F for a, b, on in runs[1:])
    return {'seam_kind': 'CONSTANT_ON' if constant else 'MERGED_ON_RUN' if holds[-1][2] else 'ON_AFTER_OFF',
        'initial_on_duration_h': first, 'cyclic_min_on_h': on_min, 'cyclic_min_off_h': off_min, 'cyclic_run_count': transitions,
        'initial_on_dwell_ok': initial_ok, 'cyclic_on_dwell_ok': on_ok, 'cyclic_off_dwell_ok': off_ok,
        'repeat_dwell_status': 'CERTIFIED_REPEAT_DWELL' if initial_ok and on_ok and off_ok else 'REFUTED_REPEAT_DWELL'}


def path(holds, tau, target, base, span):
    lib = record.arithmetic(True)
    state = [target, target]
    for a, b, on in holds:
        state = lib.affine_map(state, base+span*on, b-a, tau)
    alpha = tuple(lib.exp_negative(holds[-1][1]/tau))
    denominator = (1-alpha[1], 1-alpha[0])
    need(0 < alpha[0] <= alpha[1] < 1 and denominator[0] > 0, 'strict contraction')
    center = product((state[0]-target, state[1]-target), (1/denominator[1], 1/denominator[0]))
    state = (target+center[0], target+center[1])
    nodes = [(Q(0), state)]
    for a, b, on in holds:
        state = tuple(lib.affine_map(state, base+span*on, b-a, tau))
        nodes.append((b, state))
    need(max(nodes[0][1][0], nodes[-1][1][0]) <= min(nodes[0][1][1], nodes[-1][1][1]), 'periodic endpoint closure')
    return {'contraction': alpha, 'closing_center_offset_K': center, 'closed_base_nodes': nodes,
        'closed_base_min_c': (min(v[0] for t, v in nodes), min(v[1] for t, v in nodes)),
        'closed_base_max_c': (max(v[0] for t, v in nodes), max(v[1] for t, v in nodes))}


def check_future(proof, path, radius, comfort, F, maximum):
    need(isinstance(proof, dict), 'constructive future proof required')
    i, n = proof['endpoint_index'], proof['cycle_count']
    need(type(i) is int and 0 <= i < len(path['closed_base_nodes']), 'future endpoint index')
    need(type(n) is int and 1 <= n <= maximum and n & (n-1) == 0, 'bounded power-of-two constructive count')
    t, value = path['closed_base_nodes'][i]
    need(proof['side'] in ['LOWER', 'UPPER'], 'future side')
    margin = comfort[0]-value[1]+radius[0] if proof['side'] == 'LOWER' else value[0]+radius[0]-comfort[1]
    M = max(abs(x) for x in path['closing_center_offset_K'])+radius[1]
    bound = path['contraction'][1]**n*M
    need(Q(proof['periodic_margin_lower_K']) > 0 and Q(proof['periodic_margin_lower_K']) <= margin, 'strict limit margin')
    need(Q(proof['initial_difference_upper_K']) >= M and Q(proof['transient_error_upper_K']) >= bound,
        'future transient bound')
    need(Q(proof['transient_error_upper_K']) < Q(proof['periodic_margin_lower_K']), 'strict finite-time crossing')
    expected_keys = {'endpoint_index', 'offset_time_h', 'side', 'initial_offset_K', 'phase', 'periodic_margin_lower_K',
        'cycle_count', 'time_h', 'initial_difference_upper_K', 'transient_error_upper_K', 'minimum_violation_time_claimed'}
    need(set(proof) == expected_keys and Q(proof['offset_time_h']) == t and Q(proof['time_h']) == n*F+t,
        'complete constructive time/phase record')
    need(proof['initial_offset_K'] == '0' and proof['phase'] == 'fixed_phase_aligning_periodic_weather_at_this_endpoint'
        and proof['minimum_violation_time_claimed'] is False, 'fixed allowed state/phase and no first-time claim')


def reconstruct(pin, report):
    protocol = record.checked(pin)
    need(not any(n in sys.modules for n in ['kernel', 'study']), 'primary imported by numerical audit')
    finite, terminal, inputs, card, weather = source.accepted()
    lib = record.arithmetic(True)
    C, H, heat, gains, target = [Q(card[k]) for k in ['C_kwh_K', 'H_kw_K', 'hp_on_heat_kw', 'internal_gain_kw', 'target_c']]
    tau, F, P = C/H, Q(inputs['horizon_h']), Q(inputs['weather_period_h'])
    need(F == 48 and P == 24 and F/P == 2 and F/tau <= 2, 'same repeated forcing and numerical domain')
    beta = [2*p*tau/P for p in lib.independent_pi()]
    G = tuple(lib.square_root((1/(1+beta[1]**2), 1/(1+beta[0]**2))))
    comfort = list(map(Q, card['comfort_c']))
    lookup = {(r['case_id'], Q(r['amplitude_K'])): r for r in weather}
    terminal_by_id = {r['case_id']: r for r in terminal['cases']}
    need(len(report['cases']) == 324, 'whole case matrix')
    schedules, cases, work = {}, [], Counter()
    for index, parent in enumerate(finite['cases']):
        sid, amp, rho = parent['source_case_id'], Q(parent['amplitude_K']), Q(parent['initial_half_width_K'])
        w = lookup[sid, amp]
        # Reopen every old first-horizon cover or violating point in secondary arithmetic.
        inherited = lib.check_case(parent, card, w, inputs)
        work['parent_cover_leaves_rebuilt'] += inherited['leaves']
        work['parent_violation_points_rebuilt'] += inherited['witnesses']
        work['parent_cases_rebuilt'] += 1
        air = Q(w['air_c'])
        duty = (target-air-gains/H)/(heat/H)
        L = max(Q(w['minimum_on_h'])/duty, Q(w['minimum_off_h'])/(1-duty))
        need(Q(parent['duty']) == duty and Q(parent['period_h']) == L, 'unchanged minimum period')
        if sid not in schedules:
            holds = [(h['left'], h['right'], h['on']) for h in lib.holds(L, duty, F)]
            schedules[sid] = {'source_case_id': sid, 'air_c': air, 'period_h': L, 'duty': duty,
                'minimum_on_h': Q(w['minimum_on_h']), 'minimum_off_h': Q(w['minimum_off_h']), 'scheduled_holds': len(holds),
                'on_hours': sum((b-a)*on for a, b, on in holds), **dwell(holds, Q(w['minimum_on_h']), Q(w['minimum_off_h'])),
                **path(holds, tau, target, air+gains/H, heat/H)}
        s = schedules[sid]
        radius = tuple(amp*v for v in G)
        low = (s['closed_base_min_c'][0]-radius[1], s['closed_base_min_c'][1]-radius[0])
        high = (s['closed_base_max_c'][0]+radius[0], s['closed_base_max_c'][1]+radius[1])
        periodic = 'CERTIFIED_ALL_PHASES' if low[0] >= comfort[0] and high[1] <= comfort[1] else 'VIOLATION_WITNESS' if low[1] < comfort[0] or high[0] > comfort[1] else 'BOUNDARY_UNRESOLVED'
        need(periodic == terminal_by_id[parent['case_id']]['closing_family_comfort'], 'old terminal-family result preserved')
        first = parent['status']
        status = 'REFUTED_IN_FIRST_48H' if first == 'VIOLATION_WITNESS' else 'CERTIFIED_ALL_FUTURE_TIMES' if first == periodic == 'CERTIFIED_ALL_PHASES' else 'REFUTED_AFTER_FINITE_REPETITIONS' if periodic == 'VIOLATION_WITNESS' else 'UNRESOLVED'
        proof = report['cases'][index]['finite_future_witness']
        if status == 'REFUTED_AFTER_FINITE_REPETITIONS':
            check_future(proof, s, radius, comfort, F, protocol['maximum_constructive_cycles'])
        else:
            need(proof is None, 'no invented future proof')
        cases.append({'case_id': parent['case_id'], 'source_case_id': sid, 'amplitude_K': amp, 'initial_half_width_K': rho,
            'parent_first_horizon_status': first, 'parent_closing_family_band_status': terminal_by_id[parent['case_id']]['closing_initial_band_support'],
            'weather_radius_K': radius, 'periodic_temperature_min_c': low, 'periodic_temperature_max_c': high,
            'periodic_comfort_status': periodic, 'infinite_time_comfort_status': status, 'finite_future_witness': proof,
            'repeat_dwell_status': s['repeat_dwell_status'],
            'joint_thermal_and_dwell_certified': status == 'CERTIFIED_ALL_FUTURE_TIMES' and s['repeat_dwell_status'] == 'CERTIFIED_REPEAT_DWELL'})
    counts = {'cases': len(cases), 'schedules': len(schedules), 'weather_roles': len(weather),
        'closed_endpoint_evaluations': sum(len(s['closed_base_nodes']) for s in schedules.values()),
        'parent_first_horizon_statuses': dict(Counter(c['parent_first_horizon_status'] for c in cases)),
        'schedule_dwell_statuses': dict(Counter(s['repeat_dwell_status'] for s in schedules.values())),
        'case_dwell_statuses': dict(Counter(c['repeat_dwell_status'] for c in cases)),
        'periodic_limit_statuses': dict(Counter(c['periodic_comfort_status'] for c in cases)),
        'infinite_time_statuses': dict(Counter(c['infinite_time_comfort_status'] for c in cases)),
        'joint_thermal_and_dwell_certificates': sum(c['joint_thermal_and_dwell_certified'] for c in cases),
        'constructive_future_witnesses': sum(c['finite_future_witness'] is not None for c in cases)}
    need((len(cases), len(schedules), len(weather)) == (324, 27, 108), 'complete cohort')
    expected = {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'parent_pins': source.PINS,
        'counts': counts, 'horizon_h': F, 'weather_period_h': P, 'time_constant_h': tau, 'schedules': schedules, 'cases': cases,
        'limits': protocol['limits'], 'unit_roles': protocol['unit_roles'], 'commands_retuned': False,
        'untruncated_original_cycle_repeated': False, 'phase_measured_or_reset': False, 'old_outcomes_reclassified': False,
        'new_measurements': 0, 'physical_validation': False, 'electricity_or_savings_evaluated': False,
        'native_admission': False, 'operating_authority': 'none'}
    return expected, dict(work)


def verify(report, pin, study_sha):
    expected, work = reconstruct(pin, report)
    intervals = compare(report, expected)
    return {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'study_sha256': study_sha,
        'counts': expected['counts'], 'independent_checks': work, 'independently_enclosed_intervals': intervals,
        'primary_imported': False, 'shared_source_interval_primitives_and_written_contraction_theorem': True,
        'numerical_paths': '64bit_positive_series_N_plus_decay_center_vs96bit_alternating_series_direct_periodic_propagation',
        'formal_proof_checker': False, 'physical_validation': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['capture', 'replay'])
    parser.add_argument('--freeze-sha256', required=True)
    parser.add_argument('--study-sha256', required=True)
    parser.add_argument('--audit-sha256')
    args = parser.parse_args()
    need(record.sha(record.HERE/'results/study.json') == args.study_sha256, 'external study identity')
    if args.mode == 'capture':
        record.write(record.HERE/'results/first-audit-attempt.json', {'freeze_sha256': args.freeze_sha256, 'study_sha256': args.study_sha256, 'preserve_on_failure': True})
    result = verify(record.load(record.HERE/'results/study.json'), args.freeze_sha256, args.study_sha256)
    path = record.HERE/'results/audit.json'
    if args.mode == 'capture':
        record.write(path, result)
    elif record.sha(path) != args.audit_sha256 or path.read_bytes() != record.encoded(result):
        raise ValueError('exact audit replay differs')
    print(json.dumps({'status': 'PASS', 'audit_sha256': record.sha(path), 'counts': result['counts']}, sort_keys=True))
