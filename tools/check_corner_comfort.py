"""Whole-record identity and post-admission numerical-proof refusals; FND export."""
import argparse
import copy
from datetime import datetime, timezone
from pathlib import Path
import sys
from analyze_corner_comfort import OWNER, STAGE, OUT, FREEZE, STUDY, AUDIT

sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
import audit as domain
import independent
import record


def emit(name, value, check):
    path = OUT/('corner-comfort-'+name+'.json')
    if check:
        assert path.read_bytes() == record.encoded(value)
    else:
        record.write(path, value)


def negative(check=False):
    p = record.checked(FREEZE)
    assert record.sha(STAGE/'results/study.json') == STUDY and record.sha(STAGE/'results/audit.json') == AUDIT
    original = record.load(STAGE/'results/study.json')
    admitted = domain.evaluate(original, FREEZE, STUDY, p)
    assert record.encoded(admitted) == (STAGE/'results/audit.json').read_bytes()
    baseline = record.encoded(original)
    def compare_complete(value):
        if record.encoded(value) != baseline:
            raise ValueError('complete typed record differs from independently admitted frozen report')
    changes = [
        ('theorem-removed', lambda d: d.update(exact_two_critical_plant_reduction=False)),
        ('physical-filter-controller', lambda d: d.update(feedback_controller_added=True)),
        ('time-varying-capacity', lambda d: d.update(time_varying_capacitance_claimed=True)),
        ('retuned-controller', lambda d: d.update(plant_or_commands_retuned=True)),
        ('measured-uncertainty', lambda d: d.update(physical_parameter_uncertainty_identified=True)),
        ('maximal-radius', lambda d: d.update(maximal_actual_parameter_radius_identified=True)),
        ('electrical-savings', lambda d: d.update(electricity_or_savings_evaluated=True)),
        ('physical-validation', lambda d: d.update(physical_validation=True)),
        ('native-admission', lambda d: d.update(native_or_consumer_admission=True)),
        ('measurement', lambda d: d.update(new_measurements=1)),
        ('rewritten-old-evidence', lambda d: d.update(old_frozen_reports_rewritten=True)),
        ('case-source', lambda d: d.update(source_cases_sha256='0'*64)),
        ('whole-tape-source', lambda d: d.update(source_schedules_sha256='0'*64)),
        ('parent-pin', lambda d: d['parent_pins']['parameter-box-v1'].__setitem__('results/study.json', '0'*64)),
        ('capacity-units', lambda d: d['units'].update(capacitance='Wh/K')),
        ('role-omitted', lambda d: d['roles'].pop()),
        ('point-job-omitted', lambda d: d['jobs'].pop()),
        ('corner-link-omitted', lambda d: d['corner_links'].pop()),
        ('counts-forged', lambda d: d['counts'].update(parameter_box_roles=0)),
        ('nested-integer-boolean', lambda d: d['roles'][0].update(role_id=False))]
    checks = []
    for name, mutate in changes:
        fake = copy.deepcopy(original)
        mutate(fake)
        assert record.encoded(fake) != baseline
        try:
            compare_complete(fake)
        except ValueError as e:
            checks.append({'case': name, 'rejected': True, 'scope': 'whole_record_against_one_reused_full_independent_admission',
                'structured_errors': [{'code': 'corner_comfort_record_identity_refusal', 'message': str(e)}]})
        else:
            raise AssertionError('changed frozen report admitted:'+name)
    prior, repeat, finite, card, inputs = record.parents()
    plans, links = independent.plans(prior, repeat, card, inputs)
    c = next(j['job_id'] for j in original['jobs'] if j['status'] == 'CRITICAL_PLANT_CERTIFIED_ALL_FUTURE')
    f = next(j['job_id'] for j in original['jobs'] if j['first_horizon']['status'] == 'VIOLATION_WITNESS')
    q = next(j['job_id'] for j in original['jobs'] if j['periodic']['status'] == 'VIOLATION_WITNESS')
    proofs = [
        ('illegal-critical-C', c, lambda j: j.update(C_kwh_K='0')),
        ('retuned-tape-duty', c, lambda j: j.update(duty='1/2')),
        ('hold-cover-omitted', c, lambda j: j['first_horizon']['cover_trees'].pop()),
        ('cover-trailing-data', c, lambda j: j['first_horizon']['cover_trees'].__setitem__(0, j['first_horizon']['cover_trees'][0]+'0')),
        ('boolean-leaf-count', f, lambda j: j['first_horizon'].update(cover_leaves=False)),
        ('false-first-temperature-range', c, lambda j: j['first_horizon'].update(temperature_range_c=['0', '100'])),
        ('false-periodic-minimum', c, lambda j: j['periodic'].update(periodic_temperature_min_c=['0', '1'])),
        ('false-period-contraction', c, lambda j: j['periodic']['contraction_interval'].__setitem__(1, '0')),
        ('finite-phase-reset', f, lambda j: j['first_horizon'].update(phase_recipe='phase reset at every step')),
        ('negative-finite-time', f, lambda j: j['first_horizon']['witness'].update(time_h='-1')),
        ('zero-periodic-cycle', q, lambda j: j['periodic']['finite_witness'].update(cycle_count=0)),
        ('forged-periodic-margin', q, lambda j: j['periodic']['finite_witness'].update(periodic_margin_lower_K='1000000'))]
    point_checks = []
    for name, index, mutate in proofs:
        fake = copy.deepcopy(original['jobs'][index])
        mutate(fake)
        assert record.encoded(fake) != record.encoded(original['jobs'][index])
        try:
            independent.check_job(fake, plans[index], p)
        except ValueError as e:
            point_checks.append({'case': name, 'job_id': index, 'rejected': True, 'scope': 'post_admission_independent_point_certificate_check',
                'structured_errors': [{'code': 'corner_comfort_point_proof_refusal', 'message': str(e)}]})
        else:
            raise AssertionError('invalid point proof admitted:'+name)
    assert (len(checks), len(point_checks)) == (20, 12)
    value = {'status': 'PASS', 'whole_record_refusals': len(checks), 'post_admission_point_refusals': len(point_checks),
        'targeted_refusals': len(checks)+len(point_checks), 'checks': checks, 'point_checks': point_checks,
        'positive_full_independent_certificate_admission_recomputed': True, 'full_admission_reused_for_record_mutations': True,
        'adaptive_discovery_reexecuted': False, 'checker_sha256': record.sha(Path(__file__)), 'study_sha256': STUDY,
        'audit_sha256': AUDIT, 'exceptions_counted': ['ValueError'], 'physical_validation': False}
    emit('negative', value, check)
    print({'status': 'PASS', 'whole_record_refusals': len(checks), 'post_admission_point_refusals': len(point_checks)})


def contracts(check=False):
    from research_contracts import validate, verify_payloads
    p = record.checked(FREEZE)
    prior, repeat, finite, card, inputs = record.parents()
    assert len(prior['roles']) == 5832
    path = OUT/'corner-comfort-fnd.json'
    created = record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    parent = record.load(OWNER/'docs/results/2026/11-22/parameter-box-study.artifact.json')['artifact_id']
    refs = ['urn:sha256:'+pin for pins in record.PINS.values() for pin in pins.values()]
    refs += ['urn:sha256:'+record.sha(STAGE/'source-binding.json')]
    specs = [('freeze', STAGE/'freeze.json'), ('study', STAGE/'results/study.json'), ('audit', STAGE/'results/audit.json'),
        ('analysis', OUT/'corner-comfort-analysis.json'), ('lineage', OUT/'corner-comfort-lineage.json'),
        ('cases', OUT/'corner-comfort-cases.csv'), ('jobs', OUT/'corner-comfort-jobs.csv'),
        ('roles', OUT/'corner-comfort-roles.csv'), ('corners', OUT/'corner-comfort-corners.csv'),
        ('source-binding', STAGE/'source-binding.json')]
    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER)+verify_payloads(obj, root=OWNER)
        for key, value in [('units', p['units']), ('producer_version', 'sha256:'+FREEZE), ('evidence_class', 'derived')]:
            if obj[key] != value:
                found.append({'code': 'corner_comfort_'+key, 'path': key})
        if obj['provenance']['source_refs'] != refs or obj['provenance']['parent_artifact_ids'] != [parent]:
            found.append({'code': 'corner_comfort_source_graph', 'path': 'provenance'})
        return found
    artifacts, checks, graph = [], [], []
    for name, payload in specs:
        obj = {'schema_version': '0.1.0', 'artifact_id': 'EN-04:corner-comfort:1.0.0:'+name, 'project_id': 'EN-04',
            'artifact_type': 'AuthoredConstantRCTwoCriticalPlantComfortEvidence', 'producer_version': 'sha256:'+FREEZE,
            'payload_schema': 'en04/corner-comfort/'+name+'/1.0.0', 'payload_path': str(payload.relative_to(OWNER)),
            'payload_sha256': record.sha(payload), 'units': p['units'], 'evidence_class': 'derived',
            'provenance': {'created_at': created, 'producer_revision': 'sha256:'+FREEZE, 'source_refs': refs,
                'parent_artifact_ids': [parent]}, 'limitations': p['limits']}
        assert not errors(obj), errors(obj)
        target = OUT/('corner-comfort-'+name+'.artifact.json')
        if check:
            assert target.read_bytes() == record.encoded(obj)
        else:
            record.write(target, obj)
        artifacts.append({'path': target.name, 'sha256': record.sha(target)})
        for kind in ['hash', 'producer', 'units']:
            fake = copy.deepcopy(obj)
            if kind == 'hash':
                fake['payload_sha256'] = '0'*64
            elif kind == 'producer':
                fake['producer_version'] = 'main'
            else:
                fake['units']['time'] = 's'
            found = errors(fake)
            assert found
            checks.append({'artifact': name, 'tamper': kind, 'rejected': True, 'structured_errors': found})
        if name == 'study':
            for kind in ['source', 'parent', 'evidence-class']:
                fake = copy.deepcopy(obj)
                if kind == 'source':
                    fake['provenance']['source_refs'][0] = 'urn:sha256:'+'0'*64
                elif kind == 'parent':
                    fake['provenance']['parent_artifact_ids'] = []
                else:
                    fake['evidence_class'] = 'empirical'
                found = errors(fake)
                assert found
                graph.append({'tamper': kind, 'rejected': True, 'structured_errors': found})
    value = {'status': 'PASS', 'created_at': created, 'artifacts': artifacts, 'structured_tamper_refusals': len(checks),
        'checks': checks, 'source_graph_refusals': graph, 'parent_payloads_reopened': 16,
        'source_binding_files_reopened': len(record.load(STAGE/'source-binding.json')['owner_files']),
        'source_box_roles_rejoined': 5832, 'source_ref_count': len(refs),
        'FND_source_changed': False, 'new_measurements': 0, 'native_or_consumer_admission': False, 'physical_validation': False}
    emit('fnd', value, check)
    print({'status': 'PASS', 'artifacts': len(artifacts), 'structured_tamper_refusals': len(checks), 'source_graph_refusals': len(graph)})


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['negative', 'contracts'])
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    globals()[args.mode](args.check)
