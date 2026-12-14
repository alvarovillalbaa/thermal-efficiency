"""Exclusive strict records and byte-pinned source admission."""
from fractions import Fraction as Q
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = OWNER/'successors/finite-start-v1'
VERSION = 'en04/terminal-inventory/1.0.0'
PINS = {
    'freeze.json': '67ddf611b1e74d889913e94808fed6dffd3505503cfd59acae6254afc33bde79',
    'results/study.json': 'c85190463a9dd3b1fad5961a9f2f73e44c8254fd96db3856719a82b4238a661a',
    'results/audit.json': 'cb0cccba905a1bf143e84b8859f05414b9c586e4519bb568493fb1d51af03fe3',
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError('duplicate JSON key')
            out[key] = value
        return Q(out['$q']) if set(out) == {'$q'} else out
    return json.loads(Path(path).read_bytes(), object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError('nonfinite JSON')))


def pack(obj):
    if isinstance(obj, Q):
        return str(obj)
    if isinstance(obj, dict):
        return {k: pack(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [pack(v) for v in obj]
    return obj


def encoded(obj):
    return (json.dumps(pack(obj), sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def write(path, obj):
    data = encoded(obj)
    if len(data) > 2097152:
        raise ValueError('2MiB record cap')
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(data)


def arithmetic(secondary=False):
    name = '_en04_terminal_secondary' if secondary else '_en04_terminal_primary'
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, PARENT/('audit.py' if secondary else 'kernel.py'))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
    return sys.modules[name]


def checked(pin):
    if sha(HERE/'freeze.json') != pin:
        raise ValueError('external freeze pin')
    for base, mapping in [(HERE, load(HERE/'freeze.json')['files_sha256']),
                          (OWNER, load(HERE/'source-binding.json')['owner_files'])]:
        for name, digest in mapping.items():
            path = base/name
            if Path(name).is_absolute() or '..' in Path(name).parts or path.is_symlink() or not path.resolve().is_relative_to(base) or sha(path) != digest:
                raise ValueError('changed/unconfined source:'+name)
    for name, digest in PINS.items():
        if sha(PARENT/name) != digest:
            raise ValueError('parent pin:'+name)
    protocol = load(HERE/'protocol.json')
    assert protocol['version'] == VERSION and protocol['cases'] == 324
    return protocol
