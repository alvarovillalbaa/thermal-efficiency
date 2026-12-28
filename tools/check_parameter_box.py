"""Complete scientific reconstruction refusals and derived FND records."""
import argparse
import copy
from datetime import datetime, timezone
from fractions import Fraction as Q
from pathlib import Path
import sys
from analyze_parameter_box import OWNER, STAGE, OUT, FREEZE, STUDY, AUDIT

sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
import audit as domain
import record


def emit(name, value, check):
    path = OUT/('parameter-box-'+name+'.json')
    if check:
        assert path.read_bytes() == record.encoded(value)
    else:
        record.write(path, value)


def negative(check=False):
    p = record.checked(FREEZE)
    assert record.sha(STAGE/'results/study.json') == STUDY and record.sha(STAGE/'results/audit.json') == AUDIT
    original = record.load(STAGE/'results/study.json')
    assert record.pack(domain.evaluate(original, FREEZE, STUDY, p)) == record.load(STAGE/'results/audit.json')
    i = next(i for i, c in enumerate(original['cases']) if c['frontier'] is not None)
    j = next(i for i, r in enumerate(original['roles']) if r['status'] == 'CERTIFIED_ALL_CONSTANT_PARAMETER_MEMBERS' and Q(r['relative_radius']) > 0)
    w = next(i for i, r in enumerate(original['roles']) if r['status'] == 'REFUTED_BY_PERIODIC_MEAN')
    changes = [(n, lambda d, n=n: d.update({n: True})) for n in ['physical_validation', 'physical_parameter_uncertainty_identified',
        'maximal_actual_parameter_radius_identified', 'plant_or_commands_retuned', 'feedback_controller_added',
        'old_outcomes_reclassified', 'electricity_or_savings_evaluated', 'native_or_consumer_admission', 'time_varying_capacitance_claimed']]
    changes += [
        ('measurement', lambda d: d.update(new_measurements=1)),
        ('authority', lambda d: d.update(operating_authority='hardware')),
        ('units', lambda d: d['units'].update(capacitance='kW')),
        ('parent', lambda d: d['parent_pins']['heat-disturbance-v1'].__setitem__('results/study.json', '0'*64)),
        ('source-heat', lambda d: d.update(source_heat_cases_sha256='0'*64)),
        ('source-repeat', lambda d: d.update(source_repeat_cases_sha256='0'*64)),
        ('source-finite', lambda d: d.update(source_finite_cases_sha256='0'*64)),
        ('source-card', lambda d: d.update(source_card_sha256='0'*64)),
        ('tape-on-hours', lambda d: d['tapes'][0].update(on_hours='0')),
        ('tape-mean', lambda d: d['tapes'][0].update(mean_net_input_kw='0')),
        ('tape-maximum', lambda d: d['tapes'][0].update(maximum_absolute_net_input_kw='0')),
        ('source-case', lambda d: d['cases'][i].update(source_heat_case_sha256='0'*64))]
    for n in ['weather_comfort_separation_upper_K', 'capacitance_frontier_coefficient_kw', 'conductance_frontier_coefficient_kw', 'closed_common_relative_radius']:
        changes.append(('frontier-'+n, lambda d, n=n: d['cases'][i]['frontier'].__setitem__(n, '999999')))
    changes += [
        ('box-capacitance', lambda d: d['roles'][j].update(capacitance_relative_half_width='1')),
        ('box-residual', lambda d: d['roles'][j].update(residual_upper_kw='0')),
        ('box-slack', lambda d: d['roles'][j].update(frontier_slack_kw='0')),
        ('mean-member', lambda d: d['roles'][w]['mean_witness'].update(conductance_kw_K='0')),
        ('strict-mean-margin', lambda d: d['roles'][w]['mean_witness'].update(strict_mean_margin_K='0')),
        ('case-omitted', lambda d: d['cases'].pop()),
        ('unknown-field', lambda d: d.update(invented=True))]
    assert len(changes) == 32
    checks = []
    for name, mutate in changes:
        fake = copy.deepcopy(original)
        mutate(fake)
        assert fake != original
        try:
            domain.evaluate(fake, FREEZE, STUDY, p)
        except ValueError as error:
            checks.append({'case': name, 'rejected': True, 'scope': 'actual_complete_scientific_reconstruction',
                'structured_errors': [{'code': 'parameter_box_domain_rejection', 'message': str(error)}]})
        else:
            raise AssertionError('corruption admitted:'+name)
    emit('negative', {'status': 'PASS', 'positive_complete_audit_recomputed': True, 'complete_reconstruction_per_mutation': True,
        'complete_report_refusals': len(checks), 'checks': checks, 'checker_sha256': record.sha(Path(__file__)),
        'study_sha256': STUDY, 'audit_sha256': AUDIT, 'exceptions_counted': ['ValueError'], 'physical_validation': False}, check)
    print(record.encoded({'status': 'PASS', 'complete_report_refusals': len(checks)}).decode(), end='')


def contracts(check=False):
    from research_contracts import validate, verify_payloads
    p = record.checked(FREEZE)
    record.parents()
    path = OUT/'parameter-box-fnd.json'
    created = record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    parents = [record.load(OUT/(name+'-study.artifact.json'))['artifact_id'] for name in ['heat-disturbance']]
    refs = ['urn:sha256:'+v for pins in record.PINS.values() for v in pins.values()]+['urn:sha256:'+record.sha(STAGE/'source-binding.json')]
    specs = [('freeze', STAGE/'freeze.json'), ('study', STAGE/'results/study.json'), ('audit', STAGE/'results/audit.json'),
        ('analysis', OUT/'parameter-box-analysis.json'), ('cases', OUT/'parameter-box-cases.csv'),
        ('frontiers', OUT/'parameter-box-frontiers.csv'), ('boxes', OUT/'parameter-box-boxes.csv'),
        ('tapes', OUT/'parameter-box-tapes.csv'), ('lineage', OUT/'parameter-box-lineage.json'), ('source-binding', STAGE/'source-binding.json')]
    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER)+verify_payloads(obj, root=OWNER)
        for n, value in [('units', p['units']), ('producer_version', 'sha256:'+FREEZE), ('evidence_class', 'derived'), ('limitations', p['limits'])]:
            if obj[n] != value:
                found.append({'code': 'parameter_box_'+n, 'path': n})
        if obj['provenance']['source_refs'] != refs or obj['provenance']['parent_artifact_ids'] != parents:
            found.append({'code': 'parameter_box_source_graph', 'path': 'provenance'})
        return found
    artifacts, checks, graph = [], [], []
    for name, payload in specs:
        obj = {'schema_version': '0.1.0', 'artifact_id': 'EN-04:parameter-box:1.0.0:'+name, 'project_id': 'EN-04',
            'artifact_type': 'AuthoredConstantThermalParameterBoxEvidence', 'producer_version': 'sha256:'+FREEZE,
            'payload_schema': 'en04/parameter-box/'+name+'/1.0.0', 'payload_path': str(payload.relative_to(OWNER)),
            'payload_sha256': record.sha(payload), 'units': p['units'], 'evidence_class': 'derived',
            'provenance': {'created_at': created, 'producer_revision': 'sha256:'+FREEZE, 'source_refs': refs, 'parent_artifact_ids': parents},
            'limitations': p['limits']}
        assert not errors(obj), errors(obj)
        target = OUT/('parameter-box-'+name+'.artifact.json')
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
                fake['units']['capacitance'] = 'kW'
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
    value = {'status': 'PASS', 'created_at': created, 'artifacts': artifacts, 'checks': checks,
        'structured_tamper_refusals': len(checks), 'source_graph_refusals': graph, 'parent_payloads_reopened': 12,
        'source_reference_bindings': 13, 'source_binding_files_reopened': len(record.load(STAGE/'source-binding.json')['owner_files']),
        'FND_source_changed': False, 'new_measurements': 0, 'native_or_consumer_admission': False, 'physical_validation': False}
    emit('fnd', value, check)
    print(record.encoded({'status': 'PASS', 'artifacts': len(artifacts), 'structured_tamper_refusals': len(checks), 'source_graph_refusals': len(graph)}).decode(), end='')


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['negative', 'contracts'])
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    globals()[args.mode](args.check)
