"""Strict bounded records, source pins and read-only arithmetic reuse."""
from collections import Counter
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
VERSION = 'en04/corner-comfort/1.0.0'
spec = importlib.util.spec_from_file_location('_corner_comfort_old_io', HERE.parent/'parameter-box-v1/record.py')
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
sha, pack, encoded, digest, decode, load = [getattr(old, k) for k in ['sha', 'pack', 'encoded', 'digest', 'decode', 'load']]
PINS = {'parameter-box-v1': {
    'freeze.json': '191793d49695d777661b3a9a4794b2d81c905c84a514d42958a7a0e7c1446125',
    'protocol.json': '0030f789dbac54f560b3e3c3ac2d3c815cbeab5a72a0aa689cd7f618db30c87e',
    'results/study.json': '272055e4420d16b2fade336c3e6be6043d591addfbbf5b81a0d19fc5040cd779',
    'results/audit.json': 'c8b20abd6a5702c1e614ffafa4228d3542db8c41544817d35194af7b7770224b'}, **old.PINS}
MODULES = {}


def module(name, path):
    if name not in MODULES:
        spec = importlib.util.spec_from_file_location(name, path)
        obj = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(obj)
        MODULES[name] = obj
    return MODULES[name]


def child(base, name):
    return old.child(base, name)


def write(path, value):
    raw = encoded(value)
    if len(raw) > 8388608:
        raise ValueError('8MiB canonical report cap')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)


def checked(pin):
    if sha(HERE/'freeze.json') != pin:
        raise ValueError('external freeze identity')
    for base, mapping in [(HERE, load(HERE/'freeze.json')['files_sha256']), (OWNER, load(HERE/'source-binding.json')['owner_files'])]:
        for name, value in mapping.items():
            if sha(child(base, name)) != value:
                raise ValueError('bound source:'+name)
    return load(HERE/'protocol.json')


def parents():
    bodies = {}
    for stage, pins in PINS.items():
        base = OWNER/'successors'/stage
        for name, pin in pins.items():
            if sha(child(base, name)) != pin:
                raise ValueError('parent identity:'+stage+'/'+name)
        s, a = [load(base/n) for n in ['results/study.json', 'results/audit.json']]
        if s['status'] != a['status'] or s['status'] != 'PASS' or a['study_sha256'] != pins['results/study.json'] or s['counts'] != a['counts']:
            raise ValueError('accepted parent:'+stage)
        bodies[stage] = s
    prior = bodies['parameter-box-v1']
    inputs = load(OWNER/'successors/finite-start-v1/inputs.json')
    card = load(child(OWNER, inputs['source_inputs']))
    if prior['source_card_sha256'] != digest(card) or [len(prior[k]) for k in ['cases', 'roles', 'tapes']] != [324, 5832, 27]:
        raise ValueError('complete source card/cohort')
    if prior['source_repeat_cases_sha256'] != digest(bodies['repeated-horizon-v1']['cases']) or prior['source_finite_cases_sha256'] != digest(bodies['finite-start-v1']['cases']):
        raise ValueError('whole finite/repeat case identities')
    if str(card['target_c']) != str(inputs['initial_temperature_center_c']) or len(bodies['repeated-horizon-v1']['schedules']) != 27:
        raise ValueError('same actual initial center and source tapes')
    return prior, bodies['repeated-horizon-v1'], bodies['finite-start-v1'], card, inputs


def counts(jobs, roles, links):
    return {'source_cases': 324, 'parameter_box_roles': len(roles), 'old_unresolved_roles_reassessed': len(links),
        'critical_plant_jobs': len(jobs), 'critical_corner_links': 2*len(links),
        'point_statuses': dict(Counter(j['status'] for j in jobs)), 'role_statuses': dict(Counter(r['status'] for r in roles)),
        'new_continuous_cover_leaves': sum(j['first_horizon']['cover_leaves'] for j in jobs),
        'periodic_endpoints_rebuilt': sum(j['periodic']['endpoint_count'] for j in jobs)}
