"""Full inherited/new box decisions, critical members and finite witnesses."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/corner-comfort-v1'
OUT = OWNER/'docs/results/2026/11-24'
sys.path.insert(0, str(STAGE))
import record

FREEZE = '22ce7c29790521df6d4b1a1e3cabcdf18260e06bea282083a7b09b054f4a358d'
STUDY = '086db675d54eb4ed334b2451ee112d93697db3862f730434abc58ee8fc20d1e5'
AUDIT = '196025582731c57bf40478f7cb2d1e40749f35c9506be45004b2270ae817ddca'
CERTIFICATES = {'CERTIFIED_ALL_CONSTANT_PARAMETER_MEMBERS', 'CERTIFIED_BY_TWO_CRITICAL_PLANTS'}
REFUTATIONS = {'REFUTED_BY_NOMINAL_MEMBER', 'REFUTED_BY_PERIODIC_MEAN', 'REFUTED_BY_CRITICAL_PLANT'}


def decimal(x, upper, places=6):
    x = Q(x)*10**places
    n = x.numerator//x.denominator
    if upper and n < x:
        n += 1
    return str(n//10**places)+'.'+str(n%10**places).zfill(places)


def csv_bytes(rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def witness(job):
    first, per = job['first_horizon'], job['periodic']
    low, high = map(Q, job['comfort_c'])
    if first['status'] == 'VIOLATION_WITNESS':
        w = first['witness']
        lower = Q(w['lower_phase_envelope_c'][1]) < low
        return {'kind': 'FIRST_PERIOD_POINT', 'time_h': w['time_h'], 'side': 'LOWER' if lower else 'UPPER',
            'initial_offset_K': str((-1 if lower else 1)*Q(job['initial_half_width_K'])),
            'strict_margin_lower_K': str(low-Q(w['lower_phase_envelope_c'][1]) if lower else Q(w['upper_phase_envelope_c'][0])-high),
            'phase_recipe': first['phase_recipe']}
    if per['status'] == 'VIOLATION_WITNESS':
        w = per['finite_witness']
        return {'kind': 'PERIODIC_LIMIT_TO_FINITE_POINT', 'time_h': w['time_h'], 'side': w['side'],
            'initial_offset_K': w['initial_offset_K'], 'strict_margin_lower_K': str(Q(w['periodic_margin_lower_K'])-Q(w['transient_error_upper_K'])),
            'phase_recipe': w['phase_recipe']}
    return {'kind': None, 'time_h': None, 'side': None, 'initial_offset_K': None, 'strict_margin_lower_K': None, 'phase_recipe': None}


def analyze():
    p = record.checked(FREEZE)
    assert record.sha(STAGE/'results/study.json') == STUDY and record.sha(STAGE/'results/audit.json') == AUDIT
    s, a = [record.load(STAGE/n) for n in ['results/study.json', 'results/audit.json']]
    assert s['status'] == a['status'] == 'PASS' and a['study_sha256'] == STUDY and a['counts'] == s['counts']
    prior, repeat, finite, card, inputs = record.parents()
    cases = [{'case_index': i, **{k: c[k] for k in ['case_id', 'source_case_id', 'air_c', 'amplitude_K',
        'initial_half_width_K', 'nominal_failure', 'repeat_dwell_status']}, 'source_case_sha256': record.digest(c),
        'outdoor_upper_c': str(Q(c['air_c'])+Q(c['amplitude_K'])), 'comfort_lower_c': card['comfort_c'][0]} for i, c in enumerate(prior['cases'])]
    jobs = []
    for j in s['jobs']:
        w = witness(j)
        first = j['first_horizon'].get('temperature_range_c', [None, None])
        jobs.append({k: j[k] for k in ['job_id', 'source_case_index', 'case_id', 'C_kwh_K', 'H_kw_K', 'source_tape_sha256', 'status']}
            | {'first_status': j['first_horizon']['status'], 'periodic_status': j['periodic']['status'],
                'cover_leaves': j['first_horizon']['cover_leaves'], 'periodic_endpoints': j['periodic']['endpoint_count'],
                'first_temperature_lower_c': first[0], 'first_temperature_upper_c': first[1],
                'periodic_min_lower_c': j['periodic']['periodic_temperature_min_c'][0],
                'periodic_min_upper_c': j['periodic']['periodic_temperature_min_c'][1],
                'periodic_max_lower_c': j['periodic']['periodic_temperature_max_c'][0],
                'periodic_max_upper_c': j['periodic']['periodic_temperature_max_c'][1], **w})
    roles = []
    for r in s['roles']:
        roles.append({k: r[k] for k in ['role_id', 'case_index', 'source_role_sha256', 'source_status', 'shape', 'relative_radius', 'witness_job_id', 'status']}
            | {'lower_H_job_id': r['critical_job_ids'][0] if r['critical_job_ids'] else None,
                'upper_H_job_id': r['critical_job_ids'][1] if r['critical_job_ids'] else None})
    corners = []
    for link in s['corner_links']:
        for side, jid in zip(['LOWER_H', 'UPPER_H'], link['critical_job_ids'], strict=True):
            j = s['jobs'][jid]
            corners.append({'role_id': link['role_id'], 'corner': side, 'job_id': jid, 'C_kwh_K': j['C_kwh_K'],
                'H_kw_K': j['H_kw_K'], 'job_status': j['status'], 'source_role_sha256': link['source_role_sha256']})
    oldp = record.load(OWNER/'successors/parameter-box-v1/protocol.json')
    groups = []
    for radius in oldp['relative_radii']:
        for shape in oldp['box_shapes']:
            chosen = [r for r in s['roles'] if r['relative_radius'] == radius and r['shape'] == shape['id'] and not prior['cases'][r['case_index']]['nominal_failure']]
            groups.append({'relative_radius': radius, 'shape': shape['id'], 'non_nominal_cases': len(chosen),
                'certificates': sum(r['status'] in CERTIFICATES for r in chosen), 'refutations': sum(r['status'] in REFUTATIONS for r in chosen),
                'unresolved': sum(r['status'] not in CERTIFICATES|REFUTATIONS for r in chosen),
                'new_certificates': sum(r['status'] == 'CERTIFIED_BY_TWO_CRITICAL_PLANTS' for r in chosen),
                'new_refutations': sum(r['status'] == 'REFUTED_BY_CRITICAL_PLANT' for r in chosen)})
    summary = {'total_certified_boxes': sum(r['status'] in CERTIFICATES for r in s['roles']),
        'total_refuted_boxes': sum(r['status'] in REFUTATIONS for r in s['roles']),
        'total_unresolved_boxes': sum(r['status'] not in CERTIFICATES|REFUTATIONS for r in s['roles']),
        'joint_commanded_thermal_dwell_certificates': sum(r['status'] in CERTIFICATES and prior['cases'][r['case_index']]['repeat_dwell_status'] == 'CERTIFIED_REPEAT_DWELL' for r in s['roles'])}
    refuted = [{'role_id': r['role_id'], 'case_id': prior['cases'][r['case_index']]['case_id'], 'shape': r['shape'],
        'relative_radius': r['relative_radius'], 'critical_job_id': r['witness_job_id'],
        'C_kwh_K': s['jobs'][r['witness_job_id']]['C_kwh_K'], 'H_kw_K': s['jobs'][r['witness_job_id']]['H_kw_K'],
        'witness': witness(s['jobs'][r['witness_job_id']])} for r in s['roles'] if r['status'] == 'REFUTED_BY_CRITICAL_PLANT']
    tables = {'corner-comfort-cases.csv': cases, 'corner-comfort-jobs.csv': jobs, 'corner-comfort-roles.csv': roles, 'corner-comfort-corners.csv': corners}
    payloads = {name: csv_bytes(rows) for name, rows in tables.items()}
    lineage = {'status': 'PASS', 'parent_pins': record.PINS, 'source_binding_sha256': record.sha(STAGE/'source-binding.json'),
        'source_binding_files': len(record.load(STAGE/'source-binding.json')['owner_files']),
        **{k: s[k] for k in ['source_cases_sha256', 'source_box_roles_sha256', 'source_schedules_sha256', 'source_card_sha256', 'source_inputs_sha256']},
        'old_closed_proofs_are_pinned_premises': True, 'old_frozen_reports_rewritten': False, 'physical_validation': False}
    result = {'status': 'PASS', 'version': record.VERSION, 'freeze_sha256': FREEZE, 'study_sha256': STUDY, 'audit_sha256': AUDIT,
        'counts': s['counts'], 'summary': summary, 'registered_radius_groups': groups, 'new_refuted_roles': refuted,
        'CSV': {n: {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw), 'rows': len(tables[n]),
            'cells': sum(len(r) for r in tables[n])} for n, raw in payloads.items()},
        'exact_two_critical_plant_reduction': True, 'maximal_actual_parameter_radius_identified': False,
        'physical_validation': False, 'plant_or_commands_retuned': False, 'limits': p['limits']}
    return result, payloads, lineage


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    result, payloads, lineage = analyze()
    payloads.update({'corner-comfort-analysis.json': record.encoded(result), 'corner-comfort-lineage.json': record.encoded(lineage)})
    for name, raw in payloads.items():
        if args.check:
            assert (OUT/name).read_bytes() == raw, name
        else:
            with (OUT/name).open('xb') as stream:
                stream.write(raw)
    print(record.encoded({k: result[k] for k in ['status', 'counts', 'summary', 'registered_radius_groups', 'CSV']}).decode(), end='')
