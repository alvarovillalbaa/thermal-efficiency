"""Complete repetition cases,schedules and denominator tables."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/repeated-horizon-v1'
OUT = OWNER/'docs/results/2026/11-21'
sys.path.insert(0, str(STAGE))
import record

PINS = {'freeze.json': '87d23b836860ca039e26186189f3cd2667f2922af27baea23e5c1ce13691bfa1',
    'results/study.json': 'd04e3b760f18626e76777e2db6a448557a349913f8ac0f2964ad053d3a4b6868',
    'results/audit.json': '598b17a12c0702c09a4577a6dace332af768a40ec9ef4c7385c951624cfff97b'}


def csv_bytes(rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def flatten(row):
    result = {}
    for key, value in row.items():
        if isinstance(value, list):
            assert len(value) == 2
            result[key+'_lo'], result[key+'_hi'] = value
        else:
            assert not isinstance(value, dict)
            result[key] = value
    return result


def analyze():
    record.checked(PINS['freeze.json'])
    assert all(record.sha(STAGE/n) == h for n, h in PINS.items())
    study = record.load(STAGE/'results/study.json')
    assert study['counts']['constructive_future_witnesses'] == 0
    cases = [flatten(c) for c in study['cases']]
    schedules = [flatten({k: v for k, v in row.items() if k != 'closed_base_nodes'}) for row in study['schedules'].values()]
    nodes = [{'source_case_id': sid, 'endpoint_index': i, 'time_h': t, 'temperature_lo_c': v[0], 'temperature_hi_c': v[1]}
        for sid, s in study['schedules'].items() for i, (t, v) in enumerate(s['closed_base_nodes'])]
    groups = []
    for amplitude in ['0', '1', '3', '5']:
        for width in ['0', '1/10', '1/4']:
            selected = [r for r in study['cases'] if r['amplitude_K'] == amplitude and r['initial_half_width_K'] == width]
            statuses = Counter(r['infinite_time_comfort_status'] for r in selected)
            groups.append({'amplitude_K': amplitude, 'initial_half_width_K': width, 'roles': len(selected),
                'all_time_comfort_certified': statuses['CERTIFIED_ALL_FUTURE_TIMES'],
                'first_horizon_refuted': statuses['REFUTED_IN_FIRST_48H'],
                'future_refuted': statuses['REFUTED_AFTER_FINITE_REPETITIONS'], 'unresolved': statuses['UNRESOLVED'],
                'dwell_certified': sum(r['repeat_dwell_status'] == 'CERTIFIED_REPEAT_DWELL' for r in selected),
                'joint_certified': sum(r['joint_thermal_and_dwell_certified'] for r in selected)})
    tables = {'repeated-horizon-cases.csv': cases, 'repeated-horizon-schedules.csv': schedules,
        'repeated-horizon-endpoints.csv': nodes, 'repeated-horizon-summaries.csv': groups}
    payloads = {name: csv_bytes(rows) for name, rows in tables.items()}
    failed = [s for s in study['schedules'].values() if s['repeat_dwell_status'] == 'REFUTED_REPEAT_DWELL']
    merged = [s for s in study['schedules'].values() if s['seam_kind'] == 'MERGED_ON_RUN']
    first_failed = failed[0] if failed else None
    example = None if first_failed is None else {k: first_failed[k] for k in ['source_case_id', 'period_h', 'minimum_on_h',
        'minimum_off_h', 'cyclic_min_on_h', 'cyclic_min_off_h', 'seam_kind', 'repeat_dwell_status']}
    result = {'status': 'PASS', 'version': record.VERSION, 'pins': PINS, 'counts': study['counts'], 'groups': groups,
        'transitions': [{'first_horizon': old, 'all_time': new, 'roles': count}
            for (old, new), count in sorted(Counter((c['parent_first_horizon_status'], c['infinite_time_comfort_status']) for c in study['cases']).items())],
        'dwell_failure_predicates': {'initial_on_failed': sum(not s['initial_on_dwell_ok'] for s in failed),
            'cyclic_on_failed': sum(not s['cyclic_on_dwell_ok'] for s in failed), 'cyclic_off_failed': sum(not s['cyclic_off_dwell_ok'] for s in failed)},
        'merged_on_seams': len(merged), 'worked_dwell_example': example,
        'all_time_certificates_have_dwell': all(c['repeat_dwell_status'] == 'CERTIFIED_REPEAT_DWELL' for c in study['cases'] if c['infinite_time_comfort_status'] == 'CERTIFIED_ALL_FUTURE_TIMES'),
        'new_future_violation_examples': 0, 'constructive_future_branch_source_exercised': False,
        'CSV': {n: {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw), 'rows': len(tables[n]),
            'cells': sum(len(row) for row in tables[n])} for n, raw in payloads.items()},
        'physical_validation': False, 'electricity_or_savings_evaluated': False, 'native_admission': False}
    return result, payloads


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    result, files = analyze()
    files['repeated-horizon-analysis.json'] = record.encoded(result)
    for name, raw in files.items():
        if args.check:
            assert (OUT/name).read_bytes() == raw, name
        else:
            with (OUT/name).open('xb') as stream:
                stream.write(raw)
    print(record.encoded({k: result[k] for k in ['status', 'counts', 'CSV', 'worked_dwell_example', 'dwell_failure_predicates', 'merged_on_seams']}).decode(), end='')
