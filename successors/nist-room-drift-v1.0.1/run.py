"""Run the unchanged numerical study with the corrected HVAC digest."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / 'nist-room-drift-v1'
sys.path.insert(0, str(PARENT))
import run as inherited
from independent import audit
sys.path.pop(0)


def load_sources():
    p = json.loads((HERE/'protocol.json').read_bytes())
    frozen = PARENT/'freeze.json'
    inherited.need(inherited.digest(frozen) == p['corrected_parent_freeze_sha256'], 'original freeze pinned')
    for name, sha in json.loads(frozen.read_bytes())['files_sha256'].items():
        inherited.need(inherited.digest(PARENT/name) == sha, f'unchanged original {name}')
    old = json.loads((PARENT/'protocol.json').read_bytes())
    need = inherited.need
    need(p['version'] == 'en04/nist-room-drift/1.0.1', 'corrected version')
    old['version'] = p['version']
    need(len(old['bound_existing']['hvac']['sha256']) == 61 and
         len(p['bound_existing']['hvac']['sha256']) == 64, 'known transcription defect')
    old['bound_existing']['hvac']['sha256'] = p['bound_existing']['hvac']['sha256']
    need(old == {k:v for k,v in p.items() if k != 'corrected_parent_freeze_sha256'},
         'only the digest and version changed')
    receipt = json.loads((PARENT/'acquisition.json').read_bytes())
    bodies, fields = inherited.sources(p, receipt)
    return p, bodies, fields


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('capture', 'replay', 'preflight'))
    parser.add_argument('--freeze-sha256')
    args = parser.parse_args()
    p, bodies, fields = load_sources()
    if args.mode == 'preflight':
        print(json.dumps({'status': 'PASS', 'publisher_matched_bodies': sorted(bodies)}))
        return

    freeze_path = HERE/'freeze.json'
    pin = args.freeze_sha256
    inherited.need(inherited.digest(freeze_path) == pin, 'externally pinned correction')
    freeze = json.loads(freeze_path.read_bytes())
    inherited.need(freeze['version'] == p['version'] and freeze['before_first_calculation'],
                   'registered version')
    for name, sha in freeze['files_sha256'].items():
        inherited.need(inherited.digest(HERE/name) == sha, f'unchanged correction {name}')
    capture, out = args.mode == 'capture', HERE/'results'

    def retain(name, value):
        path = out/f'{name}.json'
        encoded = inherited.encoded(value)
        if capture:
            with path.open('xb') as stream:
                stream.write(encoded)
        else:
            inherited.need(path.read_bytes() == encoded, f'exact replay {name}')

    if capture:
        out.mkdir()
        retain('first-attempt', {'freeze_sha256': pin, 'exclusive': True})
    tables = {k: inherited.table(path, fields[k]) for k, path in bodies.items()}
    result = inherited.study(p, pin, *inherited.cohort(p, tables))
    retain('study', result)
    retain('audit', audit(p, result, bodies, fields))
    print(json.dumps({'status': 'PASS', 'counts': result['counts'],
                      'scientific_sha256': {key: inherited.digest(out/f'{key}.json')
                                            for key in ('study', 'audit')}}))


if __name__ == '__main__':
    main()
