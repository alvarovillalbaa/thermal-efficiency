"""Strict exact serialization and immutable local source admission."""
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
VERSION = 'en04/weather-phase/1.0.0'


def pack(x):
    if isinstance(x, Q):
        return {'$q': str(x)}
    if isinstance(x, dict):
        return {k: pack(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [pack(v) for v in x]
    return x


def unpack(x):
    if isinstance(x, dict):
        return Q(x['$q']) if set(x) == {'$q'} else {k: unpack(v) for k, v in x.items()}
    return [unpack(v) for v in x] if isinstance(x, list) else x


def load(path):
    def pairs(items):
        obj = {}
        for k, v in items:
            if k in obj:
                raise ValueError('duplicate key: '+k)
            obj[k] = v
        return obj
    def invalid(x):
        raise ValueError('nonfinite JSON: '+x)
    return unpack(json.loads(Path(path).read_bytes(), object_pairs_hook=pairs, parse_constant=invalid))


def encoded(x):
    return (json.dumps(pack(x), sort_keys=True, indent=2, allow_nan=False)+'\n').encode()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, x):
    raw = encoded(x)
    if len(raw) > 4194304:
        raise ValueError('4MiB report cap')
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(raw)


def checked(expected):
    if sha(HERE/'freeze.json') != expected:
        raise ValueError('external freeze mismatch')
    for base, mapping in [(HERE, load(HERE/'freeze.json')['files_sha256']), (OWNER, load(HERE/'source-binding.json')['owner_files'])]:
        for n, h in mapping.items():
            if Path(n).is_absolute() or '..' in Path(n).parts or not (base/n).resolve().is_relative_to(base):
                raise ValueError('unconfined binding')
            if sha(base/n) != h:
                raise ValueError('changed source: '+n)
    return load(HERE/'protocol.json')
