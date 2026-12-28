"""Reject complete-report forgeries and validate FND artifact envelopes."""
import argparse
import copy
from datetime import datetime, timezone
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent; OWNER = OUT.parents[3]; ROOT = OWNER.parent; STAGE = OWNER/'successors/weather-phase-v1'
sys.path.insert(0, str(STAGE)); sys.path.insert(0, str(ROOT/'research-contracts/src'))
import common
import audit
FREEZE = 'df0e94591c610be0e4979ee5872ca90af31880ecbb9a334feeaecbd9bce0ce58'


def negative(check=False):
    protocol = common.checked(FREEZE); inputs = common.load(STAGE/'inputs.json'); original = common.load(STAGE/'results/study.json')
    audit.validate(original, protocol, inputs, FREEZE)
    mutations = [
        ('missing-case', lambda d: d['cases'].pop()),
        ('case-verdict', lambda d: d['cases'][0].update(status='INFEASIBLE')),
        ('source-identity', lambda d: d['cases'][0].update(case_id='invented')),
        ('phase-envelope', lambda d: d['cases'][0]['minimum_period_query']['robust_extrema_c'][0].__setitem__(0, common.Q(0))),
        ('count', lambda d: d['counts'].update(cases=107)),
        ('physical-promotion', lambda d: d.update(physical_validation=True)),
        ('period-bracket', lambda d: d['limits'][0]['period_bracket_h'].__setitem__(0, common.Q(0))),
        ('missing-query', lambda d: d['limits'][0]['queries'].pop()),
        ('amplitude-reserve', lambda d: d['reserves'][0].update(amplitude_ceiling_K=[common.Q(0)]*2)),
        ('retuned-old-witness', lambda d: d['legacy_witness_reserves'][0].update(period_h=common.Q(1))),
        ('wrong-gain', lambda d: d.update(daily_temperature_gain=[common.Q(1, 2)]*2)),
        ('wrong-freeze', lambda d: d.update(freeze_sha256='0'*64)),
    ]
    results = []
    for label, mutate in mutations:
        d = copy.deepcopy(original); mutate(d)
        try:
            audit.validate(d, protocol, inputs, FREEZE)
        except ValueError as e:
            results.append({'case': label, 'rejected': True, 'reason': str(e)})
        else:
            raise AssertionError('forgery accepted: '+label)
    obj = {'status': 'PASS', 'complete_report_corruptions_refused': len(results), 'checks': results,
           'checker_sha256': common.sha(Path(__file__)), 'primary_scientific_modules_imported': False,
           'study_sha256': common.sha(STAGE/'results/study.json'), 'freeze_sha256': FREEZE}
    p = OUT/'weather-phase-negative-reports.json'
    if check: assert p.read_bytes() == common.encoded(obj)
    else: common.write(p, obj)
    print({'status': 'PASS', 'complete_report_corruptions_refused': len(results)})


def fnd(check=False):
    from research_contracts import validate, verify_payloads
    common.checked(FREEZE)
    payloads = [('freeze', 'successors/weather-phase-v1/freeze.json'), ('source-binding', 'successors/weather-phase-v1/source-binding.json'),
                ('study', 'successors/weather-phase-v1/results/study.json'), ('audit', 'successors/weather-phase-v1/results/audit.json'),
                ('analysis', 'docs/results/2026/11-19/weather-phase-analysis.json')]
    results = []; envelopes = []; receipt = OUT/'weather-phase-fnd.json'
    created = common.load(receipt)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    for label, payload in payloads:
        obj = {'schema_version': '0.1.0', 'artifact_id': 'EN-04:weather-phase:1.0.0:'+label, 'project_id': 'EN-04',
            'artifact_type': 'UniversalWeatherPhaseEvidence', 'producer_version': 'sha256:'+FREEZE,
            'payload_schema': 'en04/weather-phase-'+label+'/1.0.0', 'payload_path': payload, 'payload_sha256': common.sha(OWNER/payload),
            'units': {'temperature': 'degC', 'time': 'h', 'power': 'kW', 'energy': 'kWh'}, 'evidence_class': 'derived',
            'provenance': {'created_at': created, 'producer_revision': 'sha256:'+FREEZE,
                'source_refs': ['urn:sha256:'+FREEZE, 'urn:sha256:'+common.sha(STAGE/'results/study.json')], 'parent_artifact_ids': []},
            'limitations': ['Authored RC/24h sinusoid sensitivity. Universal phase bounds concern bounded steady response; no measured equipment or weather.',
                'Unknown finite initial state, varying COP, electricity, annual saving, sensor/feedback qualification and downstream admission remain open.',
                'FND validates structure and retained bytes; no empirical accuracy, formal proof assistant, fresh installation or operating authority follows.']}
        validate(obj, 'artifact', root=OWNER); verify_payloads(obj, root=OWNER)
        path = OUT/('weather-phase-'+label+'.artifact.json')
        if check: assert path.read_bytes() == common.encoded(obj)
        else: common.write(path, obj)
        envelopes.append({'path': path.name, 'sha256': common.sha(path)})
        for kind in ['hash', 'path', 'mutable-producer']:
            corrupt = copy.deepcopy(obj)
            if kind == 'hash': corrupt['payload_sha256'] = '0'*64
            elif kind == 'path': corrupt['payload_path'] = '../escape.json'
            else: corrupt['producer_version'] = 'main'
            try:
                validate(corrupt, 'artifact', root=OWNER); verify_payloads(corrupt, root=OWNER)
            except Exception as e:
                results.append({'artifact': label, 'tamper': kind, 'rejected': True, 'reason_type': type(e).__name__})
            else:
                raise AssertionError('tampered FND envelope accepted')
    obj = {'status': 'PASS', 'created_at': created, 'envelopes': envelopes, 'tamper_refusals': len(results), 'checks': results, 'FND_source_changed': False}
    if check: assert receipt.read_bytes() == common.encoded(obj)
    else: common.write(receipt, obj)
    print({'status': 'PASS', 'envelopes': len(envelopes), 'tamper_refusals': len(results)})


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('mode', choices=['negative', 'fnd']); p.add_argument('--check', action='store_true'); a = p.parse_args()
    globals()[a.mode](a.check)
