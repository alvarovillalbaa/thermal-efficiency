"""Whole-record refusal controls and standard FND provenance wrappers."""
import argparse
import copy
from datetime import datetime, timezone
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/terminal-inventory-v1'
OUT = OWNER/'docs/results/2026/11-21'
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
import record
import audit
from mathlib import analyze
from analyze_terminal_inventory import PINS


def negative(check=False):
    record.checked(PINS['freeze.json'])
    assert record.sha(STAGE/'results/study.json') == PINS['results/study.json']
    obj = record.load(STAGE/'results/study.json')
    proof = audit.verify(obj, PINS['freeze.json'])
    assert record.encoded(proof) == (STAGE/'results/audit.json').read_bytes()
    expected = analyze(secondary=True)
    expected['freeze_sha256'] = PINS['freeze.json']
    expected['source_binding_sha256'] = record.sha(STAGE/'source-binding.json')
    path = next(iter(obj['paths']))
    mutations = [
        ('missing-case', lambda d: d['cases'].pop()),
        ('duplicate-case', lambda d: d['cases'].__setitem__(1, copy.deepcopy(d['cases'][0]))),
        ('missing-schedule', lambda d: d['paths'].pop(path)),
        ('terminal-sign', lambda d: d['cases'][0].update(independent_rectangle_terminal_sign='IDENTICALLY_ZERO')),
        ('residual-zero', lambda d: d['cases'][0].update(independent_rectangle_terminal_residual_min_K=['0', '0'])),
        ('stored-energy-zero', lambda d: d['cases'][0].update(stored_heat_change_min_kWh=['0', '0'])),
        ('band-promotion', lambda d: d['cases'][0].update(closing_initial_band_support='ALL_PHASE_INITIALS_IN_BAND')),
        ('joint-promotion', lambda d: d['cases'][0].update(joint_all_phase_family_certified=True)),
        ('phase-independent-initial', lambda d: next(r for r in d['cases'] if r['amplitude_K'] == '1').update(one_phase_independent_state_closes_all_phases=True)),
        ('parent-reclassification', lambda d: d['cases'][0].update(parent_comfort_status='VIOLATION_WITNESS')),
        ('heat-ledger', lambda d: d['cases'][0].update(closing_family_environmental_heat_kWh='0')),
        ('center-midpoint', lambda d: d['paths'][path].update(closing_center_offset_K=['0', '0'])),
        ('continuous-extrema', lambda d: d['paths'][path].update(closed_base_min_c=['20', '20'])),
        ('truncated-heat', lambda d: d['paths'][path].update(on_hours='0')),
        ('physical-promotion', lambda d: d.update(physical_validation=True)),
        ('electricity-promotion', lambda d: d.update(electricity_or_savings_evaluated=True)),
        ('repeat-promotion', lambda d: d.update(repeated_48h_control_admitted=True)),
        ('extra-operating-claim', lambda d: d.update(controller_ready=True)),
    ]
    checks = []
    for name, change in mutations:
        fake = copy.deepcopy(obj)
        change(fake)
        try:
            audit.compare(fake, expected)
        except (ValueError, AssertionError, KeyError) as exc:
            checks.append({'case': name, 'rejected': True, 'structured_errors': [{'code': 'terminal_inventory_scientific_mismatch', 'message': str(exc)}]})
        else:
            raise AssertionError('accepted corruption:'+name)
    result = {'status': 'PASS', 'positive_complete_audit': True, 'complete_record_refusals': len(checks),
              'checks': checks, 'checker_sha256': record.sha(Path(__file__)), 'study_sha256': PINS['results/study.json'],
              'secondary_result_reused_for_corruption_checks': True}
    target = OUT/'terminal-inventory-negative.json'
    if check:
        assert target.read_bytes() == record.encoded(result)
    else:
        record.write(target, result)
    print(record.encoded({'status': 'PASS', 'scientific_refusals': len(checks)}).decode(), end='')


def contracts(check=False):
    from research_contracts import validate, verify_payloads
    record.checked(PINS['freeze.json'])
    target = OUT/'terminal-inventory-fnd.json'
    created = record.load(target)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    parent = record.load(OWNER/'docs/results/2026/11-19/finite-start-study.artifact.json')['artifact_id']
    units = {'time': 'h', 'temperature': 'degC', 'temperature_difference': 'K', 'heat_rate': 'kW',
             'heat_capacity': 'kWh/K', 'conductance': 'kW/K', 'thermal_energy': 'kWh', 'duty': '1'}
    artifacts, checks = [], []

    def errors(item):
        found = validate(item, 'artifact', root=OWNER)+verify_payloads(item, root=OWNER)
        if item['units'] != units:
            found.append({'code': 'terminal_inventory_units', 'path': 'units'})
        return found

    payloads = [('freeze', 'successors/terminal-inventory-v1/freeze.json'),
                ('source-binding', 'successors/terminal-inventory-v1/source-binding.json'),
                ('study', 'successors/terminal-inventory-v1/results/study.json'),
                ('audit', 'successors/terminal-inventory-v1/results/audit.json'),
                ('analysis', 'docs/results/2026/11-21/terminal-inventory-analysis.json'),
                ('cases', 'docs/results/2026/11-21/terminal-inventory-cases.csv'),
                ('schedules', 'docs/results/2026/11-21/terminal-inventory-schedules.csv')]
    for name, payload in payloads:
        item = {'schema_version': '0.1.0', 'artifact_id': 'EN-04:terminal-inventory:1.0.0:'+name,
                'project_id': 'EN-04', 'artifact_type': 'TerminalThermalInventoryEvidence',
                'producer_version': 'sha256:'+PINS['freeze.json'], 'payload_schema': 'en04/terminal-inventory/'+name+'/1.0.0',
                'payload_path': payload, 'payload_sha256': record.sha(OWNER/payload), 'units': units,
                'evidence_class': 'derived', 'provenance': {'created_at': created, 'producer_revision': 'sha256:'+PINS['freeze.json'],
                    'source_refs': ['successors/terminal-inventory-v1/model.md', 'successors/finite-start-v1/inputs.json'],
                    'parent_artifact_ids': [parent]},
                'limitations': ['Authored one-zone RC card and fixed48h sequence. No physical validation,probabilities,calibrated uncertainty or controller.',
                    'Independent parent initial rectangle and new phase-correlated closing family are different quantifiers. No parent outcome reclassification.',
                    'Band and continuous comfort are separate;family violation need not be in supported initial subset. No repeated-horizon dwell admission.',
                    'Exact symbolic fixed point;enclosure midpoint is not exact initialization. No electrical saving or downstream operating authority.']}
        assert not errors(item), errors(item)
        path = OUT/('terminal-inventory-'+name+'.artifact.json')
        if check:
            assert path.read_bytes() == record.encoded(item)
        else:
            record.write(path, item)
        artifacts.append({'path': path.name, 'sha256': record.sha(path)})
        for kind in ['hash', 'producer', 'units']:
            fake = copy.deepcopy(item)
            if kind == 'hash':
                fake['payload_sha256'] = '0'*64
            elif kind == 'producer':
                fake['producer_version'] = 'main'
            else:
                fake['units']['thermal_energy'] = 'kW'
            found = errors(fake)
            assert found
            checks.append({'artifact': name, 'tamper': kind, 'rejected': True, 'structured_errors': found})
    result = {'status': 'PASS', 'created_at': created, 'artifacts': artifacts, 'checks': checks,
              'structured_tamper_refusals': len(checks), 'new_physical_dataset_claimed': False,
              'FND_source_changed': False, 'source_payloads_reopened': len(payloads)}
    if check:
        assert target.read_bytes() == record.encoded(result)
    else:
        record.write(target, result)
    print(record.encoded({'status': 'PASS', 'artifacts': len(artifacts), 'tamper_refusals': len(checks)}).decode(), end='')


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['negative', 'contracts'])
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    globals()[args.mode](args.check)
