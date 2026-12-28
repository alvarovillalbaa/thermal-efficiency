"""Complete unchanged324-role repeat census; no finite tape retuning."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import json
import kernel
import record
import source


def run(pin, protocol):
    finite, terminal, inputs, card, weather = source.accepted()
    C, H, heat, gains, target = [Q(card[k]) for k in ['C_kwh_K', 'H_kw_K', 'hp_on_heat_kw', 'internal_gain_kw', 'target_c']]
    tau, horizon, period = C/H, Q(inputs['horizon_h']), Q(inputs['weather_period_h'])
    assert horizon/period == 2
    comfort = list(map(Q, card['comfort_c']))
    old_terminal = {r['case_id']: r for r in terminal['cases']}
    lookup = {(r['case_id'], Q(r['amplitude_K'])): r for r in weather}
    lib = record.arithmetic()
    G = tuple(lib.gain(tau, period))
    schedules, cases = {}, []
    for parent in finite['cases']:
        sid, amp, rho = parent['source_case_id'], Q(parent['amplitude_K']), Q(parent['initial_half_width_K'])
        w = lookup[sid, amp]
        air, L, duty = Q(parent['air_c']), Q(parent['period_h']), Q(parent['duty'])
        if sid not in schedules:
            holds = [(h['left_h'], h['right_h'], h['on']) for h in lib.schedule(L, duty, horizon)]
            schedules[sid] = {'source_case_id': sid, 'air_c': air, 'period_h': L, 'duty': duty,
                'minimum_on_h': Q(w['minimum_on_h']), 'minimum_off_h': Q(w['minimum_off_h']), 'scheduled_holds': len(holds),
                'on_hours': sum((b-a)*on for a, b, on in holds),
                **kernel.cyclic_dwell(holds, Q(w['minimum_on_h']), Q(w['minimum_off_h'])),
                **kernel.path(holds, tau, target, air+gains/H, heat/H)}
        s = schedules[sid]
        assert s['period_h'] == L and s['duty'] == duty and s['air_c'] == air
        radius = tuple(amp*g for g in G)
        limit = kernel.limit_status(s, radius, comfort)
        assert limit['periodic_comfort_status'] == old_terminal[parent['case_id']]['closing_family_comfort']
        status = kernel.future_status(parent['status'], limit['periodic_comfort_status'])
        witness = kernel.future_witness(s, radius, comfort, horizon, protocol['maximum_constructive_cycles']) if status == 'REFUTED_AFTER_FINITE_REPETITIONS' else None
        cases.append({'case_id': parent['case_id'], 'source_case_id': sid, 'amplitude_K': amp, 'initial_half_width_K': rho,
            'parent_first_horizon_status': parent['status'], 'parent_closing_family_band_status': old_terminal[parent['case_id']]['closing_initial_band_support'],
            'weather_radius_K': radius, **limit, 'infinite_time_comfort_status': status, 'finite_future_witness': witness,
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
    assert len(cases) == 324 and len(schedules) == 27 and len(weather) == 108
    return {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'parent_pins': source.PINS,
        'counts': counts, 'horizon_h': horizon, 'weather_period_h': period, 'time_constant_h': tau,
        'schedules': schedules, 'cases': cases, 'limits': protocol['limits'], 'unit_roles': protocol['unit_roles'],
        'commands_retuned': False, 'untruncated_original_cycle_repeated': False, 'phase_measured_or_reset': False,
        'old_outcomes_reclassified': False, 'new_measurements': 0, 'physical_validation': False,
        'electricity_or_savings_evaluated': False, 'native_admission': False, 'operating_authority': 'none'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['capture', 'replay'])
    parser.add_argument('--freeze-sha256', required=True)
    parser.add_argument('--study-sha256')
    args = parser.parse_args()
    protocol = record.checked(args.freeze_sha256)
    if args.mode == 'capture':
        record.write(record.HERE/'results/first-study-attempt.json', {'freeze_sha256': args.freeze_sha256, 'preserve_on_failure': True})
    result = run(args.freeze_sha256, protocol)
    path = record.HERE/'results/study.json'
    if args.mode == 'capture':
        record.write(path, result)
    elif record.sha(path) != args.study_sha256 or path.read_bytes() != record.encoded(result):
        raise ValueError('exact study replay differs')
    print(json.dumps({'status': 'PASS', 'study_sha256': record.sha(path), 'counts': result['counts']}, sort_keys=True))
