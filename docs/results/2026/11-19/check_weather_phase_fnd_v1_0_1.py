"""Correct list-returning FND adapter; retain the first helper and refusal."""
import argparse
import copy
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent; OWNER = OUT.parents[3]; STAGE = OWNER/'successors/weather-phase-v1'
sys.path.insert(0, str(STAGE)); sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
import common
from research_contracts import validate, verify_payloads
FREEZE = 'df0e94591c610be0e4979ee5872ca90af31880ecbb9a334feeaecbd9bce0ce58'


def errors(obj):
    return validate(obj, 'artifact', root=OWNER)+verify_payloads(obj, root=OWNER)


def main(check=False):
    common.checked(FREEZE)
    first = common.load(OUT/'weather-phase-freeze.artifact.json')
    created = first['provenance']['created_at']
    payloads = [('freeze', 'successors/weather-phase-v1/freeze.json'), ('source-binding', 'successors/weather-phase-v1/source-binding.json'),
                ('study', 'successors/weather-phase-v1/results/study.json'), ('audit', 'successors/weather-phase-v1/results/audit.json'),
                ('analysis', 'docs/results/2026/11-19/weather-phase-analysis.json')]
    checks = []; envelopes = []
    for label, payload in payloads:
        obj = copy.deepcopy(first)
        obj.update(artifact_id='EN-04:weather-phase:1.0.0:'+label, payload_schema='en04/weather-phase-'+label+'/1.0.0',
                   payload_path=payload, payload_sha256=common.sha(OWNER/payload))
        assert not errors(obj), (label, errors(obj))
        path = OUT/('weather-phase-'+label+'.artifact.json')
        if check or path.exists():
            assert path.read_bytes() == common.encoded(obj), 'preserve first artifact bytes'
        else:
            common.write(path, obj)
        envelopes.append({'path': path.name, 'sha256': common.sha(path)})
        for kind in ['hash', 'path', 'mutable-producer']:
            d = copy.deepcopy(obj)
            if kind == 'hash': d['payload_sha256'] = '0'*64
            elif kind == 'path': d['payload_path'] = '../escape.json'
            else: d['producer_version'] = 'main'
            found = errors(d)
            assert found, ('forgery accepted', kind)
            checks.append({'artifact': label, 'tamper': kind, 'rejected': True, 'structured_errors': found})
    result = {'status': 'PASS', 'version': 'weather-phase-fnd-adapter/1.0.1', 'created_at': created,
        'checker_sha256': common.sha(Path(__file__)), 'envelopes': envelopes, 'tamper_refusals': len(checks), 'checks': checks,
        'first_helper_retained': True, 'first_refusal': 'weather-phase-post-first-refusal.json',
        'correction': 'FND validators return error lists; check those lists explicitly. No scientific code, input, freeze, study or audit changed.',
        'FND_source_changed': False, 'scientific_results_changed': False}
    path = OUT/'weather-phase-fnd-v1.0.1.json'
    if check: assert path.read_bytes() == common.encoded(result)
    else: common.write(path, result)
    print({'status': 'PASS', 'envelopes': len(envelopes), 'structured_tamper_refusals': len(checks)})


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--check', action='store_true'); main(p.parse_args().check)
