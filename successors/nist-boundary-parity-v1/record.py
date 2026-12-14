"""Strict exclusive records and exact in-place parent source identities."""
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent; OWNER=HERE.parents[1]; PARENT=OWNER/'successors/reported-heatpump-v1'; VERSION='en04/nist-boundary-parity/1.0.0'
PINS={'table6-pmc.tsv':'d6a07fdc50b31cafa6f572e9801114d1449ea480f7a2c1aecec920fef3fa6eff',
 'table6-pdf.csv':'2010df74e6558ecd2bfb751a75cf79606ed3fa54e88291fd1780b8de0270795f',
 'results/study.json':'635c921ac3de4ff394237aaa2b7c5beca5d5476ec09bd9f02694935d888d9e69',
 'results/audit.json':'549b7a96ad5cb837fbca083d291815c1a3a7a09df97453a7a508f41bb0ce1323'}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):
    if isinstance(x,Q): return str(x)
    if isinstance(x,dict): return {k:pack(v) for k,v in x.items()}
    return [pack(v) for v in x] if isinstance(x,(tuple,list)) else x
def encoded(x): return (json.dumps(pack(x),sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def load(p):
    def unique(items):
        out={}
        for k,v in items:
            if k in out: raise ValueError('duplicate JSON key')
            out[k]=v
        return out
    return json.loads(p.read_bytes(),object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
def write(p,x):
    raw=encoded(x)
    if len(raw)>4194304: raise ValueError('4MiB report cap')
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as stream: stream.write(raw)
def parent():
    for n,h in PINS.items():
        if sha(PARENT/n)!=h: raise ValueError('parent source/outcome identity:'+n)
    report,audit=load(PARENT/'results/study.json'),load(PARENT/'results/audit.json')
    if report['version']!='en04/reported-heatpump/1.0.0' or audit['version']!=report['version'] or audit['status']!='PASS' or audit['study_sha256']!=PINS['results/study.json']: raise ValueError('parent audit identity')
def checked(pin):
    if sha(HERE/'freeze.json')!=pin: raise ValueError('external freeze identity')
    for base,mapping in [(HERE,load(HERE/'freeze.json')['files_sha256']),(OWNER,load(HERE/'source-binding.json')['owner_files'])]:
        for n,h in mapping.items():
            p=base/n
            if Path(n).is_absolute() or '..' in Path(n).parts or p.is_symlink() or not p.resolve().is_relative_to(base) or sha(p)!=h: raise ValueError('bound source/path:'+n)
    parent(); return load(HERE/'protocol.json')
