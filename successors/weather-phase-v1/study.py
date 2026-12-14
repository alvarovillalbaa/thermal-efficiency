"""Write-once locally registered weather-phase matrix and exact replay."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import time
import common
import kernel


def run(protocol, inputs, freeze):
    began = time.monotonic()
    source = common.load(common.OWNER/inputs['source_inputs']); old = common.load(common.OWNER/inputs['source_study'])
    G = kernel.gain(Q(source['C_kwh_K']), Q(source['H_kw_K']), Q(inputs['weather_period_h']))
    limits = []; cases = []; reserves = []; legacy = []
    for air in source['air_c']:
        p = kernel.profile(air, source)
        for A in map(Q, inputs['outdoor_amplitude_K']):
            limits.append(kernel.limit(p, A, G, protocol))
        selected = [c for c in old['dwell_cases'] if c['profile_id'] == 'air_'+str(air)]
        if len(selected) != 9:
            raise ValueError('source dwell coverage')
        for c in selected:
            on, off = c['minimum_on_h'], c['minimum_off_h']
            L = max(on/p['d'], off/(1-p['d']))
            if L != c['minimum_period_h']:
                raise ValueError('inherited period changed')
            identity = {'case_id': c['case_id'], 'air_c': Q(air), 'minimum_on_h': on, 'minimum_off_h': off}
            reserves.append(dict(identity, **kernel.reserve(L, p, G)))
            if c['feasible_witness'] is not None:
                legacy.append(dict(identity, **kernel.reserve(c['feasible_witness']['period_h'], p, G)))
            for A in map(Q, inputs['outdoor_amplitude_K']):
                q = kernel.query(L, p, A, G)
                if A == 0 and q['status'] != c['status']:
                    raise ValueError('zero-amplitude source mismatch')
                cases.append(dict(identity, amplitude_K=A, minimum_period_query=q, status=q['status']))
        if time.monotonic()-began > protocol['phase_wall_seconds']:
            raise ValueError('phase wall cap')
    by_amplitude = {str(A): dict(Counter(c['status'] for c in cases if c['amplitude_K'] == Q(A))) for A in inputs['outdoor_amplitude_K']}
    return {'version': common.VERSION, 'freeze_sha256': freeze, 'source_binding_sha256': common.sha(common.HERE/'source-binding.json'),
            'status': 'PASS', 'pi_interval': kernel.pi_bounds(), 'daily_temperature_gain': G,
            'limits': limits, 'cases': cases, 'reserves': reserves, 'legacy_witness_reserves': legacy,
            'counts': {'cases': len(cases), 'reserves': len(reserves), 'legacy_witnesses': len(legacy), 'limits': len(limits),
                       'period_queries': sum(len(v['queries']) for v in limits), 'by_amplitude_K': by_amplitude},
            'new_measurements': 0, 'physical_validation': False, 'finite_horizon_inventory_matching': False,
            'electricity_or_savings_evaluated': False, 'new_downstream_offer_admission': False, 'operating_authority': 'none'}


def main():
    p = argparse.ArgumentParser(); p.add_argument('mode', choices=['capture', 'replay']); p.add_argument('--freeze-sha256', required=True); p.add_argument('--study-sha256')
    a = p.parse_args(); protocol = common.checked(a.freeze_sha256); path = common.HERE/'results/study.json'
    if a.mode == 'capture' and path.exists():
        raise ValueError('preserve first capture')
    if a.mode == 'replay' and common.sha(path) != a.study_sha256:
        raise ValueError('external study mismatch')
    result = run(protocol, common.load(common.HERE/'inputs.json'), a.freeze_sha256)
    if a.mode == 'capture':
        common.write(path, result)
    elif common.encoded(result) != path.read_bytes():
        raise ValueError('exact replay mismatch')
    print({'mode': a.mode, 'status': result['status'], 'counts': result['counts'], 'sha256': common.sha(path)})


if __name__ == '__main__':
    main()
