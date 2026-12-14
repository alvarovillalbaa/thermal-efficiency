"""Strict bounded records and source-bound finite-initialization study."""
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent;OWNER=HERE.parents[1];VERSION='en04/finite-start/1.0.0'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=v
        return Q(d['$q']) if set(d)=={'$q'} else d
    return json.loads(Path(p).read_bytes(),object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite JSON')))


def pack(x):
    if isinstance(x,Q):return str(x)
    if isinstance(x,dict):return {k:pack(v) for k,v in x.items()}
    if isinstance(x,(tuple,list)):return [pack(v) for v in x]
    return x


def encoded(x):return (json.dumps(pack(x),sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()


def write(p,x):
    b=encoded(x)
    if len(b)>4194304:raise ValueError('4MiB report cap')
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(b)


def checked(pin):
    if sha(HERE/'freeze.json')!=pin:raise ValueError('external freeze')
    for base,mapping in [(HERE,load(HERE/'freeze.json')['files_sha256']),(OWNER,load(HERE/'source-binding.json')['owner_files'])]:
        for n,h in mapping.items():
            p=base/n
            if Path(n).is_absolute() or '..' in Path(n).parts or p.is_symlink() or not p.resolve().is_relative_to(base) or sha(p)!=h:raise ValueError('changed/unconfined source:'+n)
    return load(HERE/'protocol.json')
