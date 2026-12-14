"""Write-once authored cycle study and byte-exact replay."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import time
import common
import kernel


def run(protocol, inputs, freeze):
    began = time.monotonic(); profiles = []; cases = []; energy_rows = []
    for air in inputs['air_c']:
        try:
            p = kernel.profile(air, inputs); bound = kernel.period_limit(p, protocol)
        except ValueError as exc:
            identity = 'air_'+str(air)
            profiles.append({'profile_id': identity, 'status': 'ERROR', 'error': str(exc)})
            for on in inputs['minimum_on_h']:
                for off in inputs['minimum_off_h']:
                    identity_case = identity+'-on'+str(Q(on))+'-off'+str(Q(off))
                    cases.append({'case_id': identity_case, 'profile_id': identity, 'status': 'ERROR', 'error': 'profile unavailable'})
                    for energy in map(Q, inputs['startup_energy_kwh']):
                        energy_rows.append({'case_id': identity_case, 'startup_energy_kwh': energy, 'status': 'UNAVAILABLE_ERROR', 'optimum': None, 'witness': None})
            continue
        profiles.append(dict(bound, status='PASS'))
        for on in map(Q, inputs['minimum_on_h']):
            for off in map(Q, inputs['minimum_off_h']):
                try:
                    case = kernel.dwell_case(p, bound, on, off, protocol)
                except ValueError as exc:
                    case = {'case_id': p['id']+'-on'+str(on)+'-off'+str(off), 'profile_id': p['id'], 'status': 'ERROR', 'error': str(exc)}
                cases.append(case)
                for energy in map(Q, inputs['startup_energy_kwh']):
                    energy_rows.append(kernel.startup(case, bound, p, energy))
        if time.monotonic()-began > protocol['phase_wall_seconds']:
            raise ValueError('180s phase cap')
    errors = sum(p['status'] != 'PASS' for p in profiles)+sum(c['status'] in ('ERROR', 'UNRESOLVED') for c in cases)
    return {'version': common.VERSION, 'freeze_sha256': freeze, 'source_binding_sha256': common.sha(common.HERE/'source-binding.json'),
            'status': 'PASS' if errors == 0 else 'FAIL', 'profiles': profiles, 'dwell_cases': cases, 'startup_rows': energy_rows,
            'counts': {'profiles': len(profiles), 'dwell_cases': len(cases), 'startup_rows': len(energy_rows),
                       'dwell_statuses': dict(Counter(c['status'] for c in cases)),
                       'startup_statuses': dict(Counter(c['status'] for c in energy_rows))},
            'new_measurements': 0, 'equipment_calibration': False, 'physical_validation': False, 'annual_efficiency': False,
            'new_downstream_offer_admission': False, 'operating_authority': 'none', 'finite_hardware_commands_emitted': False,
            'source_trajectories_replayed': False, 'conditional_periodic_model': True}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('capture', 'replay'))
    parser.add_argument('--freeze-sha256', required=True); parser.add_argument('--study-sha256'); args = parser.parse_args()
    protocol = common.checked(args.freeze_sha256); path = common.HERE/'results/study.json'
    if args.mode == 'capture' and path.exists():
        raise ValueError('preserve first capture')
    if args.mode == 'replay' and common.sha(path) != args.study_sha256:
        raise ValueError('external study mismatch')
    result = run(protocol, common.load(common.HERE/'inputs.json'), args.freeze_sha256)
    if args.mode == 'capture':
        common.write(path, result)
    elif common.encoded(result) != path.read_bytes():
        raise ValueError('exact replay mismatch')
    print({'mode': args.mode, 'status': result['status'], 'counts': result['counts'], 'sha256': common.sha(path)})
    if result['status'] != 'PASS':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
