"""Exact parameter-frontier, mean-member and whole-cohort presentation."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/parameter-box-v1'
OUT = OWNER/'docs/results/2026/11-22'
sys.path.insert(0, str(STAGE))
import record

FREEZE = '191793d49695d777661b3a9a4794b2d81c905c84a514d42958a7a0e7c1446125'
STUDY = '272055e4420d16b2fade336c3e6be6043d591addfbbf5b81a0d19fc5040cd779'
AUDIT = 'c8b20abd6a5702c1e614ffafa4228d3542db8c41544817d35194af7b7770224b'


def accepted():
    record.checked(FREEZE)
    for name, pin in [('study.json', STUDY), ('audit.json', AUDIT)]:
        assert record.sha(STAGE/'results'/name) == pin
    s, a = [record.load(STAGE/'results'/name) for name in ['study.json', 'audit.json']]
    assert s['status'] == a['status'] == 'PASS' and a['study_sha256'] == STUDY and s['counts'] == a['counts']
    return s, a


def table(rows):
    text = io.StringIO(newline='')
    w = csv.DictWriter(text, list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(record.pack(rows))
    return text.getvalue().encode()


def display(x, upper=False):
    q = Q(x)*10**6
    n = q.__ceil__() if upper else q.__floor__()
    return str(n//10**6)+'.'+str(n%10**6).zfill(6)


def analyze():
    s, a = accepted()
    p = record.load(STAGE/'protocol.json')
    cases = [{k: v for k, v in c.items() if k != 'frontier'} for c in s['cases']]
    frontiers = [{'case_index': i, 'case_id': c['case_id'], 'certified_net_heat_lower_kw': c['certified_net_heat_lower_kw'], **c['frontier']}
        for i, c in enumerate(s['cases']) if c['frontier'] is not None]
    boxes = []
    witness_fields = ['capacitance_kwh_K', 'conductance_kw_K', 'conductance_ratio', 'periodic_mean_temperature_c', 'side',
        'strict_mean_margin_K', 'finite_violation_time_identified']
    for r in s['roles']:
        row = {k: v for k, v in r.items() if k not in ['capacitance_interval_kwh_K', 'conductance_interval_kw_K', 'mean_witness']}
        row.update(C_lower=r['capacitance_interval_kwh_K'][0], C_upper=r['capacitance_interval_kwh_K'][1],
            H_lower=r['conductance_interval_kw_K'][0], H_upper=r['conductance_interval_kw_K'][1])
        row.update({name: None if r['mean_witness'] is None else r['mean_witness'][name] for name in witness_fields})
        boxes.append(row)
    bodies = {'parameter-box-'+name+'.csv': table(rows) for name, rows in [
        ('cases', cases), ('frontiers', frontiers), ('boxes', boxes), ('tapes', s['tapes'])]}
    meta = {}
    for name, raw in bodies.items():
        rows = list(csv.DictReader(io.StringIO(raw.decode())))
        meta[name] = {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw), 'rows': len(rows), 'cells': sum(len(x) for x in rows)}
    groups = []
    for rho in p['relative_radii']:
        for shape in p['box_shapes']:
            selected = [r for r in s['roles'] if r['relative_radius'] == rho and r['shape'] == shape['id']]
            nominal = [r for r in selected if not s['cases'][r['case_index']]['nominal_failure']]
            groups.append({'relative_radius': rho, 'shape': shape['id'], 'source_roles': len(selected),
                'nominally_admitted_roles': len(nominal), 'all_statuses': dict(Counter(r['status'] for r in selected)),
                'admitted_statuses': dict(Counter(r['status'] for r in nominal))})
    ranges = {}
    for field in ['closed_capacitance_only_radius', 'closed_conductance_only_radius', 'closed_common_relative_radius']:
        values = [Q(f[field]) for f in frontiers]
        ranges[field] = {'minimum': str(min(values)), 'maximum': str(max(values)),
            'percent_range_display': [display(100*min(values)), display(100*max(values), True)]}
    lineage = {'version': record.VERSION, 'bindings': [{'path': 'successors/'+stage+'/'+n, 'sha256': pin}
        for stage, pins in record.PINS.items() for n, pin in pins.items()], 'new_measurements': 0, 'physical_validation': False}
    for b in lineage['bindings']:
        assert record.sha(record.child(OWNER, b['path'])) == b['sha256']
    result = {'status': 'PASS', 'version': record.VERSION, 'counts': s['counts'], 'groups': groups, 'sufficient_radius_ranges': ranges,
        'CSV': meta, 'source_tape_holds_reconstructed': a['tape_holds_independently_reconstructed'],
        'range_semantics': 'Min/max sufficient radii across22authored cases,in percent;not intervals of physical uncertainty or maximal actual tolerances.',
        'mean_refutation_boundary': 'Legal constant-parameter member and strict periodic-mean contradiction;no concrete finite phase/time witness.',
        'physical_validation': False, 'physical_uncertainty_identified': False, 'native_or_consumer_admission': False}
    return result, bodies, lineage


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    summary, bodies, lineage = analyze()
    bodies.update({'parameter-box-analysis.json': record.encoded(summary), 'parameter-box-lineage.json': record.encoded(lineage)})
    for name, raw in bodies.items():
        if args.check:
            assert (OUT/name).read_bytes() == raw, name
        else:
            with (OUT/name).open('xb') as f:
                f.write(raw)
    print(record.encoded({'status': 'PASS', 'counts': summary['counts'], 'CSV': summary['CSV']}).decode(), end='')
