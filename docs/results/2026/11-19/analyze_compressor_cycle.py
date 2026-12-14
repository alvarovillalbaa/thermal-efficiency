"""Postcapture exact tables and selected examples;no new cycle solves."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent; OWNER = OUT.parents[3]
STAGE = OWNER/'successors/compressor-cycle-v1'
sys.path.insert(0, str(STAGE))
import common

FREEZE = 'caa56a28f3515ba33a5a01b6f411b5cfe7ee04aef50e01b59f419d91f991bfb7'
STUDY = '028673262187ee7bffd1c998d79051f0cb2a1e1db5ba7defc06cac5d4302d26a'
AUDIT = 'e1aaaeabe1d7eaf61d1b87e2d6c7442bb3ee30057b968bcf94465489f14f8aa0'


def decimal_bound(value, places=6, upper=False):
    scale = 10**places
    integer = -((-value.numerator*scale)//value.denominator) if upper else value.numerator*scale//value.denominator
    sign = '-' if integer < 0 else ''; integer = abs(integer)
    return sign+str(integer//scale)+'.'+str(integer%scale).zfill(places)


def csv_bytes(rows):
    stream = io.StringIO(newline=''); writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    return stream.getvalue().encode()


def analyze():
    common.checked(FREEZE)
    assert common.sha(STAGE/'results/study.json') == STUDY and common.sha(STAGE/'results/audit.json') == AUDIT
    study = common.load(STAGE/'results/study.json'); audit = common.load(STAGE/'results/audit.json')
    assert study['status'] == audit['status'] == 'PASS' and audit['study_sha256'] == STUDY
    profiles = []; cases = []; energy = []
    for bound in study['profiles']:
        p = bound['profile']; identity = p['id']; lo, hi = bound['period_bracket_h']; el, eh = bound['break_even_startup_kwh']
        subset = [c for c in study['dwell_cases'] if c['profile_id'] == identity]
        profiles.append({'profile_id': identity, 'air_c': str(p['air_c']), 'COP_exact': str(p['cop']), 'duty_exact': str(p['duty']),
                         'period_lower_h_exact': str(lo), 'period_upper_h_exact': str(hi),
                         'period_lower_h_out6': decimal_bound(lo), 'period_upper_h_out6': decimal_bound(hi, upper=True),
                         'break_even_lower_kwh_exact': str(el), 'break_even_upper_kwh_exact': str(eh),
                         'break_even_lower_kwh_out6': decimal_bound(el), 'break_even_upper_kwh_out6': decimal_bound(eh, upper=True),
                         'feasible_dwell_cases': sum(c['status'] == 'FEASIBLE' for c in subset),
                         'infeasible_dwell_cases': sum(c['status'] == 'INFEASIBLE' for c in subset)})
    for c in study['dwell_cases']:
        t = c['minimum_period_query']['temperatures']; witness = c['feasible_witness']
        cases.append({'case_id': c['case_id'], 'profile_id': c['profile_id'], 'minimum_on_h_exact': str(c['minimum_on_h']),
                      'minimum_off_h_exact': str(c['minimum_off_h']), 'minimum_period_h_exact': str(c['minimum_period_h']),
                      'status': c['status'], 'minimum_cycle_Tmin_lower_c_exact': str(t['min_c'][0]),
                      'minimum_cycle_Tmin_upper_c_exact': str(t['min_c'][1]), 'minimum_cycle_Tmax_lower_c_exact': str(t['max_c'][0]),
                      'minimum_cycle_Tmax_upper_c_exact': str(t['max_c'][1]),
                      'witness_period_h_exact': '' if witness is None else str(witness['period_h'])})
    for r in study['startup_rows']:
        o, w = r['optimum'], r['witness']
        energy.append({'case_id': r['case_id'], 'startup_kwh_exact': str(r['startup_energy_kwh']), 'status': r['status'],
                       'relative_mean_input': '' if o is None else o['relative_input'],
                       'best_mean_input_lower_kw_exact': '' if o is None else str(o['mean_input_kw'][0]),
                       'best_mean_input_upper_kw_exact': '' if o is None else str(o['mean_input_kw'][1]),
                       'modulator_input_and_cap_kw_exact': '' if o is None else str(o['modulator_input_and_cap_kw']),
                       'cycle_peak_kw_exact': '' if o is None else str(o['cycle_peak_kw']),
                       'witness_mean_kw_exact': '' if w is None else str(w['mean_input_kw']),
                       'witness_mean_cap_pass': '' if w is None else w['mean_cap_pass'],
                       'witness_instantaneous_cap_pass': '' if w is None else w['instantaneous_cap_pass'],
                       'witness_total_electrical_kwh_exact': '' if w is None else str(w['electrical_total_kwh']),
                       'witness_zone_balance_kwh_exact': '' if w is None else str(w['zone_balance_residual_kwh']),
                       'witness_optimality_gap_kw_upper_exact': '' if w is None else str(w['optimality_gap_mean_kw_upper'])})
    example = next(r for r in study['startup_rows'] if r['case_id'] == 'air_10-on1/20-off1/20' and r['startup_energy_kwh'] == 0)
    assert example['status'] == 'AVAILABLE'
    available = [r for r in study['startup_rows'] if r['status'] == 'AVAILABLE']
    payloads = {name: csv_bytes(rows) for name, rows in [('compressor-cycle-profiles.csv', profiles),
                ('compressor-cycle-dwell.csv', cases), ('compressor-cycle-startup.csv', energy)]}
    analysis = {'version': common.VERSION, 'status': 'PASS', 'pins': {'freeze': FREEZE, 'study': STUDY, 'audit': AUDIT},
                'counts': study['counts'], 'audit_counts': audit['counts'], 'profile_display': profiles,
                'relative_input_counts': dict(Counter(r['optimum']['relative_input'] for r in available)),
                'mean_pass_peak_fail_witnesses': sum(r['witness']['mean_cap_pass'] and not r['witness']['instantaneous_cap_pass'] for r in available),
                'available_cycles_exceed_instantaneous_modulator_cap': sum(not r['witness']['instantaneous_cap_pass'] for r in available),
                'maximum_witness_optimality_gap_kw': max(r['witness']['optimality_gap_mean_kw_upper'] for r in available),
                'zero_startup_mild_example_selected_after_capture': example,
                'CSV': {name: {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw), 'rows': len(profiles) if name.endswith('profiles.csv') else len(cases) if name.endswith('dwell.csv') else len(energy)} for name, raw in payloads.items()},
                'all_three_period_brackets_rounded_outward': True, 'unavailable_slots_retained': True,
                'phase_matching_is_analytic_not_a_finite_command_replay': True,
                'new_measurements': 0, 'equipment_calibration': False, 'physical_validation': False,
                'annual_efficiency': False, 'new_downstream_offer_admission': False, 'operating_authority': 'none'}
    return analysis, profiles, cases, energy, payloads


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--check', action='store_true'); args = parser.parse_args()
    analysis, profiles, cases, energy, payloads = analyze()
    payloads['compressor-cycle-analysis.json'] = common.encoded(analysis)
    for name, raw in payloads.items():
        if args.check:
            assert (OUT/name).read_bytes() == raw, name
        else:
            with (OUT/name).open('xb') as stream:
                stream.write(raw)
    print({'status': 'PASS', 'profile_rows': len(profiles), 'dwell_rows': len(cases), 'startup_rows': len(energy),
           'CSV_cells': sum(map(len, profiles))+sum(map(len, cases))+sum(map(len, energy)),
           'relative_input_counts': analysis['relative_input_counts'], 'mean_pass_peak_fail_witnesses': analysis['mean_pass_peak_fail_witnesses']})


if __name__ == '__main__':
    main()
