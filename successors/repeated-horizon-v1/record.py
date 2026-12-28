"""Exclusive strict JSON and confined frozen source records."""
from fractions import Fraction as Q
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
VERSION = 'en04/repeated-horizon/1.0.0'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('duplicate JSON key')
            result[key] = value
        return Q(result['$q']) if set(result) == {'$q'} else result
    return json.loads(Path(path).read_bytes(), object_pairs_hook=unique,
        parse_constant=lambda x: (_ for _ in ()).throw(ValueError('nonfinite JSON')))


def pack(value):
    if isinstance(value, Q):
        return str(value)
    if isinstance(value, dict):
        return {k: pack(v) for k, v in value.items()}
    return [pack(v) for v in value] if isinstance(value, (list, tuple)) else value


def encoded(value):
    return (json.dumps(pack(value), sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def write(path, value):
    raw = encoded(value)
    if len(raw) > 12582912:
        raise ValueError('12MiB record cap')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)


def arithmetic(secondary=False):
    name = '_repeated_secondary' if secondary else '_repeated_primary'
    if name not in sys.modules:
        path = OWNER/'successors/finite-start-v1'/('audit.py' if secondary else 'kernel.py')
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


def checked(pin):
    if sha(HERE/'freeze.json') != pin:
        raise ValueError('external freeze identity')
    for base, mapping in [(HERE, load(HERE/'freeze.json')['files_sha256']),
                          (OWNER, load(HERE/'source-binding.json')['owner_files'])]:
        for name, digest in mapping.items():
            path = base/name
            if Path(name).is_absolute() or '..' in Path(name).parts or path.is_symlink() or not path.resolve().is_relative_to(base) or sha(path) != digest:
                raise ValueError('source/path identity:'+name)
    return load(HERE/'protocol.json')
