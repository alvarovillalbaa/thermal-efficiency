"""Strict bounded records and immutable source admission; no old solver call."""
import importlib.util
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
VERSION = 'en04/parameter-box/1.0.0'
spec = importlib.util.spec_from_file_location('_parameter_box_io', HERE.parent/'heat-disturbance-v1/record.py')
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
sha, pack, encoded, digest, load = [getattr(old, n) for n in ['sha', 'pack', 'encoded', 'digest', 'load']]
PINS = {
    'heat-disturbance-v1': {
        'freeze.json': '159bc0c42838899ce34b28d23000afa0a65328af229b898ba0ee83209ee54632',
        'protocol.json': '6acb4c8ca0d9d51a01e5c6e4fa97909a4c13d6a5a2aff99fd4847563bc68ce1c',
        'results/study.json': '973680626dc4437f52218b221aca212b7d1871447e0c6262da6d006159e5a711',
        'results/audit.json': '7ee99212259bd2e76ec6908b81152209a03fcbb78db284b09a79eda2d9bb3dcd'},
    'repeated-horizon-v1': {
        'freeze.json': '87d23b836860ca039e26186189f3cd2667f2922af27baea23e5c1ce13691bfa1',
        'protocol.json': 'dcd77c47b0b5de9bad9ff059ac8b957a51cd8f4f5a9abea15bc8939be27be841',
        'results/study.json': 'd04e3b760f18626e76777e2db6a448557a349913f8ac0f2964ad053d3a4b6868',
        'results/audit.json': '598b17a12c0702c09a4577a6dace332af768a40ec9ef4c7385c951624cfff97b'},
    'finite-start-v1': {
        'freeze.json': '67ddf611b1e74d889913e94808fed6dffd3505503cfd59acae6254afc33bde79',
        'protocol.json': '135be0618180dbe862c233be1df786e0a4385e3435fd55d22a6abe6dbca77464',
        'results/study.json': 'c85190463a9dd3b1fad5961a9f2f73e44c8254fd96db3856719a82b4238a661a',
        'results/audit.json': 'cb0cccba905a1bf143e84b8859f05414b9c586e4519bb568493fb1d51af03fe3'}}


def decode(raw):
    def unique(pairs):
        out = {}
        for k, v in pairs:
            if k in out:
                raise ValueError('duplicate JSON key')
            out[k] = v
        return out
    return json.loads(raw, object_pairs_hook=unique, parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def child(base, name):
    path = base/name
    if Path(name).is_absolute() or '..' in Path(name).parts or path.is_symlink() or not path.resolve().is_relative_to(base):
        raise ValueError('bound path:'+str(name))
    return path


def write(path, value):
    raw = encoded(value)
    if len(raw) > 4194304:
        raise ValueError('4MiB record cap')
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
    reports = []
    for stage, pins in PINS.items():
        base = OWNER/'successors'/stage
        for name, value in pins.items():
            if sha(child(base, name)) != value:
                raise ValueError('parent identity:'+stage+'/'+name)
        s, a = [load(base/n) for n in ['results/study.json', 'results/audit.json']]
        if s['status'] != a['status'] or s['status'] != 'PASS' or a['study_sha256'] != pins['results/study.json'] or a['counts'] != s['counts']:
            raise ValueError('accepted parent:'+stage)
        reports.append(s)
    heat, repeat, finite = reports
    inputs = load(OWNER/'successors/finite-start-v1/inputs.json')
    card = load(child(OWNER, inputs['source_inputs']))
    weather = load(child(OWNER, inputs['source_weather_study']))['cases']
    if [len(s['cases']) for s in reports] != [324, 324, 324] or len(repeat['schedules']) != 27 or len(weather) != 108:
        raise ValueError('complete source cohort')
    return heat, repeat, finite, inputs, card


def counts(cases, tapes, roles):
    return {'source_cases': len(cases), 'source_schedules': len(tapes), 'source_weather_roles': 108,
        'nominal_failures': sum(c['nominal_failure'] for c in cases),
        'closed_frontiers': sum(c['frontier'] is not None for c in cases), 'parameter_box_roles': len(roles),
        'status_counts': dict(Counter(r['status'] for r in roles)),
        'tape_holds_accounted': sum(t['scheduled_holds'] for t in tapes),
        'joint_thermal_and_dwell_certificates': sum(r['status'] == 'CERTIFIED_ALL_CONSTANT_PARAMETER_MEMBERS' and
            cases[r['case_index']]['repeat_dwell_status'] == 'CERTIFIED_REPEAT_DWELL' for r in roles)}
