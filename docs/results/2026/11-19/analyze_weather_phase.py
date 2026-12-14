"""Deterministic exact table extraction; no new thermal solves."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent; OWNER = OUT.parents[3]; STAGE = OWNER/'successors/weather-phase-v1'
sys.path.insert(0, str(STAGE))
import common

FREEZE = 'df0e94591c610be0e4979ee5872ca90af31880ecbb9a334feeaecbd9bce0ce58'
STUDY = '6e74d8af38dd3b23be73e4916cfb96de821d19c7e5582056e658506201532b2c'
AUDIT = 'f4d03603e14aedfbc94457ca307e5d81e328d66b11765d2f502be64e4f5ce94f'


def display(q, upper=False, places=8):
    scale = 10**places
    n = -((-q.numerator*scale)//q.denominator) if upper else q.numerator*scale//q.denominator
    sign = '-' if n < 0 else ''; n = abs(n)
    return sign+str(n//scale)+'.'+str(n%scale).zfill(places)


def bounds(q):
    return ['', '', '', ''] if q is None else [str(q[0]), str(q[1]), display(q[0]), display(q[1], upper=True)]


def csv_bytes(rows):
    f = io.StringIO(newline=''); w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
    return f.getvalue().encode()


def analyze():
    common.checked(FREEZE)
    assert common.sha(STAGE/'results/study.json') == STUDY and common.sha(STAGE/'results/audit.json') == AUDIT
    s = common.load(STAGE/'results/study.json'); a = common.load(STAGE/'results/audit.json')
    assert s['status'] == a['status'] == 'PASS' and a['study_sha256'] == STUDY
    limits = []
    for r in s['limits']:
        lo, hi, out_lo, out_hi = bounds(r['period_bracket_h'])
        cases = [c for c in s['cases'] if c['air_c'] == r['air_c'] and c['amplitude_K'] == r['amplitude_K']]
        limits.append({'air_c_exact': str(r['air_c']), 'amplitude_K_exact': str(r['amplitude_K']), 'status': r['status'],
            'period_lower_h_exact': lo, 'period_upper_h_exact': hi, 'period_lower_h_out8': out_lo, 'period_upper_h_out8': out_hi,
            'feasible_dwell_pairs': sum(c['status'] == 'FEASIBLE' for c in cases), 'excluded_dwell_pairs': sum(c['status'] == 'INFEASIBLE' for c in cases)})
    cases = []
    for c in s['cases']:
        q = c['minimum_period_query']; t = q['robust_extrema_c']
        cases.append({'case_id': c['case_id'], 'air_c_exact': str(c['air_c']), 'amplitude_K_exact': str(c['amplitude_K']),
            'on_min_h_exact': str(c['minimum_on_h']), 'off_min_h_exact': str(c['minimum_off_h']), 'period_h_exact': str(q['period_h']),
            'status': c['status'], 'robust_Tmin_lower_c_exact': str(t[0][0]), 'robust_Tmin_upper_c_exact': str(t[0][1]),
            'robust_Tmax_lower_c_exact': str(t[1][0]), 'robust_Tmax_upper_c_exact': str(t[1][1])})
    tables = {'weather-phase-limits.csv': limits, 'weather-phase-cases.csv': cases}
    for field, filename in [('reserves', 'weather-phase-reserves.csv'), ('legacy_witness_reserves', 'weather-phase-legacy.csv')]:
        rows = []
        for r in s[field]:
            lo, hi, out_lo, out_hi = bounds(r['amplitude_ceiling_K'])
            rows.append({'case_id': r['case_id'], 'air_c_exact': str(r['air_c']), 'period_h_exact': str(r['period_h']), 'status': r['status'],
                'margin_lower_K_exact': str(r['margin_K'][0]), 'margin_upper_K_exact': str(r['margin_K'][1]),
                'amplitude_ceiling_lower_K_exact': lo, 'amplitude_ceiling_upper_K_exact': hi,
                'amplitude_ceiling_lower_K_out8': out_lo, 'amplitude_ceiling_upper_K_out8': out_hi})
        tables[filename] = rows
    payloads = {n: csv_bytes(rows) for n, rows in tables.items()}
    gain = s['daily_temperature_gain']; old_max = max(r['amplitude_ceiling_K'][1] for r in s['legacy_witness_reserves'])
    result = {'version': common.VERSION, 'status': 'PASS', 'pins': {'freeze': FREEZE, 'study': STUDY, 'audit': AUDIT},
        'counts': s['counts'], 'daily_temperature_gain_exact': gain, 'daily_temperature_gain_out8': [display(gain[0]), display(gain[1], upper=True)],
        'legacy_max_amplitude_ceiling_K_upper_exact': old_max, 'legacy_max_amplitude_ceiling_K_upper_out8': display(old_max, upper=True),
        'legacy_witnesses_not_robust_to_1K_amplitude': sum(r['amplitude_ceiling_K'][1] < 1 for r in s['legacy_witness_reserves']),
        'limit_display': limits, 'independent_audit_base_checks': a['rational_and_Decimal100_base_checks'],
        'CSV': {n: {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw), 'rows': len(tables[n])} for n, raw in payloads.items()},
        'new_observations': 0, 'physical_validation': False, 'new_downstream_offer_admission': False,
        'scope': 'Universal phase in bounded steady RC response; finite initialization, varying COP, electricity and real weather remain unqualified.'}
    return result, tables, payloads


def main():
    p = argparse.ArgumentParser(); p.add_argument('--check', action='store_true'); a = p.parse_args()
    result, tables, payloads = analyze(); payloads['weather-phase-analysis.json'] = common.encoded(result)
    for n, raw in payloads.items():
        if a.check:
            assert (OUT/n).read_bytes() == raw, n
        else:
            with (OUT/n).open('xb') as f: f.write(raw)
    print({'status': 'PASS', 'tables': {n: len(rows) for n, rows in tables.items()}, 'legacy_1K_failures': result['legacy_witnesses_not_robust_to_1K_amplitude']})


if __name__ == '__main__':
    main()
