"""Strict source IO and frozen scientific bindings; no network during analysis."""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

STAGE=Path(__file__).resolve().parent;OWNER=STAGE.parents[1];VERSION='en04/nist-minute-parity/1.0.0'


def decode(raw):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda v:(_ for _ in ()).throw(ValueError(v)))


def load(path):return decode(Path(path).read_bytes())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pack(v):
    if isinstance(v,F):return str(v)
    if isinstance(v,dict):return {k:pack(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)):return list(map(pack,v))
    return v


def encoded(v):return (json.dumps(pack(v),sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()


def write(path,obj):
    path=Path(path);raw=encoded(obj);assert len(raw)<=4194304
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw)


def checked(pin):
    assert sha(STAGE/'freeze.json')==pin
    for base,mapping in [(STAGE,load(STAGE/'freeze.json')['files_sha256']),(OWNER,load(STAGE/'source-binding.json')['owner_files'])]:
        for n,h in mapping.items():
            path=base/n;assert not Path(n).is_absolute() and '..' not in Path(n).parts and not path.is_symlink()
            assert path.resolve().is_relative_to(base) and sha(path)==h,n
    return load(STAGE/'protocol.json')


def sources():
    manifest=load(STAGE/'source/manifest.json');assert manifest['status']=='ACQUIRED_BOUNDED_SOURCES'
    result={}
    for r in manifest['records']:
        path=STAGE/r['path'];assert sha(path)==r['body_sha256'] and path.stat().st_size==r['body_bytes']
        assert r['returncode']==0 and r['HTTP_status_chain']==([206] if r['range'] else [200]) and not r['full_object_digest_verified']
        result[r['id']]=path
    assert set(result)=={'minute-y1','minute-y2','minute-metadata-y1','minute-metadata-y2'}
    return result
