"""Complete constant C/H uncertainty boxes under unchanged repeated heat."""
import argparse
from fractions import Fraction as Q
import json
import kernel
import record
import source

FLAGS = {'new_measurements': 0, 'physical_parameter_uncertainty_identified': False, 'physical_validation': False,
    'maximal_actual_parameter_radius_identified': False, 'plant_or_commands_retuned': False, 'feedback_controller_added': False,
    'old_outcomes_reclassified': False, 'electricity_or_savings_evaluated': False, 'native_or_consumer_admission': False,
    'time_varying_capacitance_claimed': False, 'operating_authority': 'none'}


def run(pin, p):
    heat, repeat, finite, inputs, card, tapes, cases = source.inputs()
    H, C = Q(card['H_kw_K']), Q(card['C_kwh_K'])
    low, high = map(Q, card['comfort_c'])
    by = {t['source_case_id']: t for t in tapes}
    roles = []
    for i, case in enumerate(cases):
        tape = by[case['source_case_id']]
        D = case['certified_net_heat_lower_kw']
        case['frontier'] = None if case['nominal_failure'] else kernel.frontier(H, low, high, case['air_c'],
            case['amplitude_K'], tape['maximum_absolute_net_input_kw'], D)
        for shape in p['box_shapes']:
            for rho in p['relative_radii']:
                c, h = [Q(rho)*Q(shape[n]) for n in ['capacitance_fraction', 'conductance_fraction']]
                answer = kernel.classify(H, C, low, high, case['air_c'], tape['mean_net_input_kw'], D, case['frontier'], c, h, case['nominal_failure'])
                roles.append({'role_id': len(roles), 'case_index': i, 'shape': shape['id'], 'relative_radius': Q(rho),
                    'capacitance_relative_half_width': c, 'conductance_relative_half_width': h,
                    'capacitance_interval_kwh_K': [C*(1-c), C*(1+c)], 'conductance_interval_kw_K': [H*(1-h), H*(1+h)], **answer})
    counts = record.counts(cases, tapes, roles)
    if any(counts[n] != v for n, v in p['cohort'].items()):
        raise ValueError('whole registered parameter-box cohort')
    return {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'parent_pins': record.PINS,
        'source_heat_cases_sha256': record.digest(heat['cases']), 'source_repeat_cases_sha256': record.digest(repeat['cases']),
        'source_finite_cases_sha256': record.digest(finite['cases']), 'source_card_sha256': record.digest(card),
        'counts': counts, 'tapes': tapes, 'cases': cases, 'roles': roles, 'units': p['units'], 'limits': p['limits'], **FLAGS}


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256')
    args = cli.parse_args()
    p = record.checked(args.freeze_sha256)
    if args.mode == 'capture':
        record.write(record.HERE/'results/first-study-attempt.json', {'freeze_sha256': args.freeze_sha256, 'preserve_on_failure': True})
    result = run(args.freeze_sha256, p)
    path = record.HERE/'results/study.json'
    if args.mode == 'capture':
        record.write(path, result)
    elif record.sha(path) != args.study_sha256 or path.read_bytes() != record.encoded(result):
        raise ValueError('exact parameter-box study replay differs')
    print(json.dumps({'status': 'PASS', 'sha256': record.sha(path), 'counts': result['counts']}, sort_keys=True))
