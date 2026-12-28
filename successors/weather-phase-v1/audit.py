"""Independent cycle maps, alternate pi identity and Decimal100 validation.

Only serialization/admission is shared; no primary scientific code is imported.
"""
import argparse
from collections import Counter
from decimal import Decimal as D, localcontext
from fractions import Fraction as Q
from functools import lru_cache
import math
import common


def need(x, reason):
    if not x:
        raise ValueError(reason)


def product(a, b):
    terms = (a[0]*b[0], a[0]*b[1], a[1]*b[0], a[1]*b[1])
    return min(terms), max(terms)


def plus(a, b):
    return a[0]+b[0], a[1]+b[1]


def independent_pi():
    parts = []
    for denominator in [2, 3]:
        x = Q(1, denominator)
        s = sum(((-1)**n*x**(2*n+1)/Q(2*n+1) for n in range(192)), Q(0))
        other = s+x**385/Q(385)
        parts.append((s, other))
    return [4*(parts[0][0]+parts[1][0]), 4*(parts[0][1]+parts[1][1])]


def independent_gain(C, H, period):
    pi = independent_pi(); beta = [2*v*C/(H*period) for v in pi]
    result = []
    for v in [beta[1], beta[0]]:
        lo, hi = Q(0), Q(1)
        for _ in range(180):
            mid = (lo+hi)/2
            if mid**2*(1+v**2) <= 1:
                lo = mid
            else:
                hi = mid
        result.append((lo, hi))
    return result[0][0], result[1][1]


@lru_cache(maxsize=4096)
def exponential(x):
    need(0 <= x <= 6, 'independent exp domain')
    terms = []
    for degree in [81, 80]:
        s = Q(0)
        for n in range(degree, -1, -1):
            s = s*(-x)+Q(1, math.factorial(n))
        terms.append(s)
    need(0 < terms[0] <= terms[1] <= 1, 'alternating exponential bounds')
    return terms


def card(air, source):
    C, H, power, target, gain = (Q(source[k]) for k in ['C_kwh_K', 'H_kw_K', 'hp_on_heat_kw', 'target_c', 'internal_gain_kw'])
    bottom, top = map(Q, source['comfort_c']); off_equilibrium = Q(air)+gain/H; on_equilibrium = off_equilibrium+power/H
    duty = H*(target-off_equilibrium)/power
    need(min(C, H, power) > 0 and off_equilibrium < bottom < target < top < on_equilibrium and 0 < duty < 1, 'independent monotonicity hypotheses')
    return C, H, off_equilibrium, on_equilibrium, duty, target, bottom, top


@lru_cache(maxsize=2048)
def base(L, p):
    C, H, B, U, d, target, _, _ = p
    if L == 0:
        return [(target, target), (target, target)]
    need(L > 0, 'independent positive period')
    on, off = exponential(H/C*d*L), exponential(H/C*(1-d)*L)
    # Fixed point of two affine maps, using p*r rather than exp(-lambda*L).
    on_heat = product((U, U), (1-on[1], 1-on[0]))
    off_heat = product((B, B), (1-off[1], 1-off[0]))
    pr = product(on, off); denominator = (1-pr[1], 1-pr[0])
    need(denominator[0] > 0, 'independent contraction denominator')
    inverse = (1/denominator[1], 1/denominator[0])
    low = product(plus(product(off, on_heat), off_heat), inverse)
    high = product(plus(on_heat, product(on, off_heat)), inverse)
    return [low, high]


@lru_cache(maxsize=2048)
def decimal_base(L, p):
    with localcontext() as ctx:
        ctx.prec = 100
        def d(q):
            return D(q.numerator)/D(q.denominator)
        C, H, B, U, duty, target, _, _ = map(d, p)
        if L == 0:
            return [Q(target), Q(target)]
        z = d(L)*H/C; on = (-z*duty).exp(); off = (-z*(1-duty)).exp()
        low = (off*U*(1-on)+B*(1-off))/(1-on*off)
        high = U+(low-U)*on
        return [Q(low), Q(high)]


def enclosed(actual, expected, label):
    need(isinstance(actual, list) and len(actual) == 2 and all(type(x) is Q for x in actual), label+' typed interval')
    need(actual[0] <= expected[0] <= expected[1] <= actual[1], label+' containment')


def check_base(t, L, p, protocol):
    need(isinstance(t, list) and len(t) == 2, 'base pair')
    alternate = base(L, p); decimal = decimal_base(L, p)
    for a, b, dec in zip(t, alternate, decimal, strict=True):
        enclosed(a, b, 'independent cycle map')
        need(a[0] <= dec <= a[1], 'Decimal100 temperature enclosure')
        need(0 <= a[1]-a[0] <= Q(protocol['temperature_interval_width_K_max']), 'temperature precision')
        need(all((x*2**64).denominator == 1 for x in a), 'outward temperature grid')


def check_query(q, L, p, A, G, protocol):
    need(set(q) == {'period_h', 'zero_is_limit_only', 'base_extrema_c', 'robust_extrema_c', 'status'}, 'query fields')
    need(q['period_h'] == L and q['zero_is_limit_only'] is (L == 0), 'query period')
    check_base(q['base_extrema_c'], L, p, protocol)
    t = q['base_extrema_c']
    expected = [[t[0][0]-A*G[1], t[0][1]-A*G[0]], [t[1][0]+A*G[0], t[1][1]+A*G[1]]]
    need(q['robust_extrema_c'] == expected, 'sharp phase envelope')
    bottom, top = p[-2:]
    low, high = expected
    verdict = 'FEASIBLE' if low[0] >= bottom and high[1] <= top else 'INFEASIBLE' if low[1] < bottom or high[0] > top else 'UNRESOLVED'
    need(q['status'] == verdict, 'phase verdict')
    return verdict


def check_reserve(r, L, p, G, protocol):
    need(r['period_h'] == L, 'reserve period')
    check_base(r['base_extrema_c'], L, p, protocol)
    low, high = r['base_extrema_c']; bottom, top = p[-2:]
    margin = [min(low[0]-bottom, top-high[1]), min(low[1]-bottom, top-high[0])]
    need(r['margin_K'] == margin, 'margin identity')
    status = 'BASE_FEASIBLE' if margin[0] >= 0 else 'BASE_INFEASIBLE' if margin[1] < 0 else 'UNRESOLVED'
    expected = [margin[0]/G[1], margin[1]/G[0]] if status == 'BASE_FEASIBLE' else None
    need(r['status'] == status and r['amplitude_ceiling_K'] == expected, 'amplitude ceiling')


def validate(study, protocol, inputs, freeze):
    need(set(study) == {'version', 'freeze_sha256', 'source_binding_sha256', 'status', 'pi_interval', 'daily_temperature_gain', 'limits', 'cases', 'reserves', 'legacy_witness_reserves', 'counts', 'new_measurements', 'physical_validation', 'finite_horizon_inventory_matching', 'electricity_or_savings_evaluated', 'new_downstream_offer_admission', 'operating_authority'}, 'study fields')
    need(study['version'] == common.VERSION and study['freeze_sha256'] == freeze and study['source_binding_sha256'] == common.sha(common.HERE/'source-binding.json') and study['status'] == 'PASS', 'study binding/status')
    need(study['new_measurements'] == 0 and type(study['new_measurements']) is int and study['operating_authority'] == 'none', 'observation/authority boundary')
    need(all(study[k] is False for k in ['physical_validation', 'finite_horizon_inventory_matching', 'electricity_or_savings_evaluated', 'new_downstream_offer_admission']), 'qualification flags')
    source = common.load(common.OWNER/inputs['source_inputs']); old = common.load(common.OWNER/inputs['source_study'])
    C, H = Q(source['C_kwh_K']), Q(source['H_kw_K'])
    enclosed(study['pi_interval'], independent_pi(), 'alternate pi')
    need(study['pi_interval'][1]-study['pi_interval'][0] <= Q(1, 2**119), 'pi precision')
    G = study['daily_temperature_gain']; enclosed(G, independent_gain(C, H, Q(inputs['weather_period_h'])), 'independent gain')
    need(0 < G[0] <= G[1] < 1 and G[1]-G[0] <= Q(1, 2**99), 'gain precision')
    amplitudes = list(map(Q, inputs['outdoor_amplitude_K']))
    expected_keys = [(Q(a), A) for a in source['air_c'] for A in amplitudes]
    need([(r['air_c'], r['amplitude_K']) for r in study['limits']] == expected_keys, 'limit coverage/order')
    queries = 0; boundaries = 0
    for r in study['limits']:
        need(set(r) == {'air_c', 'amplitude_K', 'status', 'period_bracket_h', 'queries'}, 'limit fields')
        p = card(r['air_c'], source); A = r['amplitude_K']; qs = r['queries']; queries += len(qs)
        need(qs, 'empty period history')
        initial = check_query(qs[0], Q(0), p, A, G, protocol)
        if initial == 'INFEASIBLE':
            need(len(qs) == 1 and r['period_bracket_h'] is None and r['status'] == 'NO_POSITIVE_PERIOD', 'zero-limit refusal')
            continue
        need(initial == 'FEASIBLE' and len(qs) >= 2 and r['status'] == 'BRACKETED', 'bracket status')
        lo, hi = Q(0), Q(protocol['upper_period_h'])
        need(check_query(qs[1], hi, p, A, G, protocol) == 'INFEASIBLE', 'global upper endpoint')
        for q in qs[2:]:
            need(hi-lo > Q(protocol['period_bracket_width_h']), 'extra bisection')
            mid = (lo+hi)/2; status = check_query(q, mid, p, A, G, protocol)
            need(status in ['FEASIBLE', 'INFEASIBLE'], 'unresolved query')
            if status == 'FEASIBLE':
                lo = mid
            else:
                hi = mid
        need(r['period_bracket_h'] == [lo, hi] and hi-lo <= Q(protocol['period_bracket_width_h']) and len(qs)-2 <= protocol['maximum_bisections'], 'boundary replay')
        boundaries += 1
    need(len(study['cases']) == protocol['cases'] and len(study['reserves']) == protocol['amplitude_reserve_cases'], 'case counts')
    case_index = 0; legacy_index = 0
    for i, old_case in enumerate(old['dwell_cases']):
        air = Q(old_case['profile_id'][4:]); p = card(air, source)
        on, off = old_case['minimum_on_h'], old_case['minimum_off_h']; L = max(on/p[4], off/(1-p[4]))
        identity = {'case_id': old_case['case_id'], 'air_c': air, 'minimum_on_h': on, 'minimum_off_h': off}
        r = study['reserves'][i]
        need(set(r) == set(identity)|{'period_h', 'base_extrema_c', 'margin_K', 'amplitude_ceiling_K', 'status'}, 'reserve fields')
        need(all(r[k] == v for k, v in identity.items()) and L == old_case['minimum_period_h'], 'source identity')
        check_reserve(r, L, p, G, protocol)
        if old_case['feasible_witness'] is not None:
            legacy = study['legacy_witness_reserves'][legacy_index]; legacy_index += 1
            need(set(legacy) == set(r) and all(legacy[k] == v for k, v in identity.items()), 'legacy identity')
            check_reserve(legacy, old_case['feasible_witness']['period_h'], p, G, protocol)
        for A in amplitudes:
            case = study['cases'][case_index]; case_index += 1
            need(set(case) == set(identity)|{'amplitude_K', 'minimum_period_query', 'status'}, 'case fields')
            need(all(case[k] == v for k, v in identity.items()) and case['amplitude_K'] == A, 'case matrix/order')
            status = check_query(case['minimum_period_query'], L, p, A, G, protocol)
            need(case['status'] == status, 'case status mirror')
            if A == 0:
                need(status == old_case['status'], 'zero-amplitude source result')
    need(legacy_index == len(study['legacy_witness_reserves']) == protocol['retained_legacy_witnesses'], 'legacy witness coverage')
    counts = {'cases': case_index, 'reserves': len(old['dwell_cases']), 'legacy_witnesses': legacy_index, 'limits': len(expected_keys), 'period_queries': queries,
              'by_amplitude_K': {str(A): dict(Counter(c['status'] for c in study['cases'] if c['amplitude_K'] == A)) for A in amplitudes}}
    need(study['counts'] == counts, 'count identities')
    return {'status': 'PASS', 'counts': counts, 'independent_period_boundary_certificates': boundaries,
            'rational_and_Decimal100_base_checks': queries+case_index+len(old['dwell_cases'])+legacy_index,
            'primary_scientific_modules_imported': False, 'formal_proof_assistant': False, 'physical_validation': False}


def main():
    p = argparse.ArgumentParser(); p.add_argument('mode', choices=['capture', 'replay']); p.add_argument('--freeze-sha256', required=True)
    p.add_argument('--study-sha256', required=True); p.add_argument('--audit-sha256'); a = p.parse_args()
    protocol = common.checked(a.freeze_sha256); path = common.HERE/'results/audit.json'
    if a.mode == 'capture' and path.exists():
        raise ValueError('preserve first audit')
    need(common.sha(common.HERE/'results/study.json') == a.study_sha256, 'external study mismatch')
    if a.mode == 'replay':
        need(common.sha(path) == a.audit_sha256, 'external audit mismatch')
    result = dict(validate(common.load(common.HERE/'results/study.json'), protocol, common.load(common.HERE/'inputs.json'), a.freeze_sha256),
                  version=common.VERSION, freeze_sha256=a.freeze_sha256, study_sha256=a.study_sha256)
    if a.mode == 'capture':
        common.write(path, result)
    else:
        need(common.encoded(result) == path.read_bytes(), 'exact audit replay')
    print({'mode': a.mode, 'status': result['status'], 'sha256': common.sha(path), 'base_checks': result['rational_and_Decimal100_base_checks']})


if __name__ == '__main__':
    main()
