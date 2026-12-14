"""Strict exclusive records and pinned inherited numerical primitives."""
from fractions import Fraction as Q
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
OWNER=HERE.parents[1]
VERSION='en04/heat-disturbance/1.0.0'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pack(x):
    if isinstance(x,Q):
        return str(x)
    if isinstance(x,dict):
        return {k:pack(v)for k,v in x.items()}
    return [pack(v)for v in x]if isinstance(x,(list,tuple))else x


def encoded(x):
    return (json.dumps(pack(x),sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()


def digest(x):
    return hashlib.sha256(encoded(x)).hexdigest()


def load(path):
    def unique(pairs):
        out={}
        for k,v in pairs:
            if k in out:
                raise ValueError('duplicate JSON key')
            out[k]=v
        return Q(out['$q'])if set(out)=={'$q'}else out
    return json.loads(Path(path).read_bytes(),object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))


def write(path,x):
    raw=encoded(x)
    if len(raw)>12582912:
        raise ValueError('12MiB record cap')
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb')as stream:
        stream.write(raw)


def arithmetic(secondary=False):
    name='_heat_disturbance_secondary'if secondary else '_heat_disturbance_primary'
    if name not in sys.modules:
        path=OWNER/'successors/finite-start-v1'/('audit.py'if secondary else 'kernel.py')
        spec=importlib.util.spec_from_file_location(name,path)
        module=importlib.util.module_from_spec(spec)
        sys.modules[name]=module
        spec.loader.exec_module(module)
    return sys.modules[name]


def checked(pin):
    if sha(HERE/'freeze.json')!=pin:
        raise ValueError('external freeze identity')
    for base,mapping in [(HERE,load(HERE/'freeze.json')['files_sha256']),(OWNER,load(HERE/'source-binding.json')['owner_files'])]:
        for n,v in mapping.items():
            p=base/n
            if Path(n).is_absolute()or '..'in Path(n).parts or p.is_symlink()or not p.resolve().is_relative_to(base)or sha(p)!=v:
                raise ValueError('bound source/path:'+n)
    return load(HERE/'protocol.json')
