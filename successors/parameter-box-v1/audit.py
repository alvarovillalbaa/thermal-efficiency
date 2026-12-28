"""Independent tape, corner residual, mean-obstruction and source join audit."""
import argparse
from fractions import Fraction as Q
import json
import independent
import record


def evaluate(s, pin, study_sha, p):
    heat, repeat, finite, inputs, card = record.parents()
    H, C, g, power = [Q(card[n]) for n in ['H_kw_K', 'C_kwh_K', 'internal_gain_kw', 'hp_on_heat_kw']]
    low, high = map(Q, card['comfort_c'])
    horizon = Q(inputs['horizon_h'])
    if min(H, C) <= 0 or min(g, power) < 0 or horizon != 48 or Q(inputs['weather_period_h']) != 24:
        raise ValueError('secondary unchanged source plant/periods')
    tapes = []
    for key, row in repeat['schedules'].items():
        on, holds = independent.tape(row['period_h'], row['duty'], horizon)
        if on != Q(row['on_hours']) or holds != row['scheduled_holds'] or row['source_case_id'] != key:
            raise ValueError('secondary complete source tape')
        tapes.append({'source_case_id': key, 'source_schedule_sha256': record.digest(row), 'on_hours': on,
            'scheduled_holds': holds, 'mean_net_input_kw': (g*horizon+power*on)/horizon,
            'maximum_absolute_net_input_kw': max(abs(g), abs(g+power)), 'repeat_dwell_status': row['repeat_dwell_status']})
    cases, roles = [], []
    by = {t['source_case_id']: t for t in tapes}
    finite_by, repeat_by = [{r['case_id']: r for r in obj['cases']} for obj in [finite, repeat]]
    for old in heat['cases']:
        f, r = finite_by[old['case_id']], repeat_by[old['case_id']]
        if old['parent_finite_case_sha256'] != record.digest(f) or any(old[n] != f[n] or old[n] != r[n] for n in ['case_id', 'source_case_id', 'amplitude_K', 'initial_half_width_K']):
            raise ValueError('secondary inherited case/source join')
        failed = old['status'] == 'NO_NONNEGATIVE_ROBUST_RADIUS'
        if failed != (f['status'] == 'VIOLATION_WITNESS') or old['zero_disturbance_admitted'] == failed:
            raise ValueError('secondary source nominal status')
        D = None if failed else Q(old['radius_interval_kw'][0])
        case = {'case_id': old['case_id'], 'source_case_id': old['source_case_id'], 'air_c': Q(f['air_c']),
            'amplitude_K': Q(old['amplitude_K']), 'initial_half_width_K': Q(old['initial_half_width_K']),
            'nominal_failure': failed, 'source_heat_case_sha256': record.digest(old), 'source_finite_case_sha256': record.digest(f),
            'source_repeat_case_sha256': record.digest(r), 'certified_net_heat_lower_kw': D, 'repeat_dwell_status': old['repeat_dwell_status']}
        tape = by[case['source_case_id']]
        case['frontier'] = None if failed else independent.frontier(H, low, high, case['air_c'], case['amplitude_K'], tape['maximum_absolute_net_input_kw'], D)
        i = len(cases)
        cases.append(case)
        for shape in p['box_shapes']:
            for rho in p['relative_radii']:
                c, h = Q(rho)*Q(shape['capacitance_fraction']), Q(rho)*Q(shape['conductance_fraction'])
                answer = independent.classify(H, C, low, high, case['air_c'], tape['mean_net_input_kw'],
                    tape['maximum_absolute_net_input_kw'], D, case['frontier'], c, h, failed)
                roles.append({'role_id': len(roles), 'case_index': i, 'shape': shape['id'], 'relative_radius': Q(rho),
                    'capacitance_relative_half_width': c, 'conductance_relative_half_width': h,
                    'capacitance_interval_kwh_K': [C-C*c, C+C*c], 'conductance_interval_kw_K': [H-H*h, H+H*h], **answer})
    counts = record.counts(cases, tapes, roles)
    expected = {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'parent_pins': record.PINS,
        'source_heat_cases_sha256': record.digest(heat['cases']), 'source_repeat_cases_sha256': record.digest(repeat['cases']),
        'source_finite_cases_sha256': record.digest(finite['cases']), 'source_card_sha256': record.digest(card),
        'counts': counts, 'tapes': tapes, 'cases': cases, 'roles': roles, 'units': p['units'], 'limits': p['limits'],
        'new_measurements': 0, 'physical_parameter_uncertainty_identified': False, 'physical_validation': False,
        'maximal_actual_parameter_radius_identified': False, 'plant_or_commands_retuned': False, 'feedback_controller_added': False,
        'old_outcomes_reclassified': False, 'electricity_or_savings_evaluated': False, 'native_or_consumer_admission': False,
        'time_varying_capacitance_claimed': False, 'operating_authority': 'none'}
    if record.encoded(expected) != record.encoded(s):
        raise ValueError('secondary complete parameter-box report mismatch')
    if any(counts[n] != v for n, v in p['cohort'].items()):
        raise ValueError('secondary whole parameter-box cohort')
    return {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'study_sha256': study_sha, 'counts': counts,
        'tape_holds_independently_reconstructed': sum(t['scheduled_holds'] for t in tapes),
        'closed_frontiers_independently_rebuilt': counts['closed_frontiers'], 'whole_box_corner_bounds_rebuilt': len(roles)-302*18,
        'source_case_joins_rebuilt': len(cases), 'primary_kernel_source_or_study_imported': False,
        'shared': 'Strict I/O,parent data,Fraction,metadata counting and written theory', 'physical_validation': False, 'formal_proof_checker': False}


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256', required=True)
    cli.add_argument('--audit-sha256')
    args = cli.parse_args()
    p = record.checked(args.freeze_sha256)
    if record.sha(record.HERE/'results/study.json') != args.study_sha256:
        raise ValueError('external study identity')
    if args.mode == 'capture':
        record.write(record.HERE/'results/first-audit-attempt.json', {'study_sha256': args.study_sha256, 'preserve_on_failure': True})
    result = evaluate(record.load(record.HERE/'results/study.json'), args.freeze_sha256, args.study_sha256, p)
    path = record.HERE/'results/audit.json'
    if args.mode == 'capture':
        record.write(path, result)
    elif record.sha(path) != args.audit_sha256 or path.read_bytes() != record.encoded(result):
        raise ValueError('exact secondary parameter-box replay differs')
    print(json.dumps({'status': 'PASS', 'sha256': record.sha(path), 'counts': result['counts']}, sort_keys=True))
