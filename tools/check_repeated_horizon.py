"""Independent complete-record refusals and derived FND transport evidence."""
import argparse
import copy
from datetime import datetime, timezone
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/repeated-horizon-v1'
OUT = OWNER/'docs/results/2026/11-21'
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
import record
import audit
from analyze_repeated_horizon import PINS


def negative(check=False):
    obj = record.load(STAGE/'results/study.json')
    expected, work = audit.reconstruct(PINS['freeze.json'], obj)
    intervals = audit.compare(obj, expected)
    saved = record.load(STAGE/'results/audit.json')
    assert saved['independent_checks'] == work and saved['independently_enclosed_intervals'] == intervals
    sid = next(iter(obj['schedules']))
    failed = next(k for k, s in obj['schedules'].items() if s['repeat_dwell_status'] == 'REFUTED_REPEAT_DWELL')
    certified = next(i for i, c in enumerate(obj['cases']) if c['infinite_time_comfort_status'] == 'CERTIFIED_ALL_FUTURE_TIMES')
    refuted = next(i for i, c in enumerate(obj['cases']) if c['infinite_time_comfort_status'] == 'REFUTED_IN_FIRST_48H')
    mutations = [
        ('missing-case', lambda d: d['cases'].pop()),
        ('duplicate-case', lambda d: d['cases'].__setitem__(1, copy.deepcopy(d['cases'][0]))),
        ('missing-schedule', lambda d: d['schedules'].pop(sid)),
        ('dwell-refusal-promoted', lambda d: d['schedules'][failed].update(repeat_dwell_status='CERTIFIED_REPEAT_DWELL')),
        ('short-off-erased', lambda d: d['schedules'][failed].update(cyclic_off_dwell_ok=True)),
        ('run-count', lambda d: d['schedules'][sid].update(cyclic_run_count=0)),
        ('missing-endpoint', lambda d: d['schedules'][sid]['closed_base_nodes'].pop()),
        ('endpoint-promotion', lambda d: d['schedules'][sid]['closed_base_nodes'][0].__setitem__(1, ['20', '20'])),
        ('center-zero', lambda d: d['schedules'][sid].update(closing_center_offset_K=['0', '0'])),
        ('no-contraction', lambda d: d['schedules'][sid].update(contraction=['1', '1'])),
        ('thermal-certificate-erased', lambda d: d['cases'][certified].update(infinite_time_comfort_status='UNRESOLVED')),
        ('old-violation-promoted', lambda d: d['cases'][refuted].update(infinite_time_comfort_status='CERTIFIED_ALL_FUTURE_TIMES')),
        ('limit-violation-erased', lambda d: next(c for c in d['cases'] if c['periodic_comfort_status'] == 'VIOLATION_WITNESS').update(periodic_comfort_status='CERTIFIED_ALL_PHASES')),
        ('missing-phase-radius', lambda d: next(c for c in d['cases'] if c['amplitude_K'] == '1').update(weather_radius_K=['0', '0'])),
        ('invented-future-witness', lambda d: d['cases'][certified].update(finite_future_witness={'cycle_count': 1})),
        ('parent-outcome-reclassified', lambda d: d.update(old_outcomes_reclassified=True)),
        ('different-command-promoted', lambda d: d.update(untruncated_original_cycle_repeated=True)),
        ('phase-reset-promotion', lambda d: d.update(phase_measured_or_reset=True)),
        ('electricity-promotion', lambda d: d.update(electricity_or_savings_evaluated=True)),
        ('physical-promotion', lambda d: d.update(physical_validation=True)),
        ('native-promotion', lambda d: d.update(native_admission=True)),
        ('extra-operating-claim', lambda d: d.update(controller_ready=True))]
    checks = []
    for name, mutate in mutations:
        fake = copy.deepcopy(obj)
        mutate(fake)
        try:
            audit.compare(fake, expected)
        except ValueError as exc:
            checks.append({'case': name, 'rejected': True, 'structured_errors': [{'code': 'repeated_horizon_complete_record_refusal', 'message': str(exc)}]})
        else:
            raise AssertionError('accepted corrupt report:'+name)
    result = {'status': 'PASS', 'positive_complete_audit_recomputed': True, 'secondary_reconstruction_reused_for_corruption_checks': True,
        'whole_record_refusals': len(checks), 'checks': checks, 'checker_sha256': record.sha(Path(__file__)),
        'study_sha256': PINS['results/study.json'], 'parent_reconstruction': work}
    path = OUT/'repeated-horizon-negative.json'
    if check:
        assert path.read_bytes() == record.encoded(result)
    else:
        record.write(path, result)
    print(record.encoded({'status': 'PASS', 'whole_record_refusals': len(checks)}).decode(), end='')


def contracts(check=False):
    from research_contracts import validate, verify_payloads
    record.checked(PINS['freeze.json'])
    target = OUT/'repeated-horizon-fnd.json'
    created = record.load(target)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    parents = [record.load(OWNER/n)['artifact_id'] for n in ['docs/results/2026/11-19/finite-start-study.artifact.json', 'docs/results/2026/11-21/terminal-inventory-study.artifact.json']]
    units = record.load(STAGE/'protocol.json')['unit_roles']
    artifacts, checks = [], []

    def errors(obj):
        result = validate(obj, 'artifact', root=OWNER)+verify_payloads(obj, root=OWNER)
        if obj['units'] != units:
            result.append({'code': 'repeated_horizon_units', 'path': 'units'})
        return result

    prefix = 'successors/repeated-horizon-v1/'
    payloads = [('freeze', prefix+'freeze.json'), ('source-binding', prefix+'source-binding.json'),
        ('study', prefix+'results/study.json'), ('audit', prefix+'results/audit.json'),
        ('analysis', 'docs/results/2026/11-21/repeated-horizon-analysis.json'),
        ('cases', 'docs/results/2026/11-21/repeated-horizon-cases.csv'),
        ('schedules', 'docs/results/2026/11-21/repeated-horizon-schedules.csv')]
    for name, payload in payloads:
        obj = {'schema_version': '0.1.0', 'artifact_id': 'EN-04:repeated-horizon:1.0.0:'+name, 'project_id': 'EN-04',
            'artifact_type': 'RepeatedHorizonThermalEvidence', 'producer_version': 'sha256:'+PINS['freeze.json'],
            'payload_schema': 'en04/repeated-horizon/'+name+'/1.0.0', 'payload_path': payload,
            'payload_sha256': record.sha(OWNER/payload), 'units': units, 'evidence_class': 'derived',
            'provenance': {'created_at': created, 'producer_revision': 'sha256:'+PINS['freeze.json'],
                'source_refs': [prefix+'reference.md', prefix+'protocol.json'], 'parent_artifact_ids': parents},
            'limitations': ['Same324authored initial-band/phase roles and27finite heat tapes;exposed reuse,not a new physical dataset or confirmation cohort.',
                'Exactly repeat the truncated48h tape and24h weather,not the untruncated original cycle. Fixed positive C,H and unchanged scalar model.',
                'Cyclic dwell and all-time thermal comfort are separate;source first-horizon violations remain source findings.',
                'No new future-violation source example;constructive limit-violation branch is exercised only by authored T2controls.',
                'No physical initialization,phase sensing,parameter drift,COP,electricity saving,reliability,native/downstream admission or operating authority.']}
        assert not errors(obj), errors(obj)
        path = OUT/('repeated-horizon-'+name+'.artifact.json')
        if check:
            assert path.read_bytes() == record.encoded(obj)
        else:
            record.write(path, obj)
        artifacts.append({'path': path.name, 'sha256': record.sha(path)})
        for kind in ['hash', 'producer', 'units']:
            fake = copy.deepcopy(obj)
            if kind == 'hash':
                fake['payload_sha256'] = '0'*64
            elif kind == 'producer':
                fake['producer_version'] = 'main'
            else:
                fake['units']['capacitance'] = 'kW/K'
            found = errors(fake)
            assert found
            checks.append({'artifact': name, 'tamper': kind, 'rejected': True, 'structured_errors': found})
    result = {'status': 'PASS', 'created_at': created, 'artifacts': artifacts, 'checks': checks,
        'structured_tamper_refusals': len(checks), 'FND_source_changed': False, 'new_physical_dataset_claimed': False,
        'native_admission': False}
    if check:
        assert target.read_bytes() == record.encoded(result)
    else:
        record.write(target, result)
    print(record.encoded({'status': 'PASS', 'artifacts': len(artifacts), 'tamper_refusals': len(checks)}).decode(), end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['negative', 'contracts'])
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    globals()[args.mode](args.check)
